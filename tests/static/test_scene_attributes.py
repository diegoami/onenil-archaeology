"""T375 (F370): two scene-entry routines of the watched engine, `0AB9:1A4C` and `1AE2`: the listing, the call sites, the rules against the machine code, the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t375_check", ROOT / "runs/T375/check.py")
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
    assert check.caller_problems({'1AE2': (r'call 0x(?:ffff)?1ae2\b', [('seg_0AB9_02.asm', '0000')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("if number == 4 and data[0xD6DD] == 0:", "if number == 4 and data[0xD6DD] != 0:"),
    ("if number == 4 and data[0xD6DD] == 0:", "if number == 3 and data[0xD6DD] == 0:"),
    ("if number < 5:", "if number < 4:"),
    ("events.append(('count', (byte, number + 4)))", "events.append(('count', (byte, number + 3)))"),
    ("state['p15'][pid][0xA]", "state['p15'][pid][0x9]"),
    ("if values['count'].pop(0) & 0xFF:\n", "if not values['count'].pop(0) & 0xFF:\n"),
    ("events.append(('count', (byte, number)))", "events.append(('count', (byte, number + 1)))"),
    ("state['clubs'][club][57]", "state['clubs'][club][56]"),
    ("data[0xD6E4 + 2 * side]", "data[0xD6E4 + side]"),
    ("if signed(rec[6]) < 0x20:", "if rec[6] < 0x20:"),
    ("if signed(rec[6]) < 0x20:", "if signed(rec[6]) <= 0x20:"),
    ("t = (signed(rec[6]) + 1) & 0xFFFF", "t = (signed(rec[6]) + 2) & 0xFFFF"),
    ("if data[(0xD1CE + same) & 0xFFFF] == 0:", "if data[(0xD1CE + same) & 0xFFFF] != 0:"),
    ("same = int(p8[0] == word(data, 0xD6E6))", "same = int(p8[0] != word(data, 0xD6E6))"),
    ("t = (fill + 0x20) & 0xFFFF", "t = (fill + 0x21) & 0xFFFF"),
    ("if number >= 0x15:", "if number > 0x15:"),
    ("t = (t + signed(rec[8])) & 0xFFFF", "t = (t + rec[8]) & 0xFFFF"),
    ("events = [('rate', (number, pid))]", "events = [('rate', (pid, number))]"),
    ("if entry[0x16] != 0:", "if entry[0x16] == 0:"),
    ("t = ((((t * v) & 0xFFFF) >> 8) + (v >> 2)) & 0xFFFF", "t = ((((t * v) & 0xFFFF) >> 8) + (v >> 3)) & 0xFFFF"),
    ("t = ((((t * v) & 0xFFFF) >> 8) + (v >> 2)) & 0xFFFF", "t = (((t * v) >> 8) + (v >> 2)) & 0xFFFF"),
    ("if data[(0x9FB + number) & 0xFFFF] != 0:", "if data[(0x9FA + number) & 0xFFFF] != 0:"),
    ("t = (t + entry[0x12]) & 0xFFFF", "t = (t + entry[0x13]) & 0xFFFF"),
    ("if entry[7] < 0xC and data[0xD29] != 0:", "if entry[7] <= 0xC and data[0xD29] != 0:"),
    ("t = (t + (t >> 4)) & 0xFFFF", "t = (t + (t >> 5)) & 0xFFFF"),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'scene/1' and rec['cases'] == {k: 500 for k in check.KINDS}
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['cases']['strength'] += 1
    assert check.record_problems(bad)
