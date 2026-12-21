"""T475 (F470): the competitions' sorts `01EF:3FC3`, `40A1`, `41EC` and `4227`: the listing, the call sites, the rules against the machine code, the record."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t475_check", ROOT / "runs/T475/check.py")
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
    assert check.caller_problems({'41EC': (r'call (?:far 01EF:41EC|0x(?:41ec|141ec|ffff41ec))\b', [('seg_01EF_07.asm', '4B7F')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("while self.key(which, self.ds[array + i]) > pivot:", "while self.key(which, self.ds[array + i]) >= pivot:"),
    ("while self.key(which, self.ds[array + j]) < pivot:", "while self.key(which, self.ds[array + j]) <= pivot:"),
    ("if dp < dc or (dp == dc and gf_c > gf_p):", "if dp <= dc or (dp == dc and gf_c > gf_p):"),
    ("if dp < dc or (dp == dc and gf_c > gf_p):", "if dp < dc or (dp == dc and gf_c >= gf_p):"),
    ("dc, dp = dc - 256 if dc > 127 else dc, dp - 256 if dp > 127 else dp", "dc, dp = dc, dp"),
    ("for a in (1, 5):", "for a in (1, 4):"),
    ("for i in range(a + 1, b + 1):", "for i in range(a + 2, b + 1):"),
]


def test_each_mutant_of_the_model_is_found():
    for old, new in MUTANTS:
        assert check.all_problems(mutated_model(old, new)) != [], (old, new)


def test_the_record_is_the_one_the_code_gives():
    rec = json.loads(check.RECORD.read_text())
    assert check.record_problems(rec) == []
    assert rec['reached']['cases'] == {'quick_groups': 400, 'tie': 400, 'groups_sort': 400, 'quick_table': 400}
    broken = json.loads(json.dumps(rec))
    broken['reached']['cases']['tie'] = 1
    assert check.record_problems(broken)
