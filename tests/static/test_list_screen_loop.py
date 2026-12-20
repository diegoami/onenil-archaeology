"""T383 (F378): the list-screen loop `0AB9:0B53` of the watched engine: the listing, the call sites, the rules against the machine code, the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t383_check", ROOT / "runs/T383/check.py")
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
    ("if start == 0:", "if start != 0:"),
    ("int(data[0xCF47] >= 0x80)", "int(data[0xCF47] >= 0x7F)"),
    ("int(data[0xCF47] >= 0x80)", "int(data[0xCF47] != 0)"),
    ("0x976 + 2 *", "0x975 + 2 *"),
    ("events.append(('copy', (0xDD58, 0x1A82)))", "events.append(('copy', (0xDD58, 0x1A80)))"),
    ("for row in range(0x11, 0, -1):", "for row in range(0x10, 0, -1):"),
    ("for row in range(0x11, 0, -1):", "for row in range(0x11, 1, -1):"),
    ("return data[(0xA52A + 6 * index) & 0xFFFF] == 0xFF", "return data[(0xA52A + 6 * index) & 0xFFFF] == 0"),
    ("(0xA52A + 6 * index)", "(0xA52A + 5 * index)"),
    ("(row + 6, row + 6, (wide - 0x16F) & 0xFFFF, (wide - 0x18F) & 0xFFFF, 0)", "(row + 6, row + 6, (wide - 0x18F) & 0xFFFF, (wide - 0x16F) & 0xFFFF, 0)"),
    ("events.append(('item', ((wide - 0x18F) & 0xFFFF, row + 6, index)))", "events.append(('item', ((wide - 0x18F) & 0xFFFF, row + 5, index)))"),
    ("index = step(0xFFFF)\n", "index = step(1)\n"),
    ("if key in (5, 0xB):", "if key in (5, 0xA):"),
    ("if not last_empty:", "if last_empty:"),
    ("data[0x974 + int(key == 0xB)]", "data[0x974 + int(key != 0xB)]"),
    ("elif key in (6, 0xC):", "elif key in (6, 0xB):"),
    ("data[0x974 + int(key == 0xC)]", "data[0x974 + int(key == 0xB)]"),
    ("if cur != word(data, 0x380):\n                    cur = step(1)\n        elif key == 9:", "if cur == word(data, 0x380):\n                    cur = step(1)\n        elif key == 9:"),
    ("while not empty(cur):", "while empty(cur):"),
    ("for j in range(1, 0x12):", "for j in range(1, 0x11):"),
    ("elif key == 0xA:", "elif key == 0xB:"),
    ("if 1 <= data[0xDE88] <= 2:", "if 1 <= data[0xDE88] <= 3:"),
    ("if 1 <= data[0xDE88] <= 2:", "if 2 <= data[0xDE88] <= 2:"),
    ("events.append(('move', (0xFA0, word(data, 0xD08A), word(data, 0xD096))))", "events.append(('move', (0xFA0, word(data, 0xD096), word(data, 0xD08A))))"),
    ("data[0xDE88] = 0\n    return", "data[0xDE88] = 1\n    return"),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'menu/1' and rec['cases'] == 500
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['cases'] += 1
    assert check.record_problems(bad)
