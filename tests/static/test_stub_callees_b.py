"""T448 (F443): `0AB9:99C4`, `0AB9:9B42` and `1B55:4B4A` read as machine code: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t448_check", ROOT / "runs/T448/check.py")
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
    assert check.build_state(check.call('00CD', (), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("PLAYERS_AT = 0xD7BA", "PLAYERS_AT = 0xD7BE"),
    ("EXTRA_AT = 0xD7BE", "EXTRA_AT = 0xD7BA"),
    ("CLUBS_AT = 0xD7C2", "CLUBS_AT = 0xD7BE"),
    ("GROUPS = 0xD076", "GROUPS = 0xD077"),
    ("DIVISOR = 0x1287", "DIVISOR = 0x1286"),
    ("SEGMENTS = {0x6000: 'players', 0x7000: 'extra', 0x4000: 'clubs'}", "SEGMENTS = {0x6000: 'extra', 0x7000: 'players', 0x4000: 'clubs'}"),
    ("WINDOW = 0xF7F0", "WINDOW = 0xF7F2"),
    ("        return (queue.get(stub) or [0]).pop(0) & 0xFFFF", "        return (queue.get(stub) or [0]).pop(0) & 0xFF"),
    ("        return regions[SEGMENTS[word(at + 2)]][(word(at) + index + add) & 0xFFFF]", "        return regions[SEGMENTS[word(at + 2)]][(word(at) + index + add) & 0xFFFE]"),
    ("        return regions[SEGMENTS[word(at + 2)]][(word(at) + index + add) & 0xFFFF]", "        return regions[SEGMENTS[word(at + 2)]][(word(at) + index + add) & 0xFFFF] & 0x7F"),
    ("        return (word(CLUBS_AT) + 0x3E * club - 0x3E) & 0xFFFF", "        return (word(CLUBS_AT) + 0x3E * club) & 0xFFFF"),
    ("        return (word(CLUBS_AT) + 0x3E * club - 0x3E) & 0xFFFF", "        return (word(CLUBS_AT) + 0x3F * club - 0x3F) & 0xFFFF"),
    ("        return club(rec, 2 * index - 2) | club(rec, 2 * index - 1) << 8", "        return club(rec, 2 * index - 2) | club(rec, 2 * index) << 8"),
    ("        return club(rec, 2 * index - 2) | club(rec, 2 * index - 1) << 8", "        return club(rec, 2 * index - 2)"),
    ("        return club(rec, 2 * index - 2) | club(rec, 2 * index - 1) << 8", "        return club(rec, 2 * index - 1) | club(rec, 2 * index) << 8"),
    ("        return read(PLAYERS_AT, 8 * ident, byte)", "        return read(PLAYERS_AT, 8 * (ident & 0xFFF), byte)"),
    ("        return read(EXTRA_AT, 15 * ident, byte)", "        return read(EXTRA_AT, 16 * ident, byte)"),
    ("        return parent[at] | parent[at + 1] << 8", "        return parent[at]"),
    ("        k, frame = args\n        rec = record(parent_word(frame, 4))", "        k, frame = args\n        rec = record(parent_word(frame, 6))"),
    ("        ident = slot(rec, k)\n", "        ident = slot(rec, k & 0xFF)\n"),
    ("        if not call('4F89', ident) & 0xFF:\n            group", "        if not call('4F89', ident):\n            group"),
    ("        if not call('4F89', ident) & 0xFF:\n            group", "        if call('4F89', ident) & 0xFF:\n            group"),
    ("            group = p8(ident, 7)\n", "            group = p8(ident, 6)\n"),
    ("            if not best or call('4B4A', slot(rec, best), 1) < call('4B4A', ident, 1):", "            if not best or call('4B4A', slot(rec, best), 1) <= call('4B4A', ident, 1):"),
    ("            if not best or call('4B4A', slot(rec, best), 1) < call('4B4A', ident, 1):", "            if not best or call('4B4A', slot(rec, best), 1) > call('4B4A', ident, 1):"),
    ("            if not best or call('4B4A', slot(rec, best), 1) < call('4B4A', ident, 1):", "            if not best or call('4B4A', ident, 1) < call('4B4A', slot(rec, best), 1):"),
    ("            if not best or call('4B4A', slot(rec, best), 1) < call('4B4A', ident, 1):", "            if not best or call('4B4A', slot(rec, best), 0) < call('4B4A', ident, 1):"),
    ("            if not best or call('4B4A', slot(rec, best), 1) < call('4B4A', ident, 1):", "            if not best or call('4B4A', slot(rec, best), 1) & 0xFF < call('4B4A', ident, 1) & 0xFF:"),
    ("            if not best or call('4B4A', slot(rec, best), 1) < call('4B4A', ident, 1):", "            if call('4B4A', slot(rec, best), 1) < call('4B4A', ident, 1):"),
    ("                ds[(GROUPS + group) & 0xFFFF] = k & 0xFF", "                ds[(GROUPS + group) & 0xFFFF] = k"),
    ("                ds[(GROUPS + group) & 0xFFFF] = k & 0xFF", "                ds[(GROUPS + group) & 0xFFFF] = k & 0x7F"),
    ("                ds[(GROUPS + group) & 0xFFFF] = k & 0xFF", "                ds[(GROUPS + group) & 0xFFFF] = best"),
    ("            best = ds[(GROUPS + group) & 0xFFFF]", "            best = ds[(GROUPS + group) & 0xFF]"),
    ("        seg = word(CLUBS_AT + 2)\n        for i in range(1, 12):", "        seg = word(CLUBS_AT + 2)\n        for i in range(1, 11):"),
    ("        seg = word(CLUBS_AT + 2)\n        for i in range(1, 12):", "        seg = word(CLUBS_AT + 2)\n        for i in range(0, 12):"),
    ("            r = call('9882', ident, seg, rec)", "            r = call('9882', ident, rec, seg)"),
    ("            r = call('9882', ident, seg, rec)", "            r = call('9882', ident, seg, rec) & 0xFF"),
    ("            at = parent_at(frame, -2)\n            parent[at], parent[at + 1] = r & 0xFF, r >> 8\n            swap = False", "            at = parent_at(frame, -2)\n            swap = False"),
    ("            at = parent_at(frame, -2)\n", "            at = parent_at(frame, -4)\n"),
    ("            parent[at], parent[at + 1] = r & 0xFF, r >> 8\n            swap = False", "            parent[at], parent[at + 1] = r & 0xFF, 0\n            swap = False"),
    ("                mine = call('4B4A', ident, 1)\n                other = slot(rec, r)", "                other = slot(rec, r)\n                mine = call('4B4A', other, 1)"),
    ("                swap = call('4B4A', other, 1) > mine or (", "                swap = call('4B4A', other, 1) >= mine or ("),
    ("                swap = call('4B4A', other, 1) > mine or (", "                swap = call('4B4A', other, 1) < mine or ("),
    ("                swap = call('4B4A', other, 1) > mine or (", "                swap = call('4B4A', other, 1) & 0xFF > mine & 0xFF or ("),
    ("                swap = call('4B4A', other, 1) > mine or (p8(ident, 7) != p8(ident, 6) and p8(other, 7) == p8(ident, 6))", "                swap = call('4B4A', other, 1) > mine"),
    ("p8(ident, 7) != p8(ident, 6) and p8(other, 7) == p8(ident, 6))", "p8(ident, 7) != p8(ident, 6) or p8(other, 7) == p8(ident, 6))"),
    ("p8(ident, 7) != p8(ident, 6) and p8(other, 7) == p8(ident, 6))", "p8(ident, 7) == p8(ident, 6) and p8(other, 7) == p8(ident, 6))"),
    ("p8(ident, 7) != p8(ident, 6) and p8(other, 7) == p8(ident, 6))", "p8(ident, 7) != p8(ident, 6) and p8(other, 7) == p8(ident, 7))"),
    ("p8(ident, 7) != p8(ident, 6) and p8(other, 7) == p8(ident, 6))", "p8(ident, 7) != p8(ident, 6) and p8(other, 6) == p8(ident, 6))"),
    ("p8(ident, 7) != p8(ident, 6) and p8(other, 7) == p8(ident, 6))", "p8(ident, 7) != p8(ident, 6) and p8(ident, 7) == p8(ident, 6))"),
    ("            if swap:\n                call('9A67', i, frame)", "            if swap:\n                call('9A67', frame, i)"),
    ("            if swap:\n                call('9A67', i, frame)", "            if swap:\n                call('9A67', i - 1, frame)"),
    ("            elif call('4F89', ident) & 0xFF or call('4F05', ident) & 0xFF or (i == 1 and p8(ident, 7)):", "            elif call('4F05', ident) & 0xFF or call('4F89', ident) & 0xFF or (i == 1 and p8(ident, 7)):"),
    ("            elif call('4F89', ident) & 0xFF or call('4F05', ident) & 0xFF or (i == 1 and p8(ident, 7)):", "            elif call('4F89', ident) & 0xFF or call('4F05', ident) & 0xFF or (i == 2 and p8(ident, 7)):"),
    ("            elif call('4F89', ident) & 0xFF or call('4F05', ident) & 0xFF or (i == 1 and p8(ident, 7)):", "            elif call('4F89', ident) & 0xFF or call('4F05', ident) & 0xFF or (i == 1 and p8(ident, 6)):"),
    ("            elif call('4F89', ident) & 0xFF or call('4F05', ident) & 0xFF or (i == 1 and p8(ident, 7)):", "            elif call('4F89', ident) & 0xFF or call('4F05', ident) & 0xFF or p8(ident, 7):"),
    ("            elif call('4F89', ident) & 0xFF or call('4F05', ident) & 0xFF or (i == 1 and p8(ident, 7)):", "            elif call('4F89', ident) & 0xFF or call('4F05', ident) & 0xFF:"),
    ("            elif call('4F89', ident) & 0xFF or call('4F05', ident) & 0xFF or (i == 1 and p8(ident, 7)):", "            elif call('4F89', ident) or call('4F05', ident) & 0xFF or (i == 1 and p8(ident, 7)):"),
    ("            elif call('4F89', ident) & 0xFF or call('4F05', ident) & 0xFF or (i == 1 and p8(ident, 7)):", "            elif call('4F89', ident) & 0xFF or call('4F05', ident) or (i == 1 and p8(ident, 7)):"),
    ("            elif call('4F89', ident) & 0xFF or call('4F05', ident) & 0xFF or (i == 1 and p8(ident, 7)):", "            elif call('4F89', ident) & 0xFF and call('4F05', ident) & 0xFF or (i == 1 and p8(ident, 7)):"),
    ("                if r:\n                    call('9A67', i, frame)\n                else:", "                if r:\n                    call('9A67', i, frame + 2)\n                else:"),
    ("                    r = call('500B', seg, rec, club(rec, 0x32), p8(ident, 6))", "                    r = call('500B', rec, seg, club(rec, 0x32), p8(ident, 6))"),
    ("                    r = call('500B', seg, rec, club(rec, 0x32), p8(ident, 6))", "                    r = call('500B', seg, rec, club(rec, 0x31), p8(ident, 6))"),
    ("                    r = call('500B', seg, rec, club(rec, 0x32), p8(ident, 6))", "                    r = call('500B', seg, rec, club(rec, 0x32), p8(ident, 7))"),
    ("                    r = call('500B', seg, rec, club(rec, 0x32), p8(ident, 6))", "                    r = call('500B', seg, rec, p8(ident, 6), club(rec, 0x32))"),
    ("                    parent[at], parent[at + 1] = r & 0xFF, r >> 8\n                    if r:", "                    if r:"),
    ("                    parent[at], parent[at + 1] = r & 0xFF, r >> 8\n                    if r:", "                    parent[at], parent[at + 1] = r & 0xFF, 0\n                    if r:"),
    ("                    if r:\n                        call('9A67', i, frame)", "                    if r & 0xFF:\n                        call('9A67', i, frame)"),
    ("                    if r:\n                        call('9A67', i, frame)", "                    if r:\n                        call('9A67', frame, i)"),
    ("        if call('4F89', ident) & 0xFF:\n            value = 0", "        if call('4F89', ident):\n            value = 0"),
    ("        if call('4F89', ident) & 0xFF:\n            value = 0", "        if not call('4F89', ident) & 0xFF:\n            value = 0"),
    ("            fitness = p15(ident, 8) - 256 * (p15(ident, 8) > 127)", "            fitness = p15(ident, 8)"),
    ("            fitness = p15(ident, 8) - 256 * (p15(ident, 8) > 127)", "            fitness = p15(ident, 8) - 256 * (p15(ident, 8) > 128)"),
    ("            fitness = p15(ident, 8) - 256 * (p15(ident, 8) > 127)", "            fitness = p15(ident, 8) - 256 * (p15(ident, 8) > 126)"),
    ("            fitness = p15(ident, 8) - 256 * (p15(ident, 8) > 127)", "            fitness = p15(ident, 7) - 256 * (p15(ident, 7) > 127)"),
    ("            form = p15(ident, 6) - 256 * (p15(ident, 6) > 127)", "            form = p15(ident, 6)"),
    ("            form = p15(ident, 6) - 256 * (p15(ident, 6) > 127)", "            form = p15(ident, 6) - 256 * (p15(ident, 6) > 128)"),
    ("            form = p15(ident, 6) - 256 * (p15(ident, 6) > 127)", "            form = p15(ident, 5) - 256 * (p15(ident, 5) > 127)"),
    ("            value = p8(ident, 4) - 62 + fitness", "            value = p8(ident, 4) - 63 + fitness"),
    ("            value = p8(ident, 4) - 62 + fitness", "            value = p8(ident, 5) - 62 + fitness"),
    ("            value = p8(ident, 4) - 62 + fitness", "            value = p8(ident, 4) - 62"),
    ("            if form < 0x20:\n                value += form", "            if form <= 0x20:\n                value += form"),
    ("            if form < 0x20:\n                value += form", "            if form < 0x1F:\n                value += form"),
    ("            if form < 0x20:\n                value += form", "            if form < 0x20:\n                value += form & 0xFF"),
    ("            elif mode & 0xFF and not p8(ident, 7):", "            elif mode and not p8(ident, 7):"),
    ("            elif mode & 0xFF and not p8(ident, 7):", "            elif mode & 0xFF or not p8(ident, 7):"),
    ("            elif mode & 0xFF and not p8(ident, 7):", "            elif mode & 0xFF and p8(ident, 7):"),
    ("            elif mode & 0xFF and not p8(ident, 7):", "            elif mode & 0xFF and not p8(ident, 6):"),
    ("                value -= int(value / ds[DIVISOR])        # the signed division truncates toward zero", "                value += int(value / ds[DIVISOR])"),
    ("                value -= int(value / ds[DIVISOR])        # the signed division truncates toward zero", "                value -= round(value / ds[DIVISOR])"),
    ("            elif not p8(ident, 7):\n                value += 0x10", "            elif not p8(ident, 7):\n                value += 0x20"),
    ("            elif not p8(ident, 7):\n                value += 0x10", "            elif p8(ident, 7):\n                value += 0x10"),
    ("            value = min(max(value, 0), 0x100)", "            value = min(max(value, 0), 0xFF)"),
    ("            value = min(max(value, 0), 0x100)", "            value = min(value, 0x100)"),
    ("            value = min(max(value, 0), 0x100)", "            value = max(value, 0)"),
    ("            if call('4F05', ident) & 0xFF:\n                value //= 2", "            if call('4F05', ident):\n                value //= 2"),
    ("            if call('4F05', ident) & 0xFF:\n                value //= 2", "            if call('4F05', ident) & 0xFF:\n                value //= 3"),
    ("            if call('4F05', ident) & 0xFF:\n                value //= 2", "            if call('4F05', ident) & 0xFF:\n                value = (value + 1) // 2"),
    ("    return value, calls, {'ds': ds, 'regions'", "    return value & 0xFF if value is not None else None, calls, {'ds': ds, 'regions'"),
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
