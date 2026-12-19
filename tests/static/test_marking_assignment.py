"""T387 (F382): the marking assignment `0AB9:10B9` of the watched engine: the listing, the call sites, the rules against the machine code, the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t387_check", ROOT / "runs/T387/check.py")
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
    ("other = int(side == 0)", "other = int(side != 0)"),
    ("put(entry(side, 1), 0)", "put(entry(side, 2), 0)"),
    ("if state['p8'][pid_of(entry(side, 2))][6] == 1:", "if state['p8'][pid_of(entry(side, 2))][6] == 0:"),
    ("put(entry(side, 2), 0)\n        theirs", "put(entry(side, 3), 0)\n        theirs"),
    ("for j in range(2, 12):\n            record = entry(side, j)\n            pid = pid_of(record)\n            if state", "for j in range(2, 11):\n            record = entry(side, j)\n            pid = pid_of(record)\n            if state"),
    ("if state['p8'][pid][6] != 1 and count(pid, 7) == 0:", "if state['p8'][pid][6] != 1 and count(pid, 8) == 0:"),
    ("if state['p8'][pid][6] != 1 and count(pid, 7) == 0:", "if state['p8'][pid][6] != 1 and count(pid, 7) != 0:"),
    ("if present(record2) != 0:", "if present(record2) == 0:"),
    ("theirs[j] = state['p8'][pid_of(record2)][6]", "theirs[j] = state['p8'][pid][6]"),
    ("if club_word(other, m) == word(data, record + 0x14):", "if club_word(side, m) == word(data, record + 0x14):"),
    ("if club_word(other, m) == word(data, record + 0x14):", "if club_word(other, m) != word(data, record + 0x14):"),
    ("for m in range(2, 12):", "for m in range(2, 11):"),
    ("((0xC, 0xD), (9, 0xB), (5, 8), (1, 1), (2, 4))", "((0xC, 0xD), (9, 0xB), (5, 8), (2, 4), (1, 1))"),
    ("((0xC, 0xD), (9, 0xB), (5, 8), (1, 1), (2, 4))", "((0xC, 0xD), (9, 0xB), (5, 8), (1, 2), (2, 4))"),
    ("if v < lo or v > hi:", "if v < lo or v >= hi:"),
    ("data[(0x9B0 + 14 * i + v) & 0xFFFF]", "data[(0x9B0 + 14 * i + v + 1) & 0xFFFF]"),
    ("for j in range(11, 1, -1):\n                    v", "for j in range(11, 2, -1):\n                    v"),
    ("placed[k] = j", "placed[k] = j + 1"),
    ("if k <= 1:", "if k <= 2:"),
    ("if count(pid, 7) == 0:\n                put(record, 0)", "if count(pid, 7) != 0:\n                put(record, 0)"),
    ("events.append(('count', (state['clubs'][club][57], 8)))", "events.append(('count', (state['clubs'][club][56], 8)))"),
    ("if values['count'].pop(0) & 0xFF == 0:\n                continue", "if values['count'].pop(0) & 0xFF != 0:\n                continue"),
    ("put(record, club_word(other, placed[j]))", "put(record, club_word(side, placed[j]))"),
    ("put(record, club_word(other, placed[j]))", "put(record, club_word(other, placed[j] + 1))"),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'mark/1' and rec['cases'] == 300
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['cases'] += 1
    assert check.record_problems(bad)
