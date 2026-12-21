"""T463 (F458): the matchday's random events `0AB9:973E`, `97E6`, `9804`, `9840` and the swap `9A67`: the listing, the call sites, the rules against the machine code, the record."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t463_check", ROOT / "runs/T463/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def mutated_model(old, new):
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


def test_the_listing_matches_its_pins_and_the_call_sites_are_the_stated_ones():
    assert check.listing_problems() == []
    assert check.caller_problems() == []
    assert check.caller_problems({'9840': (r'call 0x(?:9840|19840|ffff9840)\b', [('seg_0AB9_22.asm', 'ECE6')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("x.ask('random', 16)", "x.ask('random', 15)"),
    ("x.ask('opponent', opp, club)", "x.ask('opponent', club, opp)"),
    ("(1 << ((n - 1) & 15))", "(1 << (n & 15))"),
    ("if j == 1:", "if j == 2:"),
    ("if j < 3:", "if j < 2:"),
    ("for level in range(1, 6):", "for level in range(1, 5):"),
    ("x.ds[(0xD076 + group) & 0xFFFF] = 0", "x.ds[(0xD076 + group) & 0xFFFF] = 1"),
]


def test_each_mutant_of_the_model_is_found():
    for old, new in MUTANTS:
        assert check.all_problems(mutated_model(old, new)) != [], (old, new)


def test_the_record_is_the_one_the_code_gives():
    rec = json.loads(check.RECORD.read_text())
    assert check.record_problems(rec) == []
    assert rec['reached']['cases'] == {'victim': 400, 'injury': 400, 'card': 400, 'round': 400, 'swap': 400}
    broken = json.loads(json.dumps(rec))
    broken['reached']['cases']['swap'] = 1
    assert check.record_problems(broken)
