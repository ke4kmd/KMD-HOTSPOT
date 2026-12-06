# v6.0.6 public beta release review

## Verified automated checks
GitHub Actions run 47672027015 passed Python 3.9 and 3.12, browser appearance checks, both SD image builds, checksum and simulated readback checks, and PDF generation. Publication was skipped. The public-only workflow was merged in de5b1918fa9dbe3ceb323628bc3383eafc9c2c04.

## Public beta policy
Physical flash, boot, Wi-Fi and RF testing will be performed by community beta testers. Hardware compatibility is not certified. No private staging or cross-repository publishing is required.

## Outstanding distribution gates
- Review repository history for credentials and rotate any exposed secrets.
- Verify unique first-boot secrets, default-password enforcement, privileged helper boundaries, LAN exposure and diagnostic opt-in.
- Establish KMD source licensing with the rights holder; a root LICENSE file was not found during review.
- Review actual OS, Python and RF package inventories, retain required notices, and provide exact corresponding source and build materials wherever required. RF candidate revisions are pinned in scripts/build-radio-stack.sh; pins alone do not establish redistribution rights.
- Review the generated manual; historical screenshots must be identified and unfinished integrations described accurately.
- Rebuild and verify all seven release assets after approval; publish only to this repository.

Public approval remains false until the outstanding distribution gates are verified. Automated CI success is not security or licensing approval.
