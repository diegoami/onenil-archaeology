"""T674 / F669: the reload at a club abroad and the week's offer from abroad. The claims hold on the committed record,
and each wrong claim is refused."""
import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t674_check', ROOT / 'runs/T674/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = check.load()


def test_the_claims_hold():
    assert check.problems(RECORD) == []


def week(name, value):
    return lambda c: c['weeks'].__setitem__(name, value)


WRONG_CLAIMS = {
    'a reload changes the first week': week('same-reload', (1, 28514, 0, {})),
    'the sixth week draws the same after a reload': week('inter-reload', (6, 26740, 7, {'1B55:6D7F': 1})),
    'the poked byte leaves the extra draw': week('inter-reload-set', (6, 26741, 8, {'1B55:6D7F': 1})),
    'the reload keeps the byte': lambda c: c['youth_bytes'].__setitem__('inter', (23, 23)),
    'the reload changes the youth': lambda c: c['differs'].__setitem__('inter-reload', {'players15': 1}),
    'the offer from abroad is not taken':
        lambda c: c['offer_weeks'].__setitem__('offer-yes', ((130, 9), (130, 9), 23089, 22988)),
    'the question is asked twice': lambda c: c.__setitem__('asked_at', [23052, 46059]),
}


@pytest.mark.parametrize('name', WRONG_CLAIMS)
def test_a_wrong_claim_is_refused(name):
    claims = copy.deepcopy(check.CLAIMS)
    WRONG_CLAIMS[name](claims)
    assert check.problems(RECORD, claims)


def test_a_record_that_differs_is_refused():
    record = copy.deepcopy(RECORD)
    record['scenarios']['same-reload']['week']['image_sha256'] = '0' * 64
    assert check.problems(record)


def test_a_pinned_instruction_that_differs_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'PINS', (('seg_1B55_10.asm', '6D89', 'jne 0x6dd7'),))
    assert check.pin_problems()
