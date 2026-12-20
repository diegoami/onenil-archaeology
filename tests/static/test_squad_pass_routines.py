"""T415 (F410): the squad pass `1998:1897` and its step `1998:154E` of the watched engine: the listing, the call sites, the rules against the machine code, the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t415_check", ROOT / "runs/T415/check.py")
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
    ("if flag == 0 and r.count(pid, 2) == 0:\n        if p15[0xC] != 0 and p8[4] > 0x51:\n            if r.ask('chance', (4,)) & 0xFF != 0:\n                p8[4] = (p8[4] - 1) & 0xFF\n        return r.result()", "if flag == 0 and r.count(pid, 2) != 0:\n        if p15[0xC] != 0 and p8[4] > 0x51:\n            if r.ask('chance', (4,)) & 0xFF != 0:\n                p8[4] = (p8[4] - 1) & 0xFF\n        return r.result()"),
    ("if p15[0xC] != 0 and p8[4] > 0x51:\n            if r.ask('chance', (4,)) & 0xFF != 0:\n                p8[4] = (p8[4] - 1) & 0xFF\n        return r.result()", "if p15[0xC] != 0 and p8[4] >= 0x51:\n            if r.ask('chance', (4,)) & 0xFF != 0:\n                p8[4] = (p8[4] - 1) & 0xFF\n        return r.result()"),
    ("if r.ask('chance', (4,)) & 0xFF != 0:\n                p8[4] = (p8[4] - 1) & 0xFF\n        return r.result()", "if r.ask('chance', (4,)) & 0xFF == 0:\n                p8[4] = (p8[4] - 1) & 0xFF\n        return r.result()"),
    ("p8[4] = ((old + 1) if new > old else (old - 1) if new < old else old) & 0xFF\n    return r.result()", "p8[4] = ((old + 1) if new >= old else (old - 1) if new < old else old) & 0xFF\n    return r.result()"),
    ("p8[4] = ((old + 1) if new > old else (old - 1) if new < old else old) & 0xFF\n    return r.result()", "p8[4] = ((old - 1) if new > old else (old + 1) if new < old else old) & 0xFF\n    return r.result()"),
    ("a = k < 12 or r.count(pid, 3) != 0", "a = k < 11 or r.count(pid, 3) != 0"),
    ("a = k < 12 or r.count(pid, 3) != 0", "a = k < 12 or r.count(pid, 3) == 0"),
    ("            if x != 0xFF:\n                r.ask('part', (pid,))", "            if x == 0xFF:\n                r.ask('part', (pid,))"),
    ("if p8[1] < 0x12 and p8[3] < 0xFF:", "if p8[1] <= 0x12 and p8[3] < 0xFF:"),
    ("if p8[1] < 0x12 and p8[3] < 0xFF:", "if p8[1] < 0x12 and p8[3] <= 0xFF:"),
    ("            if k > 11:\n                p15[0xB] &= ~(1 << 2) & 0xFF", "            if k > 12:\n                p15[0xB] &= ~(1 << 2) & 0xFF"),
    ("p15[0xB] &= ~(1 << 2) & 0xFF", "p15[0xB] &= ~(1 << 3) & 0xFF"),
    ("p15[6] = adjust(r, signed_byte(p15[6]), second - first)\n        else:", "p15[6] = adjust(r, signed_byte(p15[6]), first - second)\n        else:"),
    ("            first = r.random(4)\n            second = r.random(2)", "            first = r.random(2)\n            second = r.random(4)"),
    ("if human and p8[1] > 0x13:", "if human and p8[1] >= 0x13:"),
    ("if k > 11 and not human:\n            p8[6] = p8[7]", "if k > 11 and human:\n            p8[6] = p8[7]"),
    ("if r.data[0xD6DD] == 0 or x == 0xFF:", "if r.data[0xD6DD] != 0 or x == 0xFF:"),
    ("if r.data[0xD6DD] == 0 or x == 0xFF:", "if r.data[0xD6DD] == 0 or x == 0xFE:"),
    ("    if p8[7] == 0:\n        add_word(p15, 2, y)", "    if p8[7] != 0:\n        add_word(p15, 2, y)"),
    ("p15[5] = (p15[5] + y) & 0xFF", "p15[5] = (p15[5] + y + 1) & 0xFF"),
    ("p15[6] = adjust(r, signed_byte(p15[6]), r.random(y))", "p15[6] = adjust(r, signed_byte(p15[6]), r.random(y + 1))"),
    ("while signed(x) > 0:", "while x > 0:"),
    ("while signed(x) > 0:", "while signed(x) >= 0:"),
    ("pick = r.random(10) + 1", "pick = r.random(10)"),
    ("        if p8[7] == 0:\n            continue\n        low", "        if p8[7] != 0:\n            continue\n        low"),
    ("low = r.random(word(r.data, 0xD74 + 2 * p8[6]))", "low = r.random(word(r.data, 0xD74 + p8[6]))"),
    ("high = r.random(p8[4])", "high = r.random(p8[3])"),
    ("        if high <= low:", "        if high < low:"),
    ("p15[5] = (p15[5] + 1) & 0xFF\n        add_word(p15, 2, 1)", "p15[5] = (p15[5] + 2) & 0xFF\n        add_word(p15, 2, 1)"),
    ("adjust(r, signed_byte(p15[6]), r.data[0xD1A + p8[6]])", "adjust(r, signed_byte(p15[6]), r.data[0xD1B + p8[6]])"),
    ("        x = (x - 1) & 0xFFFF", "        x = (x - 2) & 0xFFFF"),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'squad/1' and rec['cases'] == {k: 300 for k in check.KINDS}
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['cases']['pass'] += 1
    assert check.record_problems(bad)
