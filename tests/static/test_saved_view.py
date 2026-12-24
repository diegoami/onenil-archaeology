"""T676 / F671: the saved view in the next watched match. The claims hold on the records, and each wrong claim is
refused."""
import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t676_check', ROOT / 'runs/T676/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORDS = check.load()


def test_the_claims_hold():
    assert check.problems(RECORDS) == []


WRONG_CLAIMS = {
    'the match resets the view': lambda c: c['draws'].__setitem__(1, 176134),
    'view 1 ends with the same result': lambda c: c['result'].__setitem__(1, [1, 4]),
    'the runs part at another draw': lambda c: c.__setitem__('first_difference', 255),
    'the first difference is a player\'s choice': lambda c: c.__setitem__('refusal_draw', ('0AB9:1E95', 19)),
}


@pytest.mark.parametrize('name', WRONG_CLAIMS)
def test_a_wrong_claim_is_refused(name):
    claims = copy.deepcopy(check.CLAIMS)
    WRONG_CLAIMS[name](claims)
    assert check.problems(RECORDS, claims)


def test_a_write_to_the_byte_is_refused():
    records = copy.deepcopy(RECORDS)
    records[1]['view_writes'] = [[255, 0, '0AB9:86FA', 0, 1]]
    assert check.problems(records)


def test_a_pinned_instruction_that_differs_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'PINS', (('seg_0AB9_14.asm', '86F1', 'lea ax, es:[di + 0x16]'),))
    assert check.pin_problems()
