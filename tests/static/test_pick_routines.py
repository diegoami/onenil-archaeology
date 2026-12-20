"""T427 (F422): the squad shuffle `1B55:6DE4`, the pick `1B55:6D04` and their wrapper `1B55:6E40`: the listing, the call sites, the rules against the machine code, the record."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t427_check", ROOT / "runs/T427/check.py")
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
    assert check.caller_problems({'6E40': (r'call 0x(?:6e40|16e40|ffff6e40)\b', [('seg_1B55_11.asm', '6EC0')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("if pid == 0 or count >= 5:", "if pid == 0 or count > 5:"),
    ("if tab[pid][0] == key:", "if tab[pid][0] != key:"),
    ("if p8[pid][4] <= r + 0xB4:", "if p8[pid][4] < r + 0xB4:"),
    ("if not 0 < rec[8] < 128:", "if not 0 <= rec[8] < 128:"),
    ("rec[0xB] |= 2 ", "rec[0xB] |= 4 "),
    ("for _ in range(10):", "for _ in range(9):"),
    ("events += [('random', (20,)), ('random', (20,))]", "events += [('random', (19,)), ('random', (20,))]"),
]


def test_each_mutant_of_the_model_is_found():
    for old, new in MUTANTS:
        assert check.all_problems(mutated_model(old, new)) != [], (old, new)


def test_the_record_is_the_one_the_code_gives():
    rec = json.loads(check.RECORD.read_text())
    assert check.record_problems(rec) == []
    assert rec['cases'] == {'shuffle': 200, 'pick': 200, 'wrapper': 200}
    broken = dict(rec, cases={'shuffle': 1, 'pick': 200, 'wrapper': 200})
    assert check.record_problems(broken)
