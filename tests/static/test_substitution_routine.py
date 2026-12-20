"""T351 (F346): the substitution routine `0AB9:A94B` of the watched engine: the listing, the call sites, the rule against the machine code, the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t351_check", ROOT / "runs/T351/check.py")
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
    assert check.caller_problems({'A94B': (r'call 0x(?:ffff)?a94b\b', [('seg_0AB9_11.asm', '6760')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("data[0xD6DD] and in_play == 0 and data[0xD6DE + side] == 0", "data[0xD6DD] and in_play == 0 and data[0xD6DE + side] != 0"),
    ("data[0xD6DD] and in_play == 0", "data[0xD6DD] and in_play != 0"),
    ('if on + marked == 0:', 'if on + marked == 1:'),
    ('signed(state[\'p15\'][listed][8]) < 1', 'signed(state[\'p15\'][listed][8]) < 2'),
    ('signed(state[\'p15\'][listed][8]) < 1', 'state[\'p15\'][listed][8] < 1'),
    ('if flag != 0 or (in_play == 0 and on > 0):', 'if flag != 0 and (in_play == 0 and on > 0):'),
    ('if flag != 0 or (in_play == 0 and on > 0):', 'if flag != 0 or (in_play == 0 and on > 1):'),
    ('if in_play == 0:\n            events.append((\'notice\', (index,)))', 'if in_play != 0:\n            events.append((\'notice\', (index,)))'),
    ('p8[other][6] = in_play', 'p8[other][6] = 0'),
    ('swap_a = 2 * chosen - 2', 'swap_a = 2 * chosen'),
    ('0xD146 + 0x28 * side + 2 * chosen', '0xD146 + 0x28 * side + chosen'),
    ('0xD197 + 0x14 * side + chosen', '0xD197 + 0x14 * side + chosen + 1'),
    ("events.append(('after', (chosen, index, side)))", "events.append(('after', (index, chosen, side)))"),
    ('data[0xD076 + i] = 0', 'data[0xD076 + i] = 1'),
    ('for i in range(0xE):', 'for i in range(0xD):'),
    ('slot = (index - base) & 0xFFFF', 'slot = (index - base - 1) & 0xFFFF'),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'substitute/1' and rec['cases'] == 500 and 'after' in rec['last_call']
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['cases'] += 1
    assert check.record_problems(bad)
