#!/usr/bin/env python3
"""Build release PDFs; historical illustrations are not current screenshots."""
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Image
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader, PdfWriter

root = Path(__file__).resolve().parents[1]
version = sys.argv[1]
if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", version):
    raise SystemExit("Invalid version")
readme = root / "README.md"
if version not in readme.read_text(encoding="utf-8"):
    raise SystemExit("Update README.md for requested version first")
base = root / "KMD-HOTSPOT-v6.0.4-COMPLETE-UPDATED-USER-MANUAL.pdf"
history = root / "KMD-HOTSPOT-v6.0.4-README.pdf"
styles = getSampleStyleSheet()
styles["Heading1"].textColor = colors.HexColor("#13577b")
styles["BodyText"].fontSize = 9
styles["BodyText"].leading = 13

def build(suffix, title, sources, appendix):
    out = root / f"KMD-HOTSPOT-{version}-{suffix}.pdf"
    tmp = out.with_suffix(".front.pdf")
    story = [Paragraph(f"KMD HOTSPOT SOFTWARE {version}", styles["Title"]),
             Paragraph(title, styles["Heading1"]),
             Paragraph("Beta documentation. Physical boot and RF testing are not certified. Historical text retains original version labels; current release notes take precedence.", styles["BodyText"])]
    if suffix == "COMPLETE-UPDATED-USER-MANUAL":
        folder = root / "manual-screens"
        manifest = json.loads((folder / "manifest.json").read_text())
        if len(manifest) < 15 or not any("Appearance" in x["title"] for x in manifest):
            raise RuntimeError("Current screenshot coverage incomplete")
        for item in manifest:
            image = folder / item["file"]
            w, h = ImageReader(str(image)).getSize()
            # Split tall panels into readable vertical strips, not tiny full-page thumbnails.
            from PIL import Image as PILImage
            with PILImage.open(image) as original:
                step = max(1, int(w * 1.15))
                for offset in range(0, h, step):
                    crop = original.crop((0, offset, w, min(h, offset + step)))
                    target = folder / (image.stem + "-" + str(offset) + ".png")
                    crop.save(target)
                    scale = min(500 / crop.width, 580 / crop.height)
                    story.extend([PageBreak(), Paragraph(escape(item["title"]), styles["Heading1"]),
                                  Paragraph("Current source-rendered interface; isolated documentation preview, no live RF or network data.", styles["BodyText"]),
                                  Image(str(target), width=crop.width * scale, height=crop.height * scale)])
            for control in item["controls"]:
                label = control["label"]
                options = ", ".join(control["options"])
                story.append(Paragraph(escape(label + (" — choices: " + options if options else "")), styles["BodyText"]))
    for source in sources:
        story.extend([PageBreak(), Paragraph(escape(source.name), styles["Heading1"])])
        for line in source.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                story.append(Spacer(1, 5))
                continue
            heading = line.startswith("#")
            story.append(Paragraph(escape(line.lstrip("# ").strip() if heading else line), styles["Heading2" if heading else "BodyText"]))
    def footer(canvas, doc):
        canvas.setFont("Helvetica", 8)
        canvas.drawString(45, 30, f"KMD {version} | Release documentation")
        canvas.drawRightString(doc.pagesize[0]-45, 30, str(doc.page))
    SimpleDocTemplate(str(tmp), leftMargin=45, rightMargin=45, topMargin=45, bottomMargin=48).build(story, onFirstPage=footer, onLaterPages=footer)
    writer = PdfWriter()
    writer.append(str(tmp))
    if appendix is not None:
        writer.append(str(appendix))
    writer.add_metadata({"/Title": f"KMD {version} {title}"})
    with out.open("wb") as stream:
        writer.write(stream)
    tmp.unlink()
    if len(PdfReader(str(out)).pages) < 2:
        raise RuntimeError("PDF validation failed")

docs = sorted((root / "docs").glob("*.md"))
build("README", "Cumulative README", [readme], history)
build("COMPLETE-UPDATED-USER-MANUAL", "User manual and current technical updates", [readme] + docs, None)
