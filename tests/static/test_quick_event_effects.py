"""T359 (F354): the quick-event routines `0AB9:63E3`, `6489`, `6549` and `6305` of the watched engine: the listing, the call sites, the rules against the machine code, the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t359_check", ROOT / "runs/T359/check.py")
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
    assert check.caller_problems({'6549': (r'call 0x(?:ffff)?6549\b', [('seg_0AB9_11.asm', '0000')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("events = [('event', (0x32,))]", "events = [('event', (0x33,))]"),
    ("(state['game'][2] * 0x28) & 0xFFFF", "(state['game'][2] * 0x27) & 0xFFFF"),
    ('p15[pid][0xB] |= 1 << 4', 'p15[pid][0xB] |= 1 << 5'),
    ("data[at] = (data[at] + 1) & 0xFF                                                 # 6448-644B", "data[at] = (data[at] + 2) & 0xFF                                                 # 6448-644B"),
    ('if word(data, 0xD0B4) < 5:', 'if word(data, 0xD0B4) < 6:'),
    ('if not is_human(data, club):', 'if is_human(data, club):'),
    ('return events, int(taken < 3)                                                # 6499-64CB', 'return events, int(taken < 4)                                                # 6499-64CB'),
    ('if available > 11:', 'if available > 10:'),
    ("if values['available'].pop(0) & 0xFF == 0:", "if values['available'].pop(0) & 0xFF != 0:"),
    ('rec[0xB] |= 1 << 5', 'rec[0xB] |= 1 << 4'),
    ('rec[0xB] &= ~(1 << 4) & 0xFF', 'rec[0xB] &= ~(1 << 3) & 0xFF'),
    ('data[0xCF53] = 1', 'data[0xCF53] = 0'),
    ('if data[0xD074] == 0:                                                            # 6352', 'if data[0xD074] != 0:                                                            # 6352'),
    ('for i in range(1, 0x17):', 'for i in range(1, 0x16):'),
    ("if values['finished'].pop(0) & 0xFF or data[0xD074] != 0:", "if values['finished'].pop(0) & 0xFF == 0 or data[0xD074] != 0:"),
    ('data[0xD0BA], data[0xD0B8] = saved[1], saved[0]', 'data[0xD0BA], data[0xD0B8] = saved[0], saved[1]'),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'effects/1' and rec['cases'] == {k: 300 for k in check.KINDS}
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['cases']['fire'] += 1
    assert check.record_problems(bad)
