"""T511 (F506): the 26C9 runtime routines 139F .. 1955: the listing, the call sites, the rules against the machine code, the record."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t511_check", ROOT / "runs/T511/check.py")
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
    bad['call_sites'] = {**rec['call_sites'], '149C': []}
    assert check.listing_problems(bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems(count=60) == []
    assert check.claim_problems() == []


MUTANTS = [
    ("    limit = half - 0x14 & 0xFF", "    limit = half - 0x04 & 0xFF"),
    ("LN2_LOW = (0xD27F, 0x17F7, 0x3172)", "LN2_LOW = (0xD27E, 0x17F7, 0x3172)"),
    ("        if value >> 28:\n            hit('val: overflow')", "        if value >> 29:\n            hit('val: overflow')"),
    ("    st.wr16(DS, 0xA51E, r['dx'])", "    st.wr16(DS, 0xA51E, r['cx'])"),
    ("    return odd_poly(st, x, 0x16F9, 5)", "    return odd_poly(st, x, 0x16F9, 4)"),
]


def test_each_mutant_of_the_model_is_found():
    for old, new in MUTANTS:
        assert check.all_problems(mutated_model(old, new), count=60) != [], (old, new)


def test_the_record_reaches_every_branch_it_names():
    rec = json.loads(check.RECORD.read_text())
    assert len(rec['routines']) == 10 and all(v > 0 for v in rec['reached'].values())
    assert check.record_problems(rec) == []
