"""T407 (F402): the draw-site census of weeks 1-4 of the watched shipped save: the record's sums, T160's totals, the new sites, and a changed record is found."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t407_check", ROOT / "runs/T407/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
REC = json.loads(check.RECORD.read_text())


def test_the_record_is_consistent_and_equals_t160s_totals():
    assert [REC['weeks'][w]['draws'] for w in '1234'] == [176134, 187221, 183207, 188948] == [check.t160_weeks()[w] for w in (1, 2, 3, 4)]
    assert check.record_problems() == []


def test_the_week_1_census_is_the_one_of_t403():
    t403 = json.loads((ROOT / 'runs/T403/census-r0001.json').read_text())
    for k in ('draws', 'sites', 'routines', 'site_arguments', 'sequence_sha256', 'image_sha256'):
        assert REC['weeks']['1'][k] == t403[k]


def test_the_new_sites_are_those_weeks_2_to_4_add():
    first = set(REC['weeks']['1']['sites'])
    for w in '234':
        assert REC['new_sites_after_week_1'][w] == sorted(set(REC['weeks'][w]['sites']) - first)
    assert [len(REC['new_sites_after_week_1'][w]) for w in '234'] == [10, 10, 14]


def test_a_wrong_total_is_found():
    r = copy.deepcopy(REC)
    r['weeks']['3']['draws'] += 1
    assert check.record_problems(r)


def test_a_site_count_that_does_not_add_up_is_found():
    r = copy.deepcopy(REC)
    s = next(iter(r['weeks']['2']['sites']))
    r['weeks']['2']['sites'][s][0] += 1
    assert any('sites' in p for p in check.record_problems(r))


def test_a_wrong_new_site_list_is_found():
    r = copy.deepcopy(REC)
    r['new_sites_after_week_1']['4'] = r['new_sites_after_week_1']['4'][1:]
    assert any('new sites' in p for p in check.record_problems(r))


def test_a_stronger_recorded_class_than_the_repository_gives_is_found():
    # The record says 'read' and the cross-reference handed to the check says 'named': planted on both sides, so the
    # test does not depend on how far the repository's findings have come (a fixed unread routine stops being one when
    # a finding reads it: 0AB9:6CCE, read by T400).
    r = copy.deepcopy(REC)
    table = check.DERIVE.cross(sorted(r['cross']))
    routine = sorted(r['cross'])[0]
    r['cross'][routine]['class'] = 'read'
    table = dict(table)
    table[routine] = (table[routine][0], 'named') + tuple(table[routine][2:])
    assert any(p.startswith(routine) and 'weaker' in p for p in check.record_problems(r, table))


def test_a_missing_week_is_found():
    r = copy.deepcopy(REC)
    del r['weeks']['4']
    assert check.record_problems(r)


def test_the_gaps_are_the_four_named_routines():
    assert sorted(x for x, v in REC['cross'].items() if v['class'] == 'named') == ['0AB9:293A', '0AB9:4EAA', '0AB9:53D7', '0AB9:6CCE']
