"""T363 (F358): the sent-off handler `0AB9:6589` of the watched engine: the listing, the call sites, the rule against the machine code, the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t363_check", ROOT / "runs/T363/check.py")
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
    assert check.caller_problems({'6589': (r'call 0x(?:ffff)?6589\b', [('seg_0AB9_11.asm', '69FE')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("if values['may_lose'].pop(0) & 0xFF == 0:", "if values['may_lose'].pop(0) & 0xFF != 0:"),
    ("events.append(('event', (0x33,)))", "events.append(('event', (0x32,)))"),
    ('0xCFE)))', '0xEFE)))'),
    ("events.append(('flags', (pid, side)))", "events.append(('flags', (side, pid)))"),
    ("events.append(('remove', (given,)))", "events.append(('remove', (pid,)))"),
    ('if word(data, 0xD0B4) < 5:', 'if word(data, 0xD0B4) < 6:'),
    ("events.append(('morale', (record, 1, 0xFFFE)))", "events.append(('morale', (record, 1, 2)))"),
    ('other = int(values[\'side\'].pop(0) & 0xFF == 0)', 'other = int(values[\'side\'].pop(0) & 0xFF != 0)'),
    ("if values['present'].pop(0) & 0xFF == 0:\n            events.append(('morale', (rec, 0, 2)))", "if values['present'].pop(0) & 0xFF != 0:\n            events.append(('morale', (rec, 0, 2)))"),
    ("events.append(('morale', (rec, 0, 2)))", "events.append(('morale', (rec, 0, 3)))"),
    ('if p8[pid][6] == 0:\n            data[0xD6E2] = 1', 'if p8[pid][6] != 0:\n            data[0xD6E2] = 1'),
    ("events.append(('notice', (given, club)))", "events.append(('notice', (pid, club)))"),
    ('if p8[other][6] != p8[other][7] and p8[other][6] == p8[pid][6]:', 'if p8[other][6] == p8[other][7] and p8[other][6] == p8[pid][6]:'),
    ('if p8[other][6] != p8[other][7] and p8[other][6] == p8[pid][6]:', 'if p8[other][6] != p8[other][7] and p8[other][6] != p8[pid][6]:'),
    ("events.append(('replace', (1, s3,", "events.append(('replace', (0, s3,"),
    ('if i == 11:', 'if i == 10:'),
    ('for i in range(12, 21):', 'for i in range(12, 20):'),
    ('if p8[q][6] == 0 and p8[q][7] != 0:', 'if p8[q][6] == 0 and p8[q][7] == 0:'),
    ('p8[q][6] = p8[q][7]', 'p8[q][6] = p8[q][7] + 1'),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'sent-off/1' and rec['cases'] == 600 and set(rec['outcomes']) == {'human', 'no replacement', 'refused', 'replaced'}
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['cases'] += 1
    assert check.record_problems(bad)
