"""T666: the screens before a shoot-out's first kick. The claims hold on the records, and each wrong claim is
refused."""
import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t666_check', ROOT / 'runs/T666/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORDS = check.load()


def test_the_claims_hold():
    assert check.problems(RECORDS) == []


WRONG_CLAIMS = {
    'a squad screen stands between 8434 and the order screen':
        lambda c: c['waits'].insert(3, (['CBF0'], ['make-substitution', 'esc-exit'], 'Escape')),
    'there is no message before the order screen': lambda c: c['waits'].pop(2),
    'the order screen takes a confirming key': lambda c: c['waits'].append(([], ['order', 'esc-undo'], 'Return')),
    'the squad screen is inside the shoot-out': lambda c: c.__setitem__('draws_at_squad_and_shootout', (8635, 8635)),
    'run A pressed Escape': lambda c: c.__setitem__('run_a', (236279, ['space', 'Escape'] + ['Return'] * 10)),
}


@pytest.mark.parametrize('name', WRONG_CLAIMS)
def test_a_wrong_claim_is_refused(name):
    claims = copy.deepcopy(check.CLAIMS)
    WRONG_CLAIMS[name](claims)
    assert check.problems(RECORDS, claims)


def test_a_record_that_differs_is_refused():
    records = copy.deepcopy(RECORDS)
    records['shoot']['variants']['list']['waits'][1]['screen_sha256'] = '0' * 64
    assert check.problems(records)


def test_a_pinned_instruction_that_differs_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'PINS', (('seg_0AB9_13.asm', '80C6', 'call far 24BC:0C17'),))
    assert check.pin_problems()
