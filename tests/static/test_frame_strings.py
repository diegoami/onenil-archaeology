"""T405 (F400): the marking assignment `0AB9:10B9` from the club and side data to `placed[k]`, with the strings `1000` searches and `26C9:0C6F`/`0BFE`: the listing, the call sites, the rules against the machine code (the string routines for real), the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t405_check", ROOT / "runs/T405/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


SMALL = check.default_cases()[::5]          # every fifth random and dense state: enough to find each wrong reading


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
    assert check.comparison_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ('other = int(side == 0)', 'other = int(side != 0)'),
    ('put(entry(side, 1), 0)', 'put(entry(side, 2), 0)'),
    ('if klass(entry(side, 2)) == 1:', 'if klass(entry(side, 2)) == 0:'),
    ('            if klass(record) != 1 and count(pid_of(record), 7) == 0:', '            if klass(record) != 1 and count(pid_of(record), 8) == 0:'),
    ('            if klass(record) != 1 and count(pid_of(record), 7) == 0:', '            if klass(record) != 1 and count(pid_of(record), 7) != 0:'),
    ('            if klass(record) != 1 and count(pid_of(record), 7) == 0:', '            if klass(record) != 2 and count(pid_of(record), 7) == 0:'),
    ('own[j] = 0 if present(record) else klass(record)', 'own[j] = klass(record) if present(record) else 0'),
    ('own[j] = 0 if present(record) else klass(record)', 'own[j] = 0 if present(record) else klass(record) + 1'),
    ('            else:\n                own[j] = 0\n', '            else:\n                own[j] = 1\n'),
    ('theirs[j] = 0 if present(record2) != 0 else klass(record2)', 'theirs[j] = 0 if present(record2) == 0 else klass(record2)'),
    ('theirs[j] = 0 if present(record2) != 0 else klass(record2)', 'theirs[j] = 0 if present(record2) != 0 else klass(record)'),
    ('if club_word(other, m) == word(data, record + 0x14):', 'if club_word(side, m) == word(data, record + 0x14):'),
    ('if club_word(other, m) == word(data, record + 0x14):', 'if club_word(other, m) != word(data, record + 0x14):'),
    ('for band in sorted(set(BAND.values())):', 'for band in sorted(set(BAND.values()), reverse=True):'),
    ('0xC: 0, 0xD: 0, 9: 1', '0xC: 0, 0xD: 1, 9: 1'),
    ('5: 2, 6: 2, 7: 2, 8: 2, 1: 3, 2: 4', '5: 2, 6: 2, 7: 2, 8: 2, 1: 4, 2: 4'),
    ('1: 3, 2: 4, 3: 4, 4: 4', '1: 3, 2: 4, 3: 4, 4: 3'),
    ('                for j in range(11, 1, -1):\n                    v = theirs[j]', '                for j in range(2, 12):\n                    v = theirs[j]'),
    ('for i in range(1, 5):\n                for j', 'for i in range(4, 0, -1):\n                for j'),
    ('data[(TABLE + 14 * i + v) & 0xFFFF]', 'data[(TABLE + 14 * i + v + 1) & 0xFFFF]'),
    ('data[(TABLE + 14 * i + v) & 0xFFFF]', 'data[(TABLE + 13 * i + v) & 0xFFFF]'),
    ('bytes(own[k] for k in range(2, 12))', 'bytes(own[k] for k in range(3, 12))'),
    ('                    if place == 0:\n                        continue\n                    own[place + 1] = 0', '                    if place == 0:\n                        continue\n                    own[place] = 0'),
    ('                    theirs[j] = 0\n                    placed[place + 1] = j', '                    placed[place + 1] = j'),
    ('                    placed[place + 1] = j', '                    placed[place] = j'),
    ('                    placed[place + 1] = j', '                    placed[place + 1] = j + 1'),
    ('            if count(pid, 7) == 0:\n                put(record, 0)', '            if count(pid, 7) != 0:\n                put(record, 0)'),
    ("events.append(('count', (state['clubs'][club][57], 8)))", "events.append(('count', (state['clubs'][club][56], 8)))"),
    ("if values['count'].pop(0) & 0xFF == 0:\n                continue", "if values['count'].pop(0) & 0xFF != 0:\n                continue"),
    ('put(record, club_word(other, placed[j]))', 'put(record, club_word(side, placed[j]))'),
    ('put(record, club_word(other, placed[j]))', 'put(record, club_word(other, placed[j] + 1))'),
    ('    if not sub or len(sub) > len(text):\n        return 0\n', '    if len(sub) > len(text):\n        return 0\n'),
    ('    return bytes(text).find(bytes(sub)) + 1', '    return bytes(text).rfind(bytes(sub)) + 1'),
    ('    return bytes(text).find(bytes(sub)) + 1', '    return bytes(text).find(bytes(sub))'),
    ('    return bytes([1, byte & 0xFF])', '    return bytes([2, byte & 0xFF])'),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.comparison_problems(model, SMALL) or check.claim_problems(model)


def test_the_string_routines_run_for_real():
    assert check.string_problems() == []
    assert check.ORACLE.pos(b'b', b'abab') == 2 and check.ORACLE.pos(b'', b'ab') == 0 and check.ORACLE.pos(b'ab', b'a') == 0
    assert check.ORACLE.char(7, 0x1207) == bytes([1, 7, 0xEE, 0xEE])


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'mark/1' and rec['cases'] == 900
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['cases'] += 1
    assert check.record_problems(bad)
