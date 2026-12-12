"""Read sample metadata from a local GEO series-matrix file; never expression rows."""
import gzip
import re
from pathlib import Path

TABLE_BEGIN = '!series_matrix_table_begin'
FIXED = {'!Sample_geo_accession': 'sample_id', '!Sample_title': 'title',
         '!Sample_source_name_ch1': 'source_name', '!Sample_platform_id': 'platform'}
RESERVED = set(FIXED.values())


def _cells(line):
    return [cell.strip().strip('"').strip() for cell in line.rstrip('\r\n').split('\t')[1:]]


def read_series_matrix_metadata(path):
    """Return one flat record per sample from a file the caller already downloaded.

    Reading stops at the expression table marker, so no measurement is parsed.
    Each `key: value` characteristic becomes a field (lowercase, underscores).
    A characteristic without a key, a repeated key, or one colliding with a
    fixed field is kept under `characteristics_unparsed` rather than guessed.
    Makes no network request. Titles are not patient identities.
    """
    path = Path(path)
    opener = gzip.open if path.suffix == '.gz' else open
    rows = []
    with opener(path, 'rt', encoding='utf-8', errors='strict') as stream:
        for line in stream:
            if line.startswith(TABLE_BEGIN):
                break
            if line.startswith('!Sample_'):
                rows.append((line.split('\t', 1)[0], _cells(line)))
    widths = {len(cells) for _, cells in rows}
    if not rows or len(widths) != 1 or widths == {0}:
        raise ValueError('No consistent sample metadata rows found before the expression table')
    records = [{} for _ in range(widths.pop())]
    for name, cells in rows:
        for record, cell in zip(records, cells):
            if name in FIXED:
                if FIXED[name] in record:
                    raise ValueError('Repeated ' + name)
                record[FIXED[name]] = cell
            elif name == '!Sample_characteristics_ch1' and cell:
                key, separator, value = cell.partition(':')
                key = re.sub(r'[^a-z0-9]+', '_', key.strip().lower()).strip('_')
                if not separator or not key or key in RESERVED or key in record:
                    record.setdefault('characteristics_unparsed', []).append(cell)
                else:
                    record[key] = value.strip()
    if any('sample_id' not in record for record in records):
        raise ValueError('Sample accessions missing')
    return records
