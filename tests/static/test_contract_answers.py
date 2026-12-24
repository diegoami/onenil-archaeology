"""T671 / F666: the week's contract questions. The claims hold on the committed records, and each wrong claim is
refused."""
import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t671_check', ROOT / 'runs/T671/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORDS = check.load()


def test_the_claims_hold():
    assert check.problems(RECORDS) == []


def visit(name, index, new):
    def change(c):
        row = list(c['visits'][name])
        row[index] = new
        c['visits'][name] = tuple(row)
    return change


WRONG_CLAIMS = {
    'a yes leaves the week as a no does': visit('notice-yes', 1, (21407, 16540)),
    'the talks end at the first refusal': visit('notice-yes-refused', 2, 1),
    'a refused notice lists the player': visit('notice-yes-refused', 4, {('players15', 13): (0, 2)}),
    'a refused expiry leaves the player unlisted':
        visit('expiry-refused', 4, {('players15', 9): (215, 217), ('players15', 12): (58, 0)}),
    'three Ups make a four-year contract':
        visit('notice-yes-up3', 3, {('players15', 12): (10, 232), ('finance', 58): (0, 75000)}),
    'a higher wage raises the fee': visit('notice-yes-other', 3, {('players15', 9): (176, 186),
                                                                  ('players15', 12): (10, 232),
                                                                  ('finance', 58): (0, 80000)}),
    'the screen draws nothing': lambda c: c.__setitem__('screen_draws', 0),
}


@pytest.mark.parametrize('name', WRONG_CLAIMS)
def test_a_wrong_claim_is_refused(name):
    claims = copy.deepcopy(check.CLAIMS)
    WRONG_CLAIMS[name](claims)
    assert check.problems(RECORDS, claims)


def test_a_record_that_differs_is_refused():
    records = copy.deepcopy(RECORDS)
    records['expiry']['visits']['expiry-usual']['weeks'][0]['image_sha256'] = '0' * 64
    assert check.problems(records)


def test_a_pinned_instruction_that_differs_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'PINS', (('seg_01EF_01.asm', '00DD', 'cmp byte ptr es:[di + 0xc], 0xb'),))
    assert check.pin_problems()
