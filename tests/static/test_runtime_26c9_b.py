"""T507 (F502): the 26C9 runtime routines 07A5 .. 0A03: the listing, the call sites, the rules against the machine code, the record."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t507_check", ROOT / "runs/T507/check.py")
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
    bad['call_sites'] = {**rec['call_sites'], '092C': []}
    assert check.listing_problems(bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems(count=60) == []
    assert check.claim_problems() == []


MUTANTS = [
    ("    n = min(st.rd8(seg, off), 0x7F)\n", "    n = min(st.rd8(seg, off), 0x7E)\n"),
    ("            st.wr16(DS, IORESULT, 0x0F)\n", "            st.wr16(DS, IORESULT, 0x0E)\n"),
    ("        dl = (first & 0xDF) - 0x41 & 0xFF\n", "        dl = (first & 0xDF) - 0x40 & 0xFF\n"),
    ("    st.wr8(SS, buf + 2, 0x5C)\n", "    st.wr8(SS, buf + 2, 0x5D)\n"),
    ("    if signed - n > 0:\n", "    if signed - n > 1:\n"),
    ("        length = ~cx & 0xFF\n", "        length = cx & 0xFF\n"),
    ("        if al in (0x0D, 0x1A):\n", "        if al in (0x0D, 0x1B):\n"),
    ("        if (r['ax'] & 0xFF) < 3:\n", "        if (r['ax'] & 0xFF) < 4:\n"),
]


def test_each_mutant_of_the_model_is_found():
    for old, new in MUTANTS:
        assert check.all_problems(mutated_model(old, new), count=60) != [], (old, new)


def test_the_record_reaches_every_branch_it_names():
    rec = json.loads(check.RECORD.read_text())
    assert len(rec['routines']) == 15 and all(v > 0 for v in rec['reached'].values())
    assert check.record_problems(rec) == []
