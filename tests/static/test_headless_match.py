"""T459 (F454): the headless match `0AB9:E8F3`, `D904` and `D983`: the listing, the call sites, the rules against the machine code, the record."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t459_check", ROOT / "runs/T459/check.py")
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
    assert check.caller_problems({'E8F3': (r'call 0x(?:e8f3|1e8f3|ffffe8f3)\b', [('seg_0AB9_22.asm', 'EC6D')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("if kind in CUP_KINDS or", "if kind in (3,) or"),
    ("x.ds[0xD086] > 1 and x.ds[0xD087] > 1", "x.ds[0xD086] > 0 and x.ds[0xD087] > 0"),
    ("MAPPED = {12: 10, 22: 20, 33: 27, 43: 39, 53: 48}", "MAPPED = {12: 10, 22: 20, 33: 27, 43: 39, 53: 49}"),
    ("if b <= a:                    # signed", "if b < a:                    # signed"),
    ("x.ds[0xD086 + j] = (x.ds[0xD086 + j] + 1) & 0xFF", "x.ds[0xD086 + j] = (x.ds[0xD086 + j] + 2) & 0xFF"),
    ("chances(x, 3)", "chances(x, 4)"),
    ("x.events.append(('set', (home, 0, c)))", "x.events.append(('set', (home, 1, c)))"),
]


def test_each_mutant_of_the_model_is_found():
    for old, new in MUTANTS:
        assert check.all_problems(mutated_model(old, new)) != [], (old, new)


def test_the_record_is_the_one_the_code_gives():
    rec = json.loads(check.RECORD.read_text())
    assert check.record_problems(rec) == []
    assert rec['reached']['cases'] == {'e8f3': 500, 'd904': 500, 'd983': 500}
    broken = json.loads(json.dumps(rec))
    broken['reached']['cases']['e8f3'] = 1
    assert check.record_problems(broken)
