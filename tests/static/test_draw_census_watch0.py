"""T423 (F418): weeks 1-9 of the shipped save with Watch match off: onenil's draws and digests, the real saves, the week-8 table, and a changed record is found."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t423_check", ROOT / "runs/T423/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
REC = json.loads(check.RECORD.read_text())


def test_the_record_is_consistent():
    assert check.record_problems() == []


def test_weeks_5_to_9_are_onenils_gate_a_records():
    assert [(REC['weeks'][str(w)]['draws'], REC['weeks'][str(w)]['image_sha256'][:8]) for w in range(5, 10)] == [(21574, 'd17a7abb'), (21606, '9b14398a'), (20774, 'aa118b45'), (13672, '4c7e4a87'), (21510, 'dc3bb6bd')]


def test_weeks_4_to_6_are_the_real_saves_of_t160s_chain():
    t160 = {}
    for line in check.T403.T160.read_text().splitlines():
        row = json.loads(line)
        t160[row['from_sha256'][:8]] = row
    assert REC['weeks']['4']['image_sha256'].startswith('8d326ad4') and '8d326ad4' in t160
    assert REC['weeks']['5']['image_sha256'].startswith(t160['8d326ad4']['to_sha256'][:8])
    assert t160['8d326ad4']['weeks'][0]['draws'] == REC['weeks']['5']['draws']
    assert t160['d17a7abb']['weeks'][0]['draws'] == REC['weeks']['6']['draws']


def test_week_8_misses_the_event_routines_and_most_of_the_squad_passes():
    d = REC['week8_difference']
    assert d['0AB9:EAB6']['8'] == 0 and d['0AB9:EAB6']['7'] == 192
    assert d['1998:14A5']['8'] < d['1998:14A5']['7'] // 2
    assert d['0AB9:D983']['8'] > 0.9 * d['0AB9:D983']['7']


def test_the_one_team_repair_is_in_week_7():
    assert [len(REC['weeks'][str(w)]['team_selections']) for w in range(1, 10)] == [0, 0, 0, 0, 0, 0, 1, 0, 0]
    assert REC['weeks']['7']['team_selections'][0]['club'] == 130


def test_a_wrong_draw_count_is_found():
    r = copy.deepcopy(REC)
    r['weeks']['8']['draws'] += 1
    assert check.record_problems(r)


def test_a_wrong_image_digest_is_found():
    r = copy.deepcopy(REC)
    r['weeks']['6']['image_sha256'] = '00' + r['weeks']['6']['image_sha256'][2:]
    assert any('onenil has' in p for p in check.record_problems(r))


def test_a_changed_week_8_row_is_found():
    r = copy.deepcopy(REC)
    r['week8_difference']['0AB9:EAB6']['8'] = 1
    assert any('the week-8 row' in p for p in check.record_problems(r))


def test_a_site_count_that_does_not_add_up_is_found():
    r = copy.deepcopy(REC)
    s = next(iter(r['weeks']['3']['sites']))
    r['weeks']['3']['sites'][s][0] += 1
    assert any('sites' in p for p in check.record_problems(r))
