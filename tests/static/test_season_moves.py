"""T491 (F486): the season's end-of-year list moves `06E8:27AA`, `2836`, `28E5`, `2956`, `29E7` and `2A76`: the listing, the call sites, the rules against the machine code, the record."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t491_check", ROOT / "runs/T491/check.py")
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
    assert check.caller_problems({'2A76': (r'call (?:far 06E8:2A76|0x(?:2a76|12a76|ffff2a76))\b', [('seg_06E8_04.asm', '2B1F')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("r.ds[0x360 + int(e == p8)]", "r.ds[0x360 + int(e == p6)]"),
    ("for p in range(1, 0xB1):", "for p in range(1, 0xB0):"),
    ("pair(r, r.ds[0x2D7 + j] + i, r.ds[0x2D7 + j] - 3 + i)", "pair(r, r.ds[0x2D7 + j] + i, r.ds[0x2D7 + j] - 2 + i)"),
    ("r.move(0xD7D6, 0xD4FC, 0xB0)", "r.move(0xD4FC, 0xD7D6, 0xB0)"),
    ("for t in range(0x11, 0x51):", "for t in range(0x11, 0x50):"),
    ("if r.level(c) == 0 and r.home(c):\n                done = False\n                r.move(0xD7E7", "if r.level(c) == 1 and r.home(c):\n                done = False\n                r.move(0xD7E7"),
    ("r.move(0xD7E7, 0xD7E6, 0x4F)", "r.move(0xD7E7, 0xD7E6, 0x4E)"),
]


def test_each_mutant_of_the_model_is_found():
    for old, new in MUTANTS:
        assert check.all_problems(mutated_model(old, new)) != [], (old, new)


def test_the_record_is_the_one_the_code_gives():
    rec = json.loads(check.RECORD.read_text())
    assert check.record_problems(rec) == []
    assert rec['reached']['cases'] == {'pair': 300, 'promote': 300, 'tail_first': 300, 'head_fill': 300, 'tail_fill': 300, 'season': 300}
    broken = json.loads(json.dumps(rec))
    broken['reached']['cases']['season'] = 1
    assert check.record_problems(broken)
