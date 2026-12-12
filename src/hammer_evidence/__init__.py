"""Research accounting primitives. No clinical or independence certification."""
from .cohorts import audit_cohort
from .designs import audit_design
from .geo import read_series_matrix_metadata
from .reviews import adjudicate_reviews, compare_reviews
from .runs import run_experiment, verify_run

__version__ = '0.3.0'
__all__ = ['audit_cohort', 'audit_design', 'read_series_matrix_metadata', 'compare_reviews', 'adjudicate_reviews', 'run_experiment', 'verify_run']
