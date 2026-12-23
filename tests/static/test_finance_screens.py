"""T495 (F490): the finance screens `1B55:38EF`, `2DB9` and `2B43`: the listing, the call sites, the rules against the machine code, the record."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t495_check", ROOT / "runs/T495/check.py")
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
    assert check.caller_problems({'2DB9': (r'call 0x(?:2db9|12db9|ffff2db9)\b', [('seg_1B55_06.asm', '3AFE')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("for row, off in ((6, 0x1E), (8, 0x26),", "for row, off in ((6, 0x1E), (8, 0x27),"),
    ("count = (0x96 - r.ds[0xD9E5 + club]) & 0xFF", "count = (0x95 - r.ds[0xD9E5 + club]) & 0xFF"),
    ("x = (c - 0x7A120) & M32", "x = (c - 0x7A121) & M32"),
    ("ok = int(signed32(x) <= signed32(neg))", "ok = int(signed32(x) < signed32(neg))"),
    ("r.put_rec(m, 2, 0x1D, 2)", "r.put_rec(m, 2, 0x1C, 2)"),
    ("r.put_rec(m, 0x46, (r.recd(m, 0x46) + cost) & M32, 4)", "r.put_rec(m, 0x46, (r.recd(m, 0x46) - cost) & M32, 4)"),
    ("if key == 5:", "if key == 4:"),
    ("elif r.ds[0xDE88] == 0xD:\n            r.call('f0b53'", "elif r.ds[0xDE88] == 0xC:\n            r.call('f0b53'"),
]


def test_each_mutant_of_the_model_is_found():
    for old, new in MUTANTS:
        assert check.all_problems(mutated_model(old, new)) != [], (old, new)


def test_the_record_is_the_one_the_code_gives():
    rec = json.loads(check.RECORD.read_text())
    assert check.record_problems(rec) == []
    assert rec['reached']['cases'] == {'cash_flow': 300, 'work': 300, 'stadium': 300}
    broken = json.loads(json.dumps(rec))
    broken['reached']['cases']['work'] = 1
    assert check.record_problems(broken)
