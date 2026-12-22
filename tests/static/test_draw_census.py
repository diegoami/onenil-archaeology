"""T403 (F398): the draw-site census of the watched week: the record's sums, T160's total, the findings' predicted counts, and a changed record is found."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t403_check", ROOT / "runs/T403/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
REC = json.loads(check.RECORD.read_text())


def test_the_record_is_consistent_and_equals_t160s_total():
    assert REC['draws'] == 176134 == check.t160_week1()
    assert check.record_problems() == []


def test_the_windows_split_the_week():
    assert (REC['before_window'], REC['in_window'], REC['after_window']) == (0, 158992, 17142)


def test_a_wrong_total_is_found():
    r = copy.deepcopy(REC)
    r['draws'] += 1
    assert check.record_problems(r)


def test_a_wrong_window_is_found():
    r = copy.deepcopy(REC)
    r['in_window'] -= 1
    assert any('windows' in p for p in check.record_problems(r))


def test_a_site_count_that_does_not_add_up_is_found():
    r = copy.deepcopy(REC)
    s = next(iter(r['sites']))
    r['sites'][s][0] += 1
    assert any('sites' in p for p in check.record_problems(r))


def test_a_changed_prediction_is_found():
    r = copy.deepcopy(REC)
    r['routines']['0AB9:19CA'][0] -= 1
    assert check.record_problems(r)


def test_a_routine_that_should_not_draw_is_found():
    r = copy.deepcopy(REC)
    r['routines']['0AB9:A23C'] = [1, 0, ['0AB9:A24C']]
    assert any('drew in the week' in p for p in check.record_problems(r))


def test_a_stronger_recorded_class_than_the_repository_gives_is_found():
    # The record says 'read' and the cross-reference handed to the check says 'named': planted on both sides, so the
    # test does not depend on how far the repository's findings have come (a fixed unread routine stops being one when
    # a finding reads it: 0AB9:293A, read by F356/T361).
    r = copy.deepcopy(REC)
    table = check.DERIVE.cross(list(r['routines']))
    routine = sorted(r['cross'])[0]
    r['cross'][routine]['class'] = 'read'
    table = dict(table)
    table[routine] = (table[routine][0], 'named') + tuple(table[routine][2:])
    assert any(p.startswith(routine) and 'weaker' in p for p in check.record_problems(r, table))


def test_the_predictions_are_the_findings():
    names = {routine for finding, routine, draws, args in check.PREDICTIONS}
    assert names == {'0AB9:19CA', '0AB9:A34D', '0AB9:86E9', '0AB9:5083'}
