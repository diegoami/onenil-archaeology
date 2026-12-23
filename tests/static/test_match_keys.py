"""T639 / F634: the human's keys during a watched match. The claims hold on the committed records, and each wrong
rule is refused."""
import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t639_check', ROOT / 'runs/T639/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORDS = check.load()


def test_the_claims_hold():
    assert check.problems(RECORDS) == []


def keys(key, running, stopped, writes):
    return lambda c: c['keys'].__setitem__(key, (running, stopped, writes))


WRONG_CLAIMS = {
    'the key is read once a tick': lambda c: c.__setitem__('polls_per_tick', 1),
    'a match minute is 32 ticks': lambda c: c.__setitem__('ticks_per_match_minute', 32),
    'Down only changes the screen': keys('Down', True, True, {'view': 1}),
    'Up changes play': keys('Up', False, True, {'view': 4}),
    'Left lowers the speed byte': keys('Left', True, True, {'speed': 6}),
    'Right raises the speed byte': keys('Right', True, True, {'speed': 8}),
    'the speed changes play': keys('Left', False, False, {'speed': 8}),
    'F9 writes nothing': keys('F9', True, True, {}),
    'Space changes play': keys('space', False, False, {}),
    'the team screen left alone changes play': keys('Esc', False, False, {}),
    'R with the clock running only asks': lambda c: c.__setitem__('r_running', {'D1CC': 1}),
    'R with the clock stopped acts at once': lambda c: c.__setitem__('r_stopped', {'D074': 1, 'D075': 1}),
    'every marker of view 1 blocks': lambda c: c['markers'].__setitem__('view1', 22),
    'the shirt numbers block no one': lambda c: c['markers'].__setitem__('view4', 2),
    'the view does not change play': lambda c: c['view_changes_draws'].__setitem__('view1', False),
    'leaving the team screen changes play':
        lambda c: c['screens'].__setitem__('leave', (False, ())),
    'a look at the other side writes nothing':
        lambda c: c['left_alone_cells'].__setitem__('other-side', ()),
    'leaving leaves the drawn characters alone': lambda c: c.__setitem__('left_alone_record_bytes', (0x12,)),
    'a tactic does not change play': lambda c: c['screens'].__setitem__('tactics-toggle', (True, ('tactics',))),
    'Return on the first tactic flips the second bit': lambda c: c.__setitem__('tactics_bit_of_row_1', 2),
    'a player\'s own tactic is written to the club': lambda c: c['screens'].__setitem__('taker', (False, ('tactics',))),
    'the first row of a player\'s own tactics sets its value, not the override':
        lambda c: c.__setitem__('own_tactics_byte', 1),
    'Return swaps at once in open play':
        lambda c: c['screens'].__setitem__('ask-substitution', (False, ('squad',))),
    'the request lapses with the notice':
        lambda c: c['substitution'].__setitem__('notice-let-pass', (True, 0)),
    'the swap leaves the match as it was': lambda c: c['substitution'].__setitem__('substitute', (True, 0)),
    'places 10 and 12 were swapped': lambda c: c.__setitem__('places_swapped', (10, 12)),
}


@pytest.mark.parametrize('name', WRONG_CLAIMS)
def test_a_wrong_claim_is_refused(name):
    claims = copy.deepcopy(check.CLAIMS)
    WRONG_CLAIMS[name](claims)
    assert check.problems(RECORDS, claims)


def test_a_record_that_differs_is_refused():
    records = copy.deepcopy(RECORDS)
    records['keys']['snapshots']['clock-running']['runs']['none2']['draws_after'] += 1
    assert check.problems(records)


def test_a_pinned_instruction_that_differs_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'PINS', (('seg_0AB9_13.asm', '7916', 'call far 24BC:0C17'),))
    assert check.pin_problems()
