"""T483 (F478): the cups' draw helpers `06E8:0C68`, `0CD0`, `0DCC` and the European cups' draws `120B` and `1384`: the listing, the call sites, the rules against the machine code, the record."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t483_check", ROOT / "runs/T483/check.py")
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
    assert check.caller_problems({'0C68': (r'call 0x(?:c68|1c68|ffffc68)\b', [('seg_06E8_02.asm', '0DD9')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("if r.read('recs', 62 * c - 62 + 0x38) == k & 0xFF and r.sb(frame + c - 0xB9) == 0:", "if r.read('recs', 62 * c - 62 + 0x38) == k & 0xFF and r.sb(frame + c - 0xB9) == 1:"),
    ("if r.sb(outer + x - 0x139) < level:", "if r.sb(outer + x - 0x139) <= level:"),
    ("skip = bool(r.call('allowed', r.ds[0xD4FB + idx]) & 0xFF)", "skip = not bool(r.call('allowed', r.ds[0xD4FB + idx]) & 0xFF)"),
    ("r.call('draw', 0, kind, 0xA, 0x20)", "r.call('draw', 0, kind, 0xB, 0x20)"),
    ("r.call('pair', 1, kind, 0xC, r.read('calendar', c * 0xAE - 0x93 + 1), c)", "r.call('pair', 1, kind, 0xD, r.read('calendar', c * 0xAE - 0x93 + 1), c)"),
    ("table = {0x14: (0xC, 0xA, 0x10), 0x1B: (0x16, 0x14, 8), 0x27: (0x21, 0x1B, 4), 0x30: (0x2B, 0x27, 2)}", "table = {0x14: (0xC, 0xA, 0x10), 0x1B: (0x16, 0x14, 8), 0x27: (0x21, 0x1B, 4), 0x30: (0x2B, 0x27, 4)}"),
    ("if not (week == 0x30 and kind != 8):", "if not (week == 0x30 and kind != 7):"),
    ("r.call('f4b1c', 4, r.ds[0xDCA5 + i])", "r.call('f4b1c', 3, r.ds[0xDCA5 + i])"),
]


def test_each_mutant_of_the_model_is_found():
    for old, new in MUTANTS:
        assert check.all_problems(mutated_model(old, new)) != [], (old, new)


def test_the_record_is_the_one_the_code_gives():
    rec = json.loads(check.RECORD.read_text())
    assert check.record_problems(rec) == []
    assert rec['reached']['cases'] == {'collect': 300, 'pick': 300, 'domestic': 300, 'groups': 300, 'european': 300}
    broken = json.loads(json.dumps(rec))
    broken['reached']['cases']['pick'] = 1
    assert check.record_problems(broken)
