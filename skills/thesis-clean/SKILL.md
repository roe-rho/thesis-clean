---
name: thesis-clean
description: Review generated thesis build clutter, remove approved files, and optionally package a submission ZIP while preserving disclosures and attribution.
disable-model-invocation: true
---

## Review

Run the bundled `scripts/audit.py` with Python 3 and the project folder as its argument. Resolve scripts relative to this SKILL.md. The default audit inventories filenames. Separate generated clutter from editor settings or notebook checkpoint directories that need a packaging decision. A checkpoint may contain unique work. Report skipped paths and treat a missing completion record or nonzero exit as an incomplete audit.

When explicitly asked to review an AI-use declaration, run the scanner with `--disclosure-review`. Summarize evidence for the author's review, distinguishing discussion of a tool from evidence of assistance. Preserve declarations, citations, tooling records, document metadata and contributor trailers. Findings from this review are informational. Leave Git history intact.

## Confirm and remove

Review each clutter candidate in project context. Keep any file with unique content, sources, credits or required disclosures. For eligible regular files run the bundled `remove.py --root PROJECT -- FILE...` with Python. Show the numbered paths, target folder and reasons, then ask which files to remove and wait. If the user requests only an audit, finish with the report.

After the user selects files, run the preview for that selection and verify its hashes against the original review. Ask again if files changed. Run the same command with `--approved-plan DIGEST` before `--` to back up and remove only the approved files. On error, inspect the backup and per-file results before retrying. Re-run the default audit and report removed files, retained items and the backup path.

## Package when requested

Agree on the ZIP contents, including the declaration, required assets and any working changes. Editor settings and checkpoints may be excluded from the archive by agreement. Keep the originals. Use `git archive` only if the approved snapshot matches the commit and export rules. Otherwise assemble the reviewed files in a clean staging folder. Keep the ZIP outside the source tree. Extract and check the archive manifest, confirm the declaration is present when required, and test the documented build from the extracted copy.
