"""T344 (F339): the player screen `0AB9:C4CD`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import resource
import signal
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t344_check", ROOT / "runs/T344/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


class MutantTimeout(BaseException):         # not an Exception: the checker's own `except Exception` must not swallow it
    pass


def _timeout(signum, frame):
    raise MutantTimeout('a mutant ran too long')


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng, name) for name in check.NAMES for _ in range(40)] + [n[1:4] for n in check.NAMED] + check.boundary_cases()


SMALL = small_cases()


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    mod.__file__ = str(check.HERE / 'model.py')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing and the tables

def test_the_listing_holds_every_pinned_routine_and_cited_instruction():
    assert check.listing_problems() == []


@pytest.mark.parametrize('key', sorted(check.PINS))
def test_a_changed_routine_is_found(key):
    name = check.PINS[key][0]
    lines = check.read_listing(name).splitlines()
    head = next(i for i, l in enumerate(lines) if l.startswith(f'; ---- routine {key[0]}:{key[1]}'))
    body = next(i for i in range(head + 1, len(lines)) if lines[i][:4].isalnum() and lines[i][4:6] == '  ')
    lines[body] = lines[body][:6] + ('00' if lines[body][6:8] != '00' else '01') + lines[body][8:]
    problems = check.listing_problems(read=lambda n: '\n'.join(lines) if n == name else check.read_listing(n))
    assert f'{key[0]}:{key[1]} in {name} changed' in problems


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0006_01.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0006_01.asm']


@pytest.mark.parametrize('site', check.CITED[::7] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


def test_the_named_claims_set_the_state_they_name():
    """Each named call writes whole data-segment addresses (the lesson of T280)."""
    for claim, routine, args, spec in check.NAMED:
        for key in spec['ds']:
            assert 0 <= key < 0x10000, claim
    assert check.build_state(check.call('C4CD', (3,), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('DS_SEG, SS_SEG = 0x2864, 0x9000', 'DS_SEG, SS_SEG = 0x2865, 0x9000'),
    ('BP = 0xFFE8', 'BP = 0xFFE6'),
    ('KEY, LAST_KEY, ITEM = 0xDE88, 0xDE8A, 0xCD4', 'KEY, LAST_KEY, ITEM = 0xDE88, 0xDE89, 0xCD4'),
    ('HOTKEYS = {0x52: 1, 0x43: 2, 0x53: 3, 0x55: 4, 0x54: 5, 0x4E: 6, 0x46: 7}', 'HOTKEYS = {0x52: 1, 0x43: 2, 0x53: 3, 0x55: 5, 0x54: 4, 0x4E: 6, 0x46: 7}'),
    ('HOTKEYS = {0x52: 1, 0x43: 2, 0x53: 3, 0x55: 4, 0x54: 5, 0x4E: 6, 0x46: 7}', 'HOTKEYS = {0x52: 1, 0x43: 2, 0x53: 3, 0x55: 4, 0x54: 5, 0x4E: 6, 0x46: 8}'),
    ('record = (u16(ds, PLAYERS) + (p * 8 & 0xFFFF)) & 0xFFFF', 'record = (u16(ds, PLAYERS) + (p * 7 & 0xFFFF)) & 0xFFFF'),
    ('other = (u16(ds, EXTRA) + (p * 0xF & 0xFFFF)) & 0xFFFF', 'other = (u16(ds, EXTRA) + (p * 0xE & 0xFFFF)) & 0xFFFF'),
    ('    ds[0x9A2A] = 0\n    done', '    done'),
    ('        if ds[0xD18]:\n            flags[4] = flags[6] = flags[7] = 0', '        if ds[0xD18]:\n            flags[4] = flags[5] = flags[7] = 0'),
    ('        if ds[0xD18]:\n            flags[4] = flags[6] = flags[7] = 0', '        if ds[0xD18]:\n            flags[4] = flags[6] = 0'),
    ("        if not reg['players'][(record + 7) & 0xFFFF]:\n            flags[1] = 0", "        if reg['players'][(record + 7) & 0xFFFF]:\n            flags[1] = 0"),
    ("        if reg['extra'][(other + 0xD) & 0xFFFF] == 2:\n            flags[3] = 0\n        else:\n            flags[4] = 0", "        if reg['extra'][(other + 0xD) & 0xFFFF] == 2:\n            flags[4] = 0\n        else:\n            flags[3] = 0"),
    ("        if reg['extra'][(other + 0xD) & 0xFFFF] == 2:\n            flags[3] = 0", "        if reg['extra'][(other + 0xD) & 0xFFFF] == 3:\n            flags[3] = 0"),
    ("        if reg['players'][(record + 1) & 0xFFFF] < 0x12:\n            flags[2] = flags[3] = flags[4] = flags[6] = 0", "        if reg['players'][(record + 1) & 0xFFFF] <= 0x12:\n            flags[2] = flags[3] = flags[4] = flags[6] = 0"),
    ('            flags[2] = flags[3] = flags[4] = flags[6] = 0', '            flags[2] = flags[3] = flags[4] = flags[5] = 0'),
    ('            flags[2] = flags[3] = flags[4] = flags[6] = 0', '            flags[2] = flags[3] = flags[4] = 0'),
    ("        if reg['extra'][(other + 0xD) & 0xFFFF] == 3:\n            flags[7] = 0", "        if reg['extra'][(other + 0xD) & 0xFFFF] == 3:\n            flags[6] = 0"),
    ("        stub('232A:052F', DS_SEG, 0x6322, DS_SEG, BUFFER)\n        stub('232A:052F', DS_SEG, 0x437A, DS_SEG, BUFFER)", "        stub('232A:052F', DS_SEG, 0x437A, DS_SEG, BUFFER)\n        stub('232A:052F', DS_SEG, 0x6322, DS_SEG, BUFFER)"),
    ("        stub('0AB9:95B3', p)", "        stub('0AB9:95B3', p + 1)"),
    ("        stub('1B55:724A', p, reg['players'][(record + 6) & 0xFFFF])", "        stub('1B55:724A', p, reg['players'][(record + 7) & 0xFFFF])"),
    ("        stub('26C9:0C6F', reg['names'][(u16(ds, NAMES) + p) & 0xFFFF])", "        stub('26C9:0C6F', reg['names'][(u16(ds, NAMES) + p + 1) & 0xFFFF])"),
    ("        stub('26C9:0BD2', 0x0AB9, 0xC4CB)", "        stub('26C9:0BD2', 0x0AB9, 0xC4CC)"),
    ("        stub('1B55:44DC', p)", "        stub('1B55:44DC', p + 1)"),
    ("        stub('232A:041B', name_word, SS_SEG, (BP - 0x10C) & 0xFFFF, 3, 0x3C, DS_SEG, BUFFER)", "        stub('232A:041B', name_word, SS_SEG, (BP - 0x10C) & 0xFFFF, 3, 0x3D, DS_SEG, BUFFER)"),
    ("        stub('232A:0203', ds[(0xCCB + ds[ITEM]) & 0xFFFF], 0x3B, 0x11)", "        stub('232A:0203', ds[(0xCCB + ds[ITEM]) & 0xFFFF], 0x3B, 0x12)"),
    ("        for k in range(1, 9):\n            stub('26C9:0C6F'", "        for k in range(1, 8):\n            stub('26C9:0C6F'"),
    ("            stub('26C9:0C6F', ds[(0xA2EA + flags[k]) & 0xFFFF])", "            stub('26C9:0C6F', ds[(0xA2EB + flags[k]) & 0xFFFF])"),
    ('ds[(0xCCB + k) & 0xFFFF], 0x4D, DS_SEG, BUFFER)', 'ds[(0xCCB + k) & 0xFFFF], 0x4E, DS_SEG, BUFFER)'),
    ("        stub('232A:0F8B', DS_SEG, ITEM, 8)", "        stub('232A:0F8B', DS_SEG, ITEM, 9)"),
    ("            ds[KEY] = queue['232A:0F8B'].pop(0) & 0xFF\n", "            ds[KEY] = queue['232A:0F8B'].pop(0) & 0x7F\n"),
    ("                ds[ITEM] = queue['232A:0F8B'].pop(0) & 0xFF", "                ds[ITEM] = queue['232A:0F8B'].pop(0) & 0x7"),
    ('        if ds[KEY] == 0x72:\n            chosen = 1', '        if ds[KEY] == 0x71:\n            chosen = 1'),
    ("            action = answer('26C9:1986') & 0xFF", "            action = answer('26C9:1986')"),
    ('            if chosen is None and ds[KEY] == 2 and ds[ITEM] == 1:', '            if chosen is None and ds[KEY] == 2:'),
    ('            if chosen is None and ds[KEY] == 2 and ds[ITEM] == 1:', '            if chosen is None and ds[KEY] == 2 and ds[ITEM] == 2:'),
    ('                ds[LAST_KEY] = 0x72', '                ds[LAST_KEY] = 0x71'),
    ('            ds[LAST_KEY] = ds[KEY]\n', '            ds[LAST_KEY] = 0\n'),
    ('        if ds[KEY] == 1:\n            done = True', '        if ds[KEY] == 1 and ds[ITEM] != 5:\n            done = True'),
    ('        elif ds[KEY] == 0xD:\n            ds[0x9A2A] = 0 if ds[0x9A2A] else 1', '        elif ds[KEY] == 0xD:\n            ds[0x9A2A] = 1'),
    ('        elif ds[KEY] == 0xD:', '        elif ds[KEY] == 0xC:'),
    ('    ds[KEY] = 0\n    return', '    return'),
    ('        elif ds[KEY] == 2 and flags.get(ds[ITEM]):', '        elif ds[KEY] == 2:'),
    ("1: lambda: stub('0AB9:ABD9', p, 1 if ds[LAST_KEY] == 0x72 else 0)", "1: lambda: stub('0AB9:ABD9', p, 1 if ds[LAST_KEY] == 0x73 else 0)"),
    ("1: lambda: stub('0AB9:ABD9', p, 1 if ds[LAST_KEY] == 0x72 else 0)", "1: lambda: stub('0AB9:ABD9', p, 0)"),
    ("5: lambda: stub('0AB9:B271', p, ds[0x37E])", "5: lambda: stub('0AB9:B271', p, ds[0x37F])"),
    ("6: lambda: stub('0AB9:C0A3', p, 0, 0)", "6: lambda: stub('0AB9:C0A3', p, 0, 1)"),
    ('            at = (FRAME + 4 * frame[FRAME - 9] - 0xC) & 0xFFFF', '            at = (FRAME + 4 * frame[FRAME - 9] - 0x8) & 0xFFFF'),
    ("7: lambda: stub('0AB9:A0A4', u16(frame, at + 2), u16(frame, at), ds[0x37E])", "7: lambda: stub('0AB9:A0A4', u16(frame, at), u16(frame, at + 2), ds[0x37E])"),
    ('            done = item in (7, 8)', '            done = item == 8'),
    ('            done = item in (7, 8)', '            done = item == 7'),
    ('            handlers[item]()', '            pass'),
    ('        flags = dict.fromkeys(range(1, 9), 1)', '        flags = dict.fromkeys(range(1, 8), 1)'),
]


def _mutant_cap(old_limit):
    """The address-space cap for one mutant: 6 GiB above what the process already maps (the tests before it in a CI chunk
    can leave it large), never above the limits already set (the #733 pattern)."""
    size = 0
    with open('/proc/self/status') as status:
        for line in status:
            if line.startswith('VmSize:'):
                size = int(line.split()[1]) * 1024
    cap = size + (6 << 30)
    for limit in old_limit:
        if limit != resource.RLIM_INFINITY:
            cap = min(cap, limit)
    return cap


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    signal.signal(signal.SIGALRM, _timeout)
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (_mutant_cap(old_limit), old_limit[1]))      # a looping mutant fails with MemoryError, not an OOM kill
    signal.alarm(40)                        # a wrong reading of the quicksort's scans may never end: that too is a rule found wrong
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []
    except (MutantTimeout, MemoryError):
        found = True
    finally:
        signal.alarm(0)
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['cases'][0]['balanced'] = not record['cases'][0]['balanced']
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
