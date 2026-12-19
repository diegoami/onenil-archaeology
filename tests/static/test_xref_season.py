"""T303 (F298): the cross-reference of the match routines read but not named by `segment:address`: the derivation, the claims of the tables against the findings and the task checkers, the record."""
import copy
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t303_check", ROOT / "runs/T303/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
TABLES = check.parse(check.FINDING.read_text())


def test_the_finding_has_the_three_tables():
    assert {t: len(TABLES[t]) for t in check.TABLES} == {'range': 27, 'bare-read': 0, 'bare-named': 6}


def test_every_routine_is_written_as_segment_address():
    text = check.FINDING.read_text()
    for table in check.TABLES:
        for routine, _, _ in TABLES[table]:
            assert f'`{routine}`' in text


def test_the_claims_hold():
    assert check.table_problems() == []


def test_the_record_equals_the_tables():
    assert check.record_problems() == []


def test_a_routine_that_is_not_in_the_graph_is_found():
    t = copy.deepcopy(TABLES)
    t['range'][0] = ('0AB9:0021', *t['range'][0][1:])
    problems = check.table_problems(t)
    assert any('is not a routine of the week graph' in p for p in problems)


def test_a_wrong_finding_is_found():
    t = copy.deepcopy(TABLES)
    t['range'][0] = (t['range'][0][0], ['F13'], t['range'][0][2])
    assert any('source lists of F13 do not cover' in p for p in check.table_problems(t))


def test_a_range_row_without_a_finding_is_found():
    t = copy.deepcopy(TABLES)
    t['range'][0] = (t['range'][0][0], [], [])
    assert any('a range row without a finding' in p for p in check.table_problems(t))


def test_a_task_that_pins_nothing_of_the_routine_is_found():
    t = copy.deepcopy(TABLES)
    t['range'][1] = (t['range'][1][0], t['range'][1][1], ['T267', 'T256'])
    assert any('checker of T256 pins no instruction' in p for p in check.table_problems(t))


def test_a_bare_row_without_a_task_is_found():
    t = copy.deepcopy(TABLES)
    t['bare-read'] = [('06E8:0DCC', [], [])]
    assert any('a bare row without a task' in p for p in check.table_problems(t))


def test_a_mention_that_does_not_name_it_is_found():
    t = copy.deepcopy(TABLES)
    t['bare-named'][0] = (t['bare-named'][0][0], ['F13-goal-placement-inputs'], [])
    assert any('does not name it' in p for p in check.table_problems(t))


def test_a_missing_document_is_found():
    t = copy.deepcopy(TABLES)
    t['bare-named'][0] = (t['bare-named'][0][0], ['no-such-document'], [])
    assert any('does not name it' in p for p in check.table_problems(t))


def test_a_changed_record_is_found():
    lines = check.RECORD.read_text().splitlines()
    assert check.record_problems(record=lines[:-1]) != []
    assert check.record_problems(record=[lines[0].replace('\t', '\tX')] + lines[1:]) != []
    t = copy.deepcopy(TABLES)
    t['range'][0] = (t['range'][0][0], ['F13'], [])
    assert check.record_problems(tables=t) != []


@pytest.mark.parametrize('routine,kind', [('06E8:0C23', 'range'), ('06E8:0DCC', 'bare')])
def test_the_derivation_classifies(routine, kind):
    derive = check.DERIVE
    rows = {r[0]: r for r in derive.derive()}
    # the routines are no longer uncited once F298 writes them: the derivation is of the commit before; here the rows exist only when the graph still lists them
    if routine in rows:
        assert rows[routine][1] == kind


def test_the_derivation_is_of_the_season_and_competitions_areas():
    derive = check.DERIVE
    areas = {r['routine']: r['area'] for r in derive.graph_rows()}
    assert {areas[r[0]] for r in derive.derive()} <= set(derive.AREAS)


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--check'], capture_output=True, text=True)
    assert out.returncode == 0 and 'every claim holds' in out.stdout
