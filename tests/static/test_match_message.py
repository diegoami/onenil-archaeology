"""T395 (F390): the match-message routine `0AB9:0577` of the watched engine: the listing, the call sites, the rules against the machine code, the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t395_check", ROOT / "runs/T395/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


def test_the_listing_matches_its_pins_and_the_call_sites_are_the_stated_ones():
    assert check.listing_problems() == []
    assert check.caller_problems() == []
    assert check.caller_problems({'13B8': (r'call 0x(?:ffff)?13b8\b', [('seg_0AB9_02.asm', '0000')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("if ok('ok126d', ()) == 0:", "if ok('ok126d', ()) != 0:"),
    ("if ok('ok06e5', (0x502, CS)) == 0:", "if ok('ok06e5', (0x502, CS)) != 0:"),
    ("call('f0555', (0xDD58, DS, 0x52C, CS, 0x19))", "call('f0555', (0xDD58, DS, 0x52C, CS, 0x1A))"),
    ("data[0xDF02:0xDF04] = bytes(2)", "data[0xDF02:0xDF04] = bytes([1, 0])"),
    ("data[0xDF04:0xDF06] = (4).to_bytes(2, 'little')", "data[0xDF04:0xDF06] = (5).to_bytes(2, 'little')"),
    ("data[0xDF04:0xDF06] = saved.to_bytes(2, 'little')", "data[0xDF04:0xDF06] = (4).to_bytes(2, 'little')"),
    ("f.load(T1, name_of(club_number(0xD6E6)))\n    f.cat(T1, const(0x53A))", "f.load(T1, name_of(club_number(0xD6E4)))\n    f.cat(T1, const(0x53A))"),
    ("f.cat(T1, const(0x53A))", "f.cat(T1, const(0x53B))"),
    ("f.cat(T1, name_of(club_number(0xD6E4)))\n    f.chars(T2", "f.cat(T1, name_of(club_number(0xD6E6)))\n    f.chars(T2"),
    ("f.chars(T2, ('d', 0x970), 2)\n    f.cat(T1, T2)", "f.chars(T2, ('d', 0x970), 1)\n    f.cat(T1, T2)"),
    ("game0 * 3 - 0xB1", "game0 * 3 - 0xB0"),
    ("call('f142b', (game0, table_byte))", "call('f142b', (table_byte, game0))"),
    ("f.cat(T2, T3)", "f.cat(T3, T2)"),
    ("if i <= limit:", "if i < limit:"),
    ("if data[entry] == 0xFF:", "if data[entry] != 0xFF:"),
    ("i = 0x6A4\n", "i = 0x6A5\n"),
    ("(0xA52A + 6 * i)", "(0xA52A + 5 * i)"),
    ("if i < limit:", "if i <= limit:"),
    ("f.cat(V, const(0x543))", "f.cat(V, const(0x544))"),
    ("if f.get(S) >= 0x48:", "if f.get(S) > 0x48:"),
    ("k = 0x48\n", "k = 0x47\n"),
    ("while f.get(f.at(S, k)) != 0x20:", "while f.get(f.at(S, k)) != 0x21:"),
    ("f.sub(V, S, k + 1, (f.get(S) - k) & 0xFFFF)", "f.sub(V, S, k, (f.get(S) - k) & 0xFFFF)"),
    ("f.put(S, k - 1)", "f.put(S, k)"),
    ("f.load(T1, const(0x547))", "f.load(T1, const(0x548))"),
    ("text_result('num', (data[0xD0C5], 0), T2)", "text_result('num', (data[0xD0C4], 0), T2)"),
    ("flag = setflag(int(a != 0 and ok('ok11e3', (1, 0x972, DS)) != 0))", "flag = setflag(int(a != 0 or ok('ok11e3', (1, 0x972, DS)) != 0))"),
    ("if flag == 0:\n        call('f0702', (0x557, CS))", "if flag != 0:\n        call('f0702', (0x557, CS))"),
    ("f.cat(W, V)\n                f.store(W, S, 0x80)\n                if i < limit", "f.cat(V, W)\n                f.store(W, S, 0x80)\n                if i < limit"),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'message/1' and rec['cases'] == 200
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['cases'] += 1
    assert check.record_problems(bad)
