"""T397 (F392): the run records of the original's cup shoot-out: the scans, the forced-level trial and the shoot-out runs resumed from its checkpoint (no original needed)."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t397_check", ROOT / "runs/T397/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
HERE = check.HERE
SHOOTOUTS = sorted((HERE / 'trials').glob('shootout-*.json'))
TRIALS = sorted((HERE / 'trials').glob('trial-*.json'))
SCANS = sorted(HERE.glob('scan-*-r*.json'))


def test_the_records_hold():
    assert check.check() == 0
    assert SHOOTOUTS and TRIALS and SCANS


@pytest.mark.parametrize('path', SHOOTOUTS, ids=lambda p: p.name[:40])
def test_a_shootout_run_gives_the_nibble_to_the_side_with_more_goals(path):
    record = json.loads(path.read_text())
    assert check.shootout_problems(record) == []
    ev = {e['at']: e for e in record['events']}
    d4, d5 = ev['after_8434']['d0c4'], ev['after_8434']['d0c5']
    assert d4 != d5
    # the wrong readings: a level score, the nibble on the other side, no nibble, the low nibble changed, D904 zero
    level = copy.deepcopy(record)
    for e in level['events']:
        if e['at'] == 'after_8434':
            e['d0c5'] = e['d0c4']
    assert check.shootout_problems(level)
    swapped = copy.deepcopy(record)
    for e in swapped['events']:
        if e['at'] == 'after_8434':
            e['d0c4'], e['d0c5'] = e['d0c5'], e['d0c4']
    assert check.shootout_problems(swapped)
    none = copy.deepcopy(record)
    for e in none['events']:
        if e['at'] == 'e1f2_end':
            e['venues_after'] = {k: v & 0xF for k, v in e['venues_after'].items()}
    assert check.shootout_problems(none)
    low = copy.deepcopy(record)
    for e in low['events']:
        if e['at'] == 'e1f2_end':
            e['venues_after'] = {k: (v ^ 1) for k, v in e['venues_after'].items()}
    assert check.shootout_problems(low)
    zero = copy.deepcopy(record)
    for e in zero['events']:
        if e['at'] == 'd904_second':
            e['answer'] = 0
    assert check.shootout_problems(zero)
    missing = copy.deepcopy(record)
    missing['events'] = [e for e in missing['events'] if e['at'] != 'before_8434']
    assert check.shootout_problems(missing)


@pytest.mark.parametrize('path', TRIALS, ids=lambda p: p.name[:40])
def test_the_forced_trial_reaches_8434_through_two_nonzero_answers(path):
    record = json.loads(path.read_text())
    assert check.trial_problems(record) == []
    bad = copy.deepcopy(record)
    for e in bad['events']:
        if e['at'] == 'd904_first':
            e['answer'] = 0
    assert check.trial_problems(bad)
    reordered = copy.deepcopy(record)
    reordered['events'] = list(reversed(reordered['events']))
    assert check.trial_problems(reordered)


@pytest.mark.parametrize('path', SCANS, ids=lambda p: p.name[:40])
def test_a_scan_asks_d904_only_when_the_leg_flag_is_set(path):
    record = json.loads(path.read_text())
    assert check.scan_problems(record) == []
    bad = copy.deepcopy(record)
    for week in bad['weeks']:
        for e in week.get('events', []):
            if e['at'] == 'e008':
                e['d2a'] = 0
            if e['at'] == 'd904_first':
                e['answer'] = 0
    if any(e['at'].startswith('d904') for w in bad['weeks'] for e in w.get('events', [])):
        assert check.scan_problems(bad)
