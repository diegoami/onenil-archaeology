"""T368 (F363): the VGA routines `24BC:1B83`, `1B97`, `1BE8` and the speaker routines `232A:022E`, `0240`, `0256`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import signal
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t368_check", ROOT / "runs/T368/check.py")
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
    assert check.build_state(check.call('SOFF', (), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('VGA_INDEX = 0x3CE', 'VGA_INDEX = 0x3C4'),
    ('VGA_DATA = 0x3CF', 'VGA_DATA = 0x3CD'),
    ('SPEAKER = 0x61', 'SPEAKER = 0x60'),
    ('TIMER_MODE = 0x43', 'TIMER_MODE = 0x42'),
    ('MUTE = 0xA2EC', 'MUTE = 0xA2ED'),
    ('ROW = 0x140', 'ROW = 0x13F'),
    ('GLYPH_ROWS = 8', 'GLYPH_ROWS = 7'),
    ('FILL_LINES = 9', 'FILL_LINES = 8'),
    ("calls += [('out', VGA_INDEX, 5), ('out', VGA_DATA, v & 0xFF)]", "calls += [('out', VGA_INDEX, 5), ('out', VGA_DATA, v & 0xF)]"),
    ("calls += [('out', VGA_INDEX, 5), ('out', VGA_DATA, v & 0xFF)]", "calls += [('out', VGA_DATA, v & 0xFF), ('out', VGA_INDEX, 5)]"),
    ("calls += [('out', VGA_INDEX, 8), ('out', VGA_DATA, 0xFF)]", "calls += [('out', VGA_INDEX, 8), ('out', VGA_DATA, 0x7F)]"),
    ("        video[0xFFFF] = al ", "        video[0xFFFE] = al "),
    ("            start = toff + data[doff + 1 + k] * bl", "            start = toff + data[doff + 1 + k] * 8"),
    ("                video[d] = bh\n", "                video[d] = al\n"),
    ("                d = (d + step) & 0xFFFF\n            di = (di + 1) & 0xFFFF", "                d = (d + step) & 0xFFFF\n            di = (di + step) & 0xFFFF"),
    ("            di = (di + 1) & 0xFFFF\n    elif name == 'GLYPH'", "            di = (di + 2) & 0xFFFF\n    elif name == 'GLYPH'"),
    ("        columns = data[doff]\n", "        columns = data[doff] - 1\n"),
    ("            t = (toff + data[doff + 1 + k] * 9) & 0xFFFF", "            t = (toff + data[doff + 1 + k] * 8) & 0xFFFF"),
    ("(bg, fg)[(bits << c) >> 7 & 1]", "(fg, bg)[(bits << c) >> 7 & 1]"),
    ("            di = (di + width) & 0xFFFF\n", "            di = (di + width + 1) & 0xFFFF\n"),
    ("max(limit - total, 0)", "max(limit - total, 1)"),
    ("            fill(video, (voff + total + ROW * line) & 0xFFFF, max(limit - total, 0), bg)", "            fill(video, (voff + total + ROW * line) & 0xFFFF, max(limit - total, 0), fg)"),
    ("            fill(video, (voff + total + ROW * line) & 0xFFFF, max(limit - total, 0), bg)", "            fill(video, (voff + ROW * line) & 0xFFFF, max(limit - total, 0), bg)"),
    ("            fill(video, (voff + total + ROW * line) & 0xFFFF, max(limit - total, 0), bg)", "            fill(video, (voff + total + ROW * line) & 0xFFFF, max(limit, 0), bg)"),
    ("            total += width\n", "            total += 1\n"),
    ("        fg, bg = fg & 0xFF, bg & 0xFF\n", "        fg, bg = bg & 0xFF, fg & 0xFF\n"),
    ("    elif name == 'SOFF' or name == 'SMUTE':\n        if not ds[MUTE]:\n            calls += [('in', SPEAKER), ('out', SPEAKER, queue.pop(0) >> 2 << 2)]", "    elif name == 'SOFF' or name == 'SMUTE':\n        if not ds[MUTE]:\n            calls += [('in', SPEAKER), ('out', SPEAKER, queue.pop(0) >> 2 << 1)]"),
    ("            ds[MUTE] = int(not ds[MUTE])", "            ds[MUTE] = int(ds[MUTE] == 0 or ds[MUTE] == 1)"),
    ("            ds[MUTE] = int(not ds[MUTE])", "            ds[MUTE] = 1"),
    ("calls += [('out', TIMER_MODE, 0xB6), ('in', SPEAKER), ('out', SPEAKER, queue.pop(0) | 3)]", "calls += [('out', TIMER_MODE, 0xB6), ('in', SPEAKER), ('out', SPEAKER, queue.pop(0) | 1)]"),
    ("calls += [('out', TIMER_MODE, 0xB6), ('in', SPEAKER), ('out', SPEAKER, queue.pop(0) | 3)]", "calls += [('in', SPEAKER), ('out', TIMER_MODE, 0xB6), ('out', SPEAKER, queue.pop(0) | 3)]"),
    ("calls += [('out', TIMER_MODE, 0xB6), ('in', SPEAKER), ('out', SPEAKER, queue.pop(0) | 3)]", "calls += [('out', TIMER_MODE, 0xB4), ('in', SPEAKER), ('out', SPEAKER, queue.pop(0) | 3)]"),
    ("        buf[(at + i) & 0xFFFF] = value & 0xFF", "        buf[(at + i) & 0xFFFE] = value & 0xFF"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    signal.signal(signal.SIGALRM, _timeout)
    signal.alarm(40)                        # a wrong reading may loop for ever: that too is a rule found wrong
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []
    except MutantTimeout:
        found = True
    finally:
        signal.alarm(0)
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
