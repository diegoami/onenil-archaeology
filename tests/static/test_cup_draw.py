"""T479 (F474): the domestic cups' round draw `06E8:0AD1`, `102E`, `106A` and `1081`: the listing, the call sites, the rules against the machine code, the record."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t479_check", ROOT / "runs/T479/check.py")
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
    assert check.caller_problems({'102E': (r'call 0x(?:102e|1102e|ffff102e)\b', [('seg_06E8_02.asm', '1472')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("0x14: 0x16, 0x1B: 0x21, 0x27: 0x2B, 0x30: 0x35", "0x14: 0x16, 0x1B: 0x21, 0x27: 0x2B, 0x30: 0x34"),
    ("0x1F: ('pair', 0x19, 4)", "0x1F: ('pair', 0x19, 8)"),
    ("if rw in (8, 0x17):", "if rw in (8, 0x18):"),
    ("if rw in (0xE, 0x12, 0x19, 0x1D, 0x23, 0x29):", "if rw in (0xE, 0x12, 0x19, 0x1D, 0x23):"),
    ("r.call('f4b1c', 4, r.ds[0xD4FB + k])", "r.call('f4b1c', 4, r.ds[0xD4FB + k - 1])"),
    ("at = 0xB if kind == 7 else 0xD", "at = 0xB if kind == 3 else 0xD"),
    ("for i in range(1, 0xB1):", "for i in range(1, 0xB0):"),
]


def test_each_mutant_of_the_model_is_found():
    for old, new in MUTANTS:
        assert check.all_problems(mutated_model(old, new)) != [], (old, new)


def test_the_record_is_the_one_the_code_gives():
    rec = json.loads(check.RECORD.read_text())
    assert check.record_problems(rec) == []
    assert rec['reached']['cases'] == {'round': 400, 'second': 400, 'table': 400, 'survivors': 400}
    broken = json.loads(json.dumps(rec))
    broken['reached']['cases']['round'] = 1
    assert check.record_problems(broken)
