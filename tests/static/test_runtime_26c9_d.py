"""T523 (F518): the 26C9 runtime routines 0353, 0218, 021F, 0B53, 0B6D, 0BD2, 0C44: the listing, the call sites, the rules against the machine code, the record."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t523_check", ROOT / "runs/T523/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def mutated_model(old, new):
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


def test_the_listing_matches_its_pins_and_the_call_sites_are_the_recorded_ones():
    assert check.listing_problems() == []
    rec = json.loads(check.RECORD.read_text())
    bad = dict(rec)
    bad['cited'] = [[a, 'nop' if i == 7 else t] for i, (a, t) in enumerate(rec['cited'])]
    assert check.listing_problems(bad)
    bad = dict(rec)
    bad['call_sites'] = {**rec['call_sites'], '0353': []}
    assert check.listing_problems(bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems(count=60) == []
    assert check.claim_problems() == []


MUTANTS = [
    ("    v = n + 7", "    v = n + 8"),
    ("    total = min(old + n, 255)", "    total = min(old + n, 254)"),
    ("    return len(a) == len(b), len(a) < len(b)", "    return len(a) == len(b), len(a) <= len(b)"),
    ("        if al == 1:", "        if al == 2:"),
    ("        ch = (nibble + 0x30) & 0xFF", "        ch = (nibble + 0x31) & 0xFF"),
]


def test_each_mutant_of_the_model_is_found():
    for old, new in MUTANTS:
        assert check.all_problems(mutated_model(old, new), count=60) != [], (old, new)


def test_the_record_reaches_every_branch_it_names():
    rec = json.loads(check.RECORD.read_text())
    assert len(rec['routines']) == 7 and all(v > 0 for v in rec['reached'].values())
    assert check.record_problems(rec) == []
