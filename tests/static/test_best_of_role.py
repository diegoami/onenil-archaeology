"""T379 (F374): the best-of-role search `0AB9:1455` of the watched engine: the listing, the call sites, the rules against the machine code, the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t379_check", ROOT / "runs/T379/check.py")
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
    assert check.caller_problems({'1455': (r'call 0x(?:ffff)?1455\b', [('seg_0AB9_02.asm', '0000')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("data[cell:cell + 2] = bytes(2)", "data[cell:cell + 2] = bytes([1, 0])"),
    ("cell = (0xCF5C + 10 * side + 2 * role) & 0xFFFF", "cell = (0xCF5C + 10 * side + role) & 0xFFFF"),
    ("cell = (0xCF5C + 10 * side + 2 * role) & 0xFFFF", "cell = (0xCF5C + 9 * side + 2 * role) & 0xFFFF"),
    ("data[0x9F6 + int(role == 5)] + 1", "data[0x9F6 + int(role == 4)] + 1"),
    ("data[0x9F6 + int(role == 5)] + 1", "data[0x9F6 + int(role == 5)]"),
    ("if k > 11:", "if k > 10:"),
    ("data[0xD56 + side] + k", "data[0xD56 + side] + k + 1"),
    ("if values['avail'].pop(0) & 0xFF == 0:", "if values['avail'].pop(0) & 0xFF != 0:"),
    ("take = cached == 0", "take = cached != 0"),
    ("events.append(('entry', (cached,)))", "events.append(('entry', (pid,)))"),
    ("events.append(('rate', (number, other)))", "events.append(('rate', (number, record)))"),
    ("take = second > first", "take = second >= first"),
    ("take = second > first", "take = second < first"),
    ("take = second > first", "take = (second ^ 0x8000) > (first ^ 0x8000)"),
    ("data[cell:cell + 2] = pid.to_bytes(2, 'little')", "data[cell:cell + 2] = (pid + 1).to_bytes(2, 'little')"),
    ("if k == 11:", "if k == 10:"),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'best/1' and rec['cases'] == 600
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['cases'] += 1
    assert check.record_problems(bad)
