"""T467 (F462): the Players screen `0AB9:CBF0`: the listing, the call sites, the rules against the machine code, the record."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t467_check", ROOT / "runs/T467/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def mutated_model(old, new):
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


def test_the_listing_matches_its_pin_and_the_call_sites_are_the_stated_ones():
    assert check.listing_problems() == []
    assert check.caller_problems() == []
    assert check.caller_problems({'CBF0': (r'call (?:far 0AB9:CBF0|0x(?:cbf0|1cbf0|ffffcbf0))\b', [('seg_0006_03.asm', '1D66')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("if s.d(0xD91) == 0:", "if s.d(0xD91) != 0:"),
    ("exit_loop = key == 1 and s.f(-0xA) == 0", "exit_loop = key == 1"),
    ("if key == 0x72:", "if key == 0x52:"),
    ("elif cls in (7, 8):", "elif cls in (7, 9):"),
    ("s.call('reorder', club, mlist, gseg)", "s.call('reorder', club, rec, cseg)"),
    ("for k in range(1, 0x15):\n        o = (gbase", "for k in range(1, 0x14):\n        o = (gbase"),
    ("s.call('trade', s.d(0x37E), w)", "s.call('trade', w, s.d(0x37E))"),
]


def test_each_mutant_of_the_model_is_found():
    for old, new in MUTANTS:
        assert check.all_problems(mutated_model(old, new)) != [], (old, new)


def test_the_record_is_the_one_the_code_gives():
    rec = json.loads(check.RECORD.read_text())
    assert check.record_problems(rec) == []
    assert rec['reached']['cases'] == 400
    broken = json.loads(json.dumps(rec))
    broken['reached']['cases'] = 1
    assert check.record_problems(broken)
