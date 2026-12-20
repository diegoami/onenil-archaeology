"""T339 (F334): three small routines of the watched engine, `0AB9:9F6E`, `8599` and `7D86`: the listing, the call sites, the rule against the machine code, the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t339_check", ROOT / "runs/T339/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


def test_the_listing_matches_its_pins_and_the_call_sites_are_the_stated_ones():
    assert check.listing_problems() == []
    assert check.caller_problems() == []
    assert check.caller_problems({'8599': (r'call 0x8599\b', [('seg_0AB9_03.asm', '1971')])})
    bad = [(f, a, 'nop' if i == 4 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ('0x957D + 0x16 * p8[7]', '0x957D + 0x16 * p8[5]'),
    ('0x96B1 + 0x16 * p8[5]', '0x96B1 + 0x16 * p8[7]'),
    ('(p8[4] + 1)', '(p8[4])'),
    ('& 0xFFFF) >> 5', '& 0xFFFF) >> 4'),
    ('rec[7] = role & 0xFF', 'rec[7] = (role + 1) & 0xFF'),
    ('side = side - 256 if side & 0x80 else side', 'side = side'),
    ('squad[2 * slot - 2] | squad[2 * slot - 1] << 8', 'squad[2 * slot] | squad[2 * slot + 1] << 8'),
    ('min(p15[0] | p15[1] << 8, rating)', 'max(p15[0] | p15[1] << 8, rating)'),
    ('if p8[1] > 0x12:', 'if p8[1] >= 0x12:'),
    ('elif p8[1] > 0x11:', 'elif p8[1] > 0x10:'),
    ("(rec[0x12] + 0x20) & 0xFF", "(rec[0x12] + 0x10) & 0xFF"),
    ("events.append(('place', (1, a[2])))", "events.append(('place', (1, a[1])))"),
    ("events.append(('draw', (0x3B, 0, r, a[1])))", "events.append(('draw', (0x3B, 0, r, a[0])))"),
    ('+ 10) & 0xFF', '+ 11) & 0xFF'),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'watch-small/1' and rec['lookup']['cases'] == 150
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['lookup']['cases'] += 1
    assert check.record_problems(bad)
