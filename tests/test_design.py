import gzip
import json
import subprocess
import sys

import pytest

from hammer_evidence import audit_design, read_series_matrix_metadata


def rows(pairs, **extra):
    return [dict(tissue=tissue, site=site, **extra) for tissue, site in pairs]


def status(result, field='site'):
    return next(c for c in result['covariates'] if c['field'] == field)


def codes(result):
    return {f['code']: f['count'] for f in result['findings']}


def test_covariate_that_determines_label_is_flagged_without_certifying_anything():
    result = audit_design(rows([('cancer', 'A'), ('cancer', 'A'), ('barrett', 'B'), ('barrett', 'C')]),
                          label='tissue', covariates=['site'])
    assert status(result)['status'] == 'determines_label'
    assert codes(result) == {'covariate_determines_label': 1}
    assert status(result)['table'] == {'A': {'cancer': 2}, 'B': {'barrett': 1}, 'C': {'barrett': 1}}
    assert not result['unconfounded_certified'] and not result['evaluation_allowed']


def test_fully_crossed_design_is_reported_but_never_called_unconfounded():
    result = audit_design(rows([('cancer', 'A'), ('barrett', 'A'), ('cancer', 'B'), ('barrett', 'B')]),
                          label='tissue', covariates=['site'])
    assert status(result)['status'] == 'all_cells_observed' and not result['findings']
    assert result['status'] == 'no_detected_design_conflicts'
    assert result['unconfounded_certified'] is False


def test_partial_separation_counts_empty_cells():
    result = audit_design(rows([('cancer', 'A'), ('barrett', 'A'), ('cancer', 'B')]),
                          label='tissue', covariates=['site'])
    assert status(result)['status'] == 'partially_separable' and status(result)['empty_cells'] == 1
    assert codes(result) == {'covariate_with_empty_cells': 1}


def test_single_level_covariate_limits_transport():
    result = audit_design(rows([('cancer', 'A'), ('barrett', 'A')], sex='male'),
                          label='tissue', covariates=['sex', 'site'])
    assert status(result, 'sex')['status'] == 'single_level'
    assert codes(result) == {'covariate_single_level': 2}


def test_one_label_among_recorded_values_is_not_assessable():
    result = audit_design(rows([('cancer', 'A'), ('cancer', 'B'), ('barrett', 'unknown')]),
                          label='tissue', covariates=['site'])
    assert status(result)['status'] == 'not_assessable' and status(result)['levels'] == 2


def test_unknown_values_stay_missing_and_are_not_a_level():
    data = rows([('cancer', 'A'), ('barrett', 'unknown'), ('barrett', 'B'), ('Unknown', 'A'), ('cancer', 'B')])
    data[2].pop('site')
    result = audit_design(data, label='tissue', covariates=['site'])
    assert status(result)['missing'] == 2 and status(result)['levels'] == 2
    assert status(result)['status'] == 'not_assessable'
    assert codes(result) == {'missing_label': 1, 'covariate_with_missing_values': 1}
    assert 'unknown' not in status(result)['table']


def test_all_missing_covariate_is_not_assessable_and_one_label_is_flagged():
    result = audit_design(rows([('cancer', 'n/a'), ('cancer', '')]), label='tissue', covariates=['site'])
    assert status(result)['status'] == 'not_assessable'
    assert codes(result) == {'covariate_with_missing_values': 1, 'fewer_than_two_labels': 1}


def test_many_level_covariate_table_is_omitted_to_avoid_listing_identities():
    data = [dict(tissue='cancer' if i % 2 else 'barrett', donor='d' + str(i)) for i in range(13)]
    result = audit_design(data, label='tissue', covariates=['donor'])
    report = status(result, 'donor')
    assert 'table' not in report and report['table_omitted'] == 'too_many_levels'
    assert 'd7' not in json.dumps(result)


@pytest.mark.parametrize('kwargs', [
    dict(samples=[], label='tissue', covariates=['site']),
    dict(samples=[{}], label='', covariates=['site']),
    dict(samples=[{}], label='tissue', covariates=[]),
    dict(samples=[{}], label='tissue', covariates=['tissue']),
    dict(samples=[{}], label='tissue', covariates=['site', 'site']),
    dict(samples=['row'], label='tissue', covariates=['site']),
])
def test_invalid_requests_are_refused(kwargs):
    with pytest.raises(ValueError):
        audit_design(**kwargs)


MATRIX = '\n'.join([
    '!Series_title\t"Synthetic series"',
    '!Sample_title\t"case 1"\t"control 1"',
    '!Sample_geo_accession\t"GSM0000001"\t"GSM0000002"',
    '!Sample_source_name_ch1\t"esophagus"\t"esophagus"',
    '!Sample_characteristics_ch1\t"tissue: cancer"\t"tissue: barrett"',
    '!Sample_characteristics_ch1\t"Collection Site: A"\t""',
    '!Sample_characteristics_ch1\t"tissue: duplicate key"\t"no key here"',
    '!Sample_platform_id\t"GPL0"\t"GPL0"',
    '!series_matrix_table_begin',
    '"ID_REF"\t"GSM0000001"\t"GSM0000002"',
    '"probe_1"\t123.456\t654.321',
    '!series_matrix_table_end', ''])


@pytest.mark.parametrize('name', ['series_matrix.txt', 'series_matrix.txt.gz'])
def test_series_matrix_metadata_is_read_without_expression(tmp_path, name):
    path = tmp_path / name
    if name.endswith('.gz'):
        with gzip.open(path, 'wt', encoding='utf-8') as stream:
            stream.write(MATRIX)
    else:
        path.write_text(MATRIX, encoding='utf-8')
    records = read_series_matrix_metadata(path)
    assert records == [
        dict(title='case 1', sample_id='GSM0000001', source_name='esophagus', tissue='cancer',
             collection_site='A', characteristics_unparsed=['tissue: duplicate key'], platform='GPL0'),
        dict(title='control 1', sample_id='GSM0000002', source_name='esophagus', tissue='barrett',
             characteristics_unparsed=['no key here'], platform='GPL0')]
    assert '123.456' not in json.dumps(records) and 'probe_1' not in json.dumps(records)
    result = audit_design(records, label='tissue', covariates=['collection_site', 'platform'])
    assert status(result, 'collection_site')['missing'] == 1
    assert status(result, 'platform')['status'] == 'single_level'


@pytest.mark.parametrize('text', [
    '', '!Series_title\t"x"\n', '!Sample_title\t"a"\t"b"\n',
    '!Sample_geo_accession\t"a"\t"b"\n!Sample_title\t"a"\n',
    '!Sample_geo_accession\t"a"\n!Sample_geo_accession\t"a"\n',
    '!series_matrix_table_begin\n!Sample_geo_accession\t"a"\n'])
def test_malformed_series_matrix_is_refused(tmp_path, text):
    path = tmp_path / 'matrix.txt'
    path.write_text(text, encoding='utf-8')
    with pytest.raises(ValueError):
        read_series_matrix_metadata(path)


def test_cli_design_and_geo_metadata(tmp_path):
    matrix = tmp_path / 'matrix.txt'
    matrix.write_text(MATRIX, encoding='utf-8')
    run = lambda *args: json.loads(subprocess.run(  # noqa: E731
        [sys.executable, '-m', 'hammer_evidence.cli', *args], check=True, capture_output=True, text=True).stdout)
    samples = run('geo-metadata', str(matrix))['samples']
    request = tmp_path / 'request.json'
    request.write_text(json.dumps(dict(samples=samples, label='tissue', covariates=['platform'])))
    assert run('design', str(request))['schema'] == 'hammer-design-audit-v1'
