# v6.0.6 public beta release review

## Verified automated checks
Run 47741470081 at ebac4d6681777fc177633e1aa3ecac04a7f10a8a passed both Python suites, browser appearance tests, current source-rendered screenshot and PDF generation, both SD image builds, checksum/readback checks and seven-file output validation. Publication was skipped. These results apply to that revision, not later changes.

## Public beta policy
Community testers perform physical Etcher, boot, Wi-Fi and RF tests. Hardware compatibility is not certified. Publish only to this public repository.

## Security and distribution evidence
The image builder removes cloned session keys, machine identity, SSH host keys and random seed and attempts to disable SSH. This is source inspection, not a complete security audit. Repository history credential review, first-boot secret regeneration, privileged helper boundaries, default-password enforcement and diagnostic consent verification remain open.

The root LICENSE now states MIT open-source terms. THIRD-PARTY-NOTICES.md preserves third-party rights but is not a complete source offer. Actual OS and Python inventories and RF revisions are recorded inside each image; exact redistribution obligations and corresponding sources still need review. Do not infer permission from successful builds.

The current manual generator no longer appends historical screenshot pages. It generates source-rendered previews and a control inventory. Visual inspection and detailed control instructions remain open; the completed build did not retain downloadable review artifacts.

## Publication
Owner authorization is recorded as public_approved=true. This is not certification of security, redistribution compliance or documentation completeness. Verify those separately before merging. Merge through protected branch checks; rebuild and verify seven assets, including byte-for-byte comparison of draft release downloads before publication. PowerPoint and video are separate unfinished tutorial deliverables. Automated CI success is not security or licensing approval.
