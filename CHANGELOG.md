# Changelog

## Unreleased

- Add `audit_design` and a `design` CLI command: cross-tabulate a class label against declared covariates and flag complete separation, empty cells and single-level covariates. New report schema `hammer-design-audit-v1`; existing schemas are unchanged.
- Add `read_series_matrix_metadata` and a `geo-metadata` CLI command: read sample metadata from a local GEO series-matrix file without parsing expression rows or using the network.
- Fix run receipt handling when a callback changes the working directory; add snapshot/manifest failure tests.

## 0.2.0

- Add explicit third-reviewer adjudication bound to source and original review hashes.
- Keep unresolved decisions out of reference-label output.
- Add an adjudication CLI command and synthetic example.
- Reject verification paths and symlinks that escape a run directory, including receipt, manifest and result.

## 0.1.0

- Cohort metadata checks, source-span comparison and local experiment receipts.
