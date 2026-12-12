"""Synthetic design audit: the class label cannot be separated from collection site."""
import json

from hammer_evidence import audit_design

# Invented records. Every cancer came from site A and every control from site B or C,
# so a model could separate the classes by learning the site instead of the disease.
samples = ([dict(tissue='cancer', site='A', sex='male') for _ in range(6)]
           + [dict(tissue='barrett', site='B', sex='male') for _ in range(4)]
           + [dict(tissue='barrett', site='C', sex='unknown') for _ in range(2)])

report = audit_design(samples, label='tissue', covariates=['site', 'sex'])
by_field = {c['field']: c['status'] for c in report['covariates']}
assert by_field == {'site': 'determines_label', 'sex': 'single_level'}
assert not report['unconfounded_certified'] and not report['evaluation_allowed']
print(json.dumps(report, indent=2))
