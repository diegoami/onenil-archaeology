"""T652 / F647: the tactics, views and computer match forks. The claims hold on the committed records, and each wrong
rule is refused."""
import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t652_check', ROOT / 'runs/T652/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORDS = check.load()


def test_the_claims_hold():
    assert check.problems(RECORDS) == []


def at(name, pair):
    return lambda c: c['first_differing'].__setitem__(name, pair)


WRONG_CLAIMS = {
    'passing changes nothing': at('row2', (None, None)),
    'aggression acts when the human has the ball': at('row4', (10782, 10782)),
    'view 2 changes play': at('view2', (188, 359)),
    'view 1 is neutral': at('view1', (None, None)),
    "a player's own tactic changes nothing": at('own-row1', (None, None)),
    'row 1 is bit 7': lambda c: c['bit_of_row'].__setitem__(1, 128),
    'row 8 is asked like the others': lambda c: c['readers'].__setitem__(8, {'10B9'}),
    'row 2 is read in the passing routine only of row 3': lambda c: c['readers'].__setitem__(2, {'2336'}),
    'row 7 marks opponents': lambda c: c.__setitem__('marks', {'row7': 10, 'row8': 10}),
    'the computer match view is neutral': lambda c: c.__setitem__('computer_view1_first', None),
    'R leaves the computer match as it was': lambda c: c.__setitem__('computer_r_first', None),
    'DBC6 asks during watched play': lambda c: c.__setitem__('only_unwatched', '3B88'),
    'the engine sets tactics from the screen': lambda c: c.__setitem__('screen_scripts', ('r',)),
}


@pytest.mark.parametrize('name', WRONG_CLAIMS)
def test_a_wrong_claim_is_refused(name):
    claims = copy.deepcopy(check.CLAIMS)
    WRONG_CLAIMS[name](claims)
    assert check.problems(RECORDS, claims)


def test_a_record_that_differs_is_refused():
    records = copy.deepcopy(RECORDS)
    records['computer']['states']['computer']['runs']['tactics-row1']['club_tactics_at_end'][0] ^= 1
    assert check.problems(records)


def test_a_pinned_instruction_that_differs_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'PINS', (('seg_0AB9_03.asm', '1A56', 'cmp byte ptr [0xd6de], 0'),))
    assert check.pin_problems()
