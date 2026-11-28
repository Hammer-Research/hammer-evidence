# Changelog

## Unreleased

- Fix run receipt handling when a callback changes the working directory; add snapshot/manifest failure tests.

## 0.2.0

- Add explicit third-reviewer adjudication bound to source and original review hashes.
- Keep unresolved decisions out of reference-label output.
- Add an adjudication CLI command and synthetic example.
- Reject verification paths and symlinks that escape a run directory, including receipt, manifest and result.

## 0.1.0

- Cohort metadata checks, source-span comparison and local experiment receipts.
