"""T371 (F366): three small routines of the watched engine, `0AB9:1E14`, `1000` and `13B8`: the listing, the call sites, the rules against the machine code, the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t371_check", ROOT / "runs/T371/check.py")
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
    assert check.caller_problems({'13B8': (r'call 0x(?:ffff)?13b8\b', [('seg_0AB9_02.asm', '0000')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("[('f94', (byte & 0xFF, 0, 0, 1))]", "[('f94', (byte & 0xFF, 0, 1, 1))]"),
    ('for i in range(1, 5):', 'for i in range(1, 4):'),
    ('for j in range(11, 1, -1):', 'for j in range(11, 2, -1):'),
    ('if v < lo or v > hi:', 'if v < lo or v >= hi:'),
    ('if v < lo or v > hi:', 'if v <= lo or v > hi:'),
    ('data[(0x9B0 + 14 * i + v) & 0xFFFF]', 'data[(0x9B0 + 13 * i + v) & 0xFFFF]'),
    ("events.append(('pos', ((base - 0x10) & 0xFFFF,)))", "events.append(('pos', ((base - 0x11) & 0xFFFF,)))"),
    ('if k <= 1:', 'if k <= 0:'),
    ('\n            stack[base + k - 0x11] = 0', '\n            stack[base + k - 0x12] = 0'),
    ('\n            stack[base + j - 0x1d] = 0', '\n            stack[base + j - 0x1e] = 0'),
    ('\n            stack[base + k - 0x29] = j\n', '\n            stack[base + k - 0x29] = j - 1\n'),
    ('data[0xD6E4 + 2 * (side & 0xFF)]', 'data[0xD6E4 + (side & 0xFF)]'),
    ("if values['avail'].pop(0) & 0xFF:", "if not values['avail'].pop(0) & 0xFF:"),
    ('if (current ^ 0x8000) - 0x8000 < v:', 'if (current ^ 0x8000) - 0x8000 <= v:'),
    ('if (current ^ 0x8000) - 0x8000 < v:', 'if current < v:'),
    ('for i in range(1, 12):', 'for i in range(1, 11):'),
    ("events.append(('value', (pid,)))\n            current", "events.append(('value', (0,)))\n            current"),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'small/1' and rec['cases'] == {k: 400 for k in check.KINDS}
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['cases']['placer'] += 1
    assert check.record_problems(bad)
