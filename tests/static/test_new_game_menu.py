"""T471 (F466): the new game's main menu loop `0006:1B52`, the page-keys screen `0006:0F7B` and `26C9:1986`: the listing, the call sites, the rules against the machine code, the record."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t471_check", ROOT / "runs/T471/check.py")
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
    assert check.caller_problems({'0F7B': (r'call 0x(?:f7b|1f7b|fffff7b)\b', [('seg_0006_03.asm', '1E51')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("return key - 0x20 if 0x61 <= key <= 0x7A else key", "return key - 0x20 if 0x61 <= key <= 0x7B else key"),
    ("if r.g(3) == 1 or r.g(4) == 2:", "if r.g(3) == 1 or r.g(4) == 1:"),
    ("r.game[4] = (r.g(4) - 1) & 0xFF", "r.game[4] = (r.g(4) - 2) & 0xFF"),
    ("r.call('screen', 4)", "r.call('screen', 5)"),
    ("for i in range(1, 0x1F5):", "for i in range(1, 0x1F4):"),
    ("elif key == 9:", "elif key == 8:"),
    ("cur = cur - 7 if signed(cur) > 7 else 1", "cur = cur - 7 if signed(cur) > 7 else 2"),
    ("r.call('row', last, hi, 1, 0)", "r.call('row', last, hi, 0, 1)"),
]


def test_each_mutant_of_the_model_is_found():
    for old, new in MUTANTS:
        assert check.all_problems(mutated_model(old, new)) != [], (old, new)


def test_the_record_is_the_one_the_code_gives():
    rec = json.loads(check.RECORD.read_text())
    assert check.record_problems(rec) == []
    assert rec['reached']['cases'] == {'menu': 600, 'pages': 600, 'upper': 600}
    broken = json.loads(json.dumps(rec))
    broken['reached']['cases']['menu'] = 1
    assert check.record_problems(broken)
