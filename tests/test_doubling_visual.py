from pathlib import Path

def test_doubling_row_flash_wired():
    root = Path(__file__).resolve().parents[1]
    js = (root / "static/dashboard.js").read_text()
    css = (root / "static/style.css").read_text()
    assert "station-doubling" in js and "s.possible_double===true" in js
    assert "@keyframes kmd-doubling-flash" in css
    assert "prefers-reduced-motion" in css
