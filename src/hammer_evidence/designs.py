"""Flag class labels that cannot be separated from a recorded covariate."""
from collections import Counter, defaultdict

from .common import present

MAX_TABLE_LEVELS = 12


def audit_design(samples, *, label, covariates):
    """Cross-tabulate a class label against declared covariates.

    samples: nonempty list of flat records with string values. label and each
    covariate name a field. Unknown values stay missing. Reports aggregate
    counts only; a covariate with many levels has its table omitted because it
    may be an identity field. A clean report does not show absence of confounding.
    """
    if not isinstance(samples, list) or not samples or any(not isinstance(r, dict) for r in samples):
        raise ValueError('Nonempty list of specimen records required')
    if not present(label):
        raise ValueError('Label field name required')
    if (not isinstance(covariates, list) or not covariates or len(set(covariates)) != len(covariates)
            or any(not present(c) or c == label for c in covariates)):
        raise ValueError('Nonempty list of distinct covariate field names, excluding the label, required')
    issues = Counter()
    labels = Counter(r[label].strip() for r in samples if present(r.get(label)))
    issues['missing_label'] = len(samples) - sum(labels.values())
    if len(labels) < 2:
        issues['fewer_than_two_labels'] = 1
    reports = []
    for field in covariates:
        cells = defaultdict(Counter)
        missing = 0
        for row in samples:
            if not present(row.get(label)):
                continue
            if not present(row.get(field)):
                missing += 1
                continue
            cells[row[field].strip()][row[label].strip()] += 1
        seen = {name for counts in cells.values() for name in counts}
        empty = sum(name not in counts for counts in cells.values() for name in seen)
        if len(seen) < 2:
            status = 'not_assessable'
        elif len(cells) == 1:
            status = 'single_level'
            issues['covariate_single_level'] += 1
        elif len(seen) > 1 and all(len(counts) == 1 for counts in cells.values()):
            status = 'determines_label'
            issues['covariate_determines_label'] += 1
        elif empty:
            status = 'partially_separable'
            issues['covariate_with_empty_cells'] += 1
        else:
            status = 'all_cells_observed'
        if missing:
            issues['covariate_with_missing_values'] += 1
        report = {'field': field, 'status': status, 'levels': len(cells),
                  'missing': missing, 'empty_cells': empty}
        if len(cells) <= MAX_TABLE_LEVELS:
            report['table'] = {level: dict(sorted(counts.items())) for level, counts in sorted(cells.items())}
        else:
            report['table_omitted'] = 'too_many_levels'
        reports.append(report)
    findings = [{'code': code, 'count': count} for code, count in sorted(issues.items()) if count]
    return {'schema': 'hammer-design-audit-v1', 'specimens': len(samples),
            'labels': dict(sorted(labels.items())), 'covariates': reports, 'findings': findings,
            'status': 'issues_found' if findings else 'no_detected_design_conflicts',
            'unconfounded_certified': False, 'evaluation_allowed': False,
            'limitations': ['Only supplied covariates are checked; unrecorded ones are invisible.',
                           'Counts are specimens, not independent patients.',
                           'Observing every cell does not show balance or absence of confounding.',
                           'A single-level covariate limits who a result applies to.']}
