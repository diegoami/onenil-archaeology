"""T657 / F652: the player's own actions at the main menu. The claims hold on the committed records, and each wrong
claim is refused."""
import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t657_check', ROOT / 'runs/T657/check.py')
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


def value(key, new):
    return lambda c: c['values'].__setitem__(key, new)


WRONG_CLAIMS = {
    'opening the squad screen writes nothing': visit('squad-look', 3, {}),
    'a release draws': visit('release-15', 1, 1),
    'a release leaves the week as it was': visit('release-15', 2, 23006),
    'the trialist is released': visit('youth-release', 3, {'players15': 1}),
    'listing changes two bytes': visit('list-15', 3, {'players15': 2}),
    'an own tactic changes the unwatched week': visit('own-row1', 4, {'players15', 'finance'}),
    'leaving the contract screen draws nothing': visit('contract-look', 1, 0),
    'a refused hire writes': visit('hire-refused', 3, {'finance': 1}),
    'the pay-off is one week of wage': value(('release', 'release-15', 'finance', 0, 58), (0, 2850)),
    'the new contract runs 25 weeks': value(('contract', 'contract-15', 'players15', 2595, 12), (25, 25)),
    'a free staff member costs a bonus':
        lambda c: c['visits'].__setitem__('hire-unemployed', ('staff', 0, 22850,
                                                             {'clubs': 1, 'staff': 3, 'finance': 2}, None)),
    'the contract draws only twice':
        lambda c: c['draw_callers'].__setitem__('contract-look', ['1B55:49F4', '1B55:49FC']),
    'a youth costs no pay-off': value(('young', 'young-release', 'finance', 0, 58), (0, 0)),
    'the youth keeps his age after the release': value(('young', 'young-release', 'players8', 2595, 1), (17, 17)),
    'the young release leaves another week': lambda c: c.__setitem__('young_week_equals', ('release', 'release-17')),
    'the menu draws seed the week': lambda c: c.__setitem__('week_first_seed', 245),
}


@pytest.mark.parametrize('name', WRONG_CLAIMS)
def test_a_wrong_claim_is_refused(name):
    claims = copy.deepcopy(check.CLAIMS)
    WRONG_CLAIMS[name](claims)
    assert check.problems(RECORDS, claims)


def test_a_record_that_differs_is_refused():
    records = copy.deepcopy(RECORDS)
    records['seed']['visits']['youth-hire']['week']['image_sha256'] = '0' * 64
    assert check.problems(records)


def test_a_pinned_instruction_that_differs_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'PINS', (('seg_1B55_10.asm', '6781', 'mov byte ptr es:[di + 0xd], 1'),))
    assert check.pin_problems()
