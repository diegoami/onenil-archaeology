"""T431 (F426): weeks 1-56 of the shipped save with Watch match off: T423's weeks, the classes, the weeks without a human match, and a changed record is found."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t431_check", ROOT / "runs/T431/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
REC = json.loads(check.RECORD.read_text())


def test_the_record_is_consistent():
    assert check.record_problems() == []


def test_all_56_weeks_are_recorded():
    assert sorted(REC['weeks'], key=int) == [str(w) for w in range(1, 57)]


def test_weeks_5_to_9_are_onenils_gate_a_records():
    assert [(REC['weeks'][str(w)]['draws'], REC['weeks'][str(w)]['image_sha256'][:8]) for w in range(5, 10)] == [(21574, 'd17a7abb'), (21606, '9b14398a'), (20774, 'aa118b45'), (13672, '4c7e4a87'), (21510, 'dc3bb6bd')]


def test_the_week_classes_are_the_table():
    assert REC['week_classes']['3'] == [8, 14, 18, 25, 31, 37]
    assert REC['week_classes']['1'] == [1, 2, 3, 4]
    assert sum(len(v) for v in REC['week_classes'].values()) == 56


def test_six_weeks_have_no_human_match():
    assert [w for w, c in REC['weeks'].items() if c.get('no_human_match')] == ['27', '33', '39', '43', '48', '53']
    assert all(REC['weeks'][w]['window'] is None for w in ('27', '53'))


def test_week_25_is_the_shoot_out_week_and_has_new_sites():
    assert REC['weeks']['25']['draws'] == 21965
    assert '0AB9:1E95' in REC['new_sites_after_week_9'] and REC['new_sites_after_week_9']['0AB9:1E95'] == [25]


def test_a_wrong_draw_count_is_found():
    r = copy.deepcopy(REC)
    r['weeks']['30']['draws'] += 1
    assert check.record_problems(r)


def test_a_wrong_image_digest_is_found():
    r = copy.deepcopy(REC)
    r['weeks']['6']['image_sha256'] = '00' + r['weeks']['6']['image_sha256'][2:]
    assert any('onenil has' in p for p in check.record_problems(r))


def test_a_changed_class_table_is_found():
    r = copy.deepcopy(REC)
    r['week_classes']['3'].append(99)
    assert any('classes' in p for p in check.record_problems(r))


def test_a_site_count_that_does_not_add_up_is_found():
    r = copy.deepcopy(REC)
    s = next(iter(r['weeks']['40']['sites']))
    r['weeks']['40']['sites'][s][0] += 1
    assert any('sites' in p for p in check.record_problems(r))
