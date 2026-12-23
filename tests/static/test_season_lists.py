"""T487 (F482): the season's six-entry list routines `06E8:1BB4`, `1BEE`, `1C24`, `1C86` and the week count `2593`: the listing, the call sites, the rules against the machine code, the record."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t487_check", ROOT / "runs/T487/check.py")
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
    assert check.caller_problems({'2593': (r'call (?:far 06E8:2593|0x(?:2593|12593|ffff2593))\b', [('seg_06E8_04.asm', '269E')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("t = 0x10\n", "t = 0xF\n"),
    ("r.game[0x12 + i] = t & 0xFF", "r.game[0x11 + i] = t & 0xFF"),
    ("for i in (1, 3, 5):", "for i in (2, 4):"),
    ("if r.level(r.game[8 + i]) == 0:", "if r.level(r.game[8 + i]) == 1:"),
    ("for w in range(1, 0x3B):", "for w in range(1, 0x3A):"),
    ("return int(any(r.sb(frame + i - 0xB) == value for i in range(1, 7)))", "return int(any(r.sb(frame + i - 0xB) == value for i in range(1, 6)))"),
    ("return int(any(r.game[8 + i] for i in range(1, 7)))", "return int(any(r.game[8 + i] for i in range(1, 6)))"),
]


def test_each_mutant_of_the_model_is_found():
    for old, new in MUTANTS:
        assert check.all_problems(mutated_model(old, new)) != [], (old, new)


def test_the_record_is_the_one_the_code_gives():
    rec = json.loads(check.RECORD.read_text())
    assert check.record_problems(rec) == []
    assert rec['reached']['cases'] == {'any_left': 400, 'among': 400, 'targets': 400, 'moves': 400, 'weeks': 400}
    broken = json.loads(json.dumps(rec))
    broken['reached']['cases']['moves'] = 1
    assert check.record_problems(broken)
