"""JSON-in/JSON-out interfaces for reviewable local checks."""
import argparse
import json
from pathlib import Path

from .cohorts import audit_cohort
from .designs import audit_design
from .geo import read_series_matrix_metadata
from .reviews import adjudicate_reviews, compare_reviews
from .runs import verify_run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('cohort', 'design', 'reviews', 'adjudicate'):
        command = commands.add_parser(name)
        command.add_argument('input', type=Path)
    command = commands.add_parser('verify-run')
    command.add_argument('directory', type=Path)
    command = commands.add_parser('geo-metadata', help='sample metadata from a local series-matrix file')
    command.add_argument('file', type=Path)
    args = parser.parse_args()
    if args.command == 'verify-run':
        result = verify_run(args.directory)
    elif args.command == 'geo-metadata':
        result = {'samples': read_series_matrix_metadata(args.file)}
    else:
        data = json.loads(args.input.read_text())
        functions = {'cohort': audit_cohort, 'design': audit_design, 'reviews': compare_reviews, 'adjudicate': adjudicate_reviews}
        result = functions[args.command](**data)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
