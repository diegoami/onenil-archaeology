"""T367 (F362): the cross-reference of the 36 watched-engine routines of onenil T205's A8 list: the claims against the findings and the task modules, the record."""
import copy
import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t367_check", ROOT / "runs/T367/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
TABLES = check.parse(check.FINDING.read_text())


def test_the_finding_has_the_three_tables():
    assert {t: len(TABLES[t]) for t in check.TABLES} == {'read': 2, 'partial': 3, 'covered': 1, 'named': 30}


def test_the_list_is_the_main_sessions_36():
    got = {r[0] for t in check.TABLES for r in TABLES[t]}
    assert got == set(check.DERIVE.LIST) and len(got) == 36


def test_every_routine_is_written_as_segment_address():
    text = check.FINDING.read_text()
    for table in check.TABLES:
        for row in TABLES[table]:
            assert f'`{row[0]}`' in text


def test_the_claims_hold():
    assert check.table_problems() == []


def test_the_record_equals_the_tables():
    assert check.record_problems() == []


def test_a_routine_that_is_not_in_the_graph_is_found():
    t = copy.deepcopy(TABLES)
    t['read'][0] = ('0AB9:0021', *t['read'][0][1:])
    assert any('is not a routine of the week graph' in p for p in check.table_problems(t))


def test_a_wrong_area_is_found():
    t = copy.deepcopy(TABLES)
    t['read'][0] = (t['read'][0][0], 'season', *t['read'][0][2:])
    assert any('the area is' in p for p in check.table_problems(t))


def test_a_task_that_pins_nothing_of_the_routine_is_found():
    t = copy.deepcopy(TABLES)
    r = t['read'][0]
    t['read'][0] = (r[0], r[1], r[2], ['T256'], r[4])
    assert any('pins no instruction' in p for p in check.table_problems(t))


def test_a_read_row_without_a_task_is_found():
    t = copy.deepcopy(TABLES)
    r = t['read'][0]
    t['read'][0] = (r[0], r[1], r[2], [], r[4])
    assert any('a read row without a task' in p for p in check.table_problems(t))


def test_a_wrong_cover_is_found():
    t = copy.deepcopy(TABLES)
    r = t['covered'][0]
    t['covered'][0] = (r[0], r[1], ['F13'], r[3], r[4])
    assert any('source lists of F13 do not cover' in p for p in check.table_problems(t))


def test_a_covered_row_without_a_cover_is_found():
    t = copy.deepcopy(TABLES)
    r = t['covered'][0]
    t['covered'][0] = (r[0], r[1], [], r[3], r[4])
    assert any('a covered row needs a cover' in p for p in check.table_problems(t))


def test_a_mention_that_does_not_name_it_is_found():
    t = copy.deepcopy(TABLES)
    r = t['named'][0]
    t['named'][0] = (r[0], r[1], r[2], r[3], ['F13-goal-placement-inputs'])
    assert any('does not name it' in p for p in check.table_problems(t))


def test_a_named_row_without_mentions_is_found():
    t = copy.deepcopy(TABLES)
    r = t['named'][0]
    t['named'][0] = (r[0], r[1], r[2], r[3], [])
    assert any('a named row needs mentions' in p for p in check.table_problems(t))


def test_a_changed_record_is_found():
    lines = check.RECORD.read_text().splitlines()
    assert check.record_problems(record=lines[:-1]) != []
    assert check.record_problems(record=[lines[0].replace('\t', '\tX')] + lines[1:]) != []
    t = copy.deepcopy(TABLES)
    r = t['read'][0]
    t['read'][0] = (r[0], r[1], ['F13'], r[3], r[4])
    assert check.record_problems(tables=t) != []


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--check'], capture_output=True, text=True)
    assert out.returncode == 0 and 'every claim holds' in out.stdout


def test_a_partial_row_no_task_cites_is_found():
    t = copy.deepcopy(TABLES)
    r = t['partial'][0]
    t['partial'][0] = (r[0], r[1], r[2], ['T256'], r[4])
    assert check.table_problems(t)


def test_a_routine_that_merges_made_read_does_not_fail_its_older_row():
    """The rows are a lower bound: `0AB9:C4CD` is recorded named and a merged task now cites part of it."""
    t = copy.deepcopy(TABLES)
    assert any(r[0] == '0AB9:C4CD' for r in t['named'])
    assert check.table_problems(t) == []
