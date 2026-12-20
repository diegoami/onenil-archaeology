"""T452 (F447): `0AB9:78B7` and `1B55:3B99` read as machine code: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t452_check", ROOT / "runs/T452/check.py")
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
    ("CFG_AT = 0xD7D2", "CFG_AT = 0xD7CA"),
    ("CAL_AT = 0xD7CA", "CAL_AT = 0xD7D2"),
    ("SEGMENTS = {0x4000: 'cfg', 0x6000: 'cal'}", "SEGMENTS = {0x4000: 'cal', 0x6000: 'cfg'}"),
    ("KEY = 0xDE88", "KEY = 0xDE89"),
    ("SEED_AT = 0xD0C0", "SEED_AT = 0xD0C4"),
    ("SIGNS = 0xA338", "SIGNS = 0xA339"),
    ("HALT = 0xD074", "HALT = 0xD075"),
    ("TAIL = 0xD1CC", "TAIL = 0xD1CD"),
    ("VENUES = 0x113C", "VENUES = 0x113D"),
    ("DS_SEG = 0x2864", "DS_SEG = 0x2865"),
    ("SS_SEG = 0x9000", "SS_SEG = 0x9001"),
    ("START = 0xFFF0", "START = 0xFFF2"),
    ("        return queue[stub].pop(0)\n", "        return queue[stub].pop(0) & 0xFF\n"),
    ("        return regions[SEGMENTS[word(at + 2)]], word(at)", "        return regions[SEGMENTS[word(at + 2)]], word(at) & 0x7FFF"),
    ("        number = table[(offset + 2) & 0xFFFF]", "        number = table[(offset + 2) & 0xFFFE]"),
    ("        number = table[(offset + 2) & 0xFFFF]", "        number = table[(offset + 1) & 0xFFFF]"),
    ("        number = table[(offset + 2) & 0xFFFF]", "        number = table[(offset + 3) & 0xFFFF]"),
    ("        buffer = START - 2 - 2 - 0x102", "        buffer = START - 2 - 2 - 0x104"),
    ("        buffer = START - 2 - 2 - 0x102", "        buffer = START - 2 - 0x102"),
    ("            call('041B', 0xE, 0xAB9, 0x78AC, 0x19, 0x17, DS_SEG, 0xDD58)", "            call('041B', 0xE, 0xAB9, 0x78AA, 0x19, 0x17, DS_SEG, 0xDD58)"),
    ("            call('041B', 0xE, 0xAB9, 0x78AC, 0x19, 0x17, DS_SEG, 0xDD58)", "            call('041B', 0xE, 0xAB9, 0x78AC, 0x17, 0x19, DS_SEG, 0xDD58)"),
    ("            call('041B', 0xE, 0xAB9, 0x78AC, 0x19, 0x17, DS_SEG, 0xDD58)", "            call('041B', 0xE, 0xAB9, 0x78AC, 0x19, 0x17, DS_SEG, 0xDD5C)"),
    ("            call('041B', 0xE, 0xAB9, 0x78AC, 0x19, 0x17, DS_SEG, 0xDD58)", "            call('041B', 0xE, 0xAB8, 0x78AC, 0x19, 0x17, DS_SEG, 0xDD58)"),
    ("        if number == 0:\n", "        if number == 1:\n"),
    ("        if number == 0:\n", "        if number & 0xF == 0:\n"),
    ("            difference = (0x1E - number) & 0xFFFF", "            difference = (0x1F - number) & 0xFFFF"),
    ("            difference = (0x1E - number) & 0xFFFF", "            difference = (0x1E - number) & 0xFF"),
    ("            difference = (0x1E - number) & 0xFFFF", "            difference = (number - 0x1E) & 0xFFFF"),
    ("            call('07C9', 0xE, SS_SEG, buffer, 0xFFFF * (number > 0x1E), difference)", "            call('07C9', 0xE, SS_SEG, buffer, 0xFFFF * (number >= 0x1E), difference)"),
    ("            call('07C9', 0xE, SS_SEG, buffer, 0xFFFF * (number > 0x1E), difference)", "            call('07C9', 0xE, SS_SEG, buffer, 0xFFFF * (number > 0x1F), difference)"),
    ("            call('07C9', 0xE, SS_SEG, buffer, 0xFFFF * (number > 0x1E), difference)", "            call('07C9', 0xE, SS_SEG, buffer, 0, difference)"),
    ("            call('07C9', 0xE, SS_SEG, buffer, 0xFFFF * (number > 0x1E), difference)", "            call('07C9', 0xE, SS_SEG, buffer, difference, 0xFFFF * (number > 0x1E))"),
    ("            call('07C9', 0xE, SS_SEG, buffer, 0xFFFF * (number > 0x1E), difference)", "            call('07C9', 0xE, SS_SEG, buffer + 2, 0xFFFF * (number > 0x1E), difference)"),
    ("            call('0BD2', 0xE, SS_SEG, buffer, 0xAB9, 0x78B2)", "            call('0BD2', 0xE, SS_SEG, buffer, 0xAB9, 0x78AC)"),
    ("            call('0BD2', 0xE, SS_SEG, buffer, 0xAB9, 0x78B2)", "            call('0BD2', 0xE, SS_SEG, buffer, 0x78B2, 0xAB9)"),
    ("            call('041B', 0xE, SS_SEG, buffer, 0x19, 0x17, DS_SEG, 0xDD58)", "            call('041B', 0xE, SS_SEG, buffer, 0x19, 0x17, DS_SEG, 0xDD5A)"),
    ("            call('041B', 0xE, SS_SEG, buffer, 0x19, 0x17, DS_SEG, 0xDD58)", "            call('041B', 0xE, SS_SEG, buffer, 0x18, 0x17, DS_SEG, 0xDD58)"),
    ("        if ask('0C58') & 0xFF:\n", "        if ask('0C58'):\n"),
    ("        if ask('0C58') & 0xFF:\n", "        if not ask('0C58') & 0xFF:\n"),
    ("            stale = ask('099B') & 0xFF00\n", "            stale = ask('099B') & 0xFF\n"),
    ("            stale = ask('099B') & 0xFF00\n", "            stale = ask('099B') & 0x7F00\n"),
    ("            stale = ask('099B') & 0xFF00\n            key = ask('1986', stale | ds[KEY]) & 0xFF", "            ask('099B')\n            key = ask('1986', ds[KEY]) & 0xFF"),
    ("            call('022E')\n            stale", "            stale"),
    ("            key = ask('1986', stale | ds[KEY]) & 0xFF", "            key = ask('1986', stale | ds[KEY]) & 0xFE"),
    ("            key = ask('1986', stale | ds[KEY]) & 0xFF", "            key = ask('1986', stale | ds[KEY])"),
    ("            if key == 0x20:\n", "            if key == 0x21:\n"),
    ("                call('0B53')", "                call('03BB')"),
    ("            elif key == 7:\n                if number < 0x1E:", "            elif key == 7:\n                if number <= 0x1E:"),
    ("            elif key == 7:\n                if number < 0x1E:", "            elif key == 7:\n                if number < 0x1D:"),
    ("            elif key == 7:\n                if number < 0x1E:", "            elif key == 8:\n                if number < 0x1E:"),
    ("                    table[(offset + 2) & 0xFFFF] = number + 1", "                    table[(offset + 2) & 0xFFFF] = number + 2"),
    ("                    table[(offset + 2) & 0xFFFF] = number + 1", "                    table[(offset + 1) & 0xFFFF] = number + 1"),
    ("            elif key == 8:\n                if number > 0:", "            elif key == 8:\n                if number >= 0:"),
    ("            elif key == 8:\n                if number > 0:", "            elif key == 8:\n                if number > 1:"),
    ("                    table[(offset + 2) & 0xFFFF] = number - 1", "                    table[(offset + 2) & 0xFFFF] = number - 2"),
    ("                    table[(offset + 2) & 0xFFFF] = number - 1", "                    table[(offset + 2) & 0xFFFF] = (number - 1) & 0x7F"),
    ("            elif key == 5 or key == 6:\n                sign", "            elif key == 5:\n                sign"),
    ("            elif key == 5 or key == 6:\n                sign", "            elif key == 6:\n                sign"),
    ("            elif key == 5 or key == 6:\n                sign", "            elif key == 5 or key == 7:\n                sign"),
    ("                sign = ds[SIGNS + (ds[KEY] == 6)]", "                sign = ds[SIGNS + (key == 6)]"),
    ("                sign = ds[SIGNS + (ds[KEY] == 6)]", "                sign = ds[SIGNS + (ds[KEY] == 5)]"),
    ("                sign = ds[SIGNS + (ds[KEY] == 6)]", "                sign = ds[SIGNS + (ds[KEY] >= 6)]"),
    ("                sign = ds[SIGNS + (ds[KEY] == 6)]", "                sign = ds[SIGNS]"),
    ("                call('048C', word(SEED_AT + 2), word(SEED_AT), 0, 4, sign | 0xFF00 * (sign > 0x7F))", "                call('048C', word(SEED_AT), word(SEED_AT + 2), 0, 4, sign | 0xFF00 * (sign > 0x7F))"),
    ("                call('048C', word(SEED_AT + 2), word(SEED_AT), 0, 4, sign | 0xFF00 * (sign > 0x7F))", "                call('048C', word(SEED_AT + 2), word(SEED_AT), 4, 0, sign | 0xFF00 * (sign > 0x7F))"),
    ("                call('048C', word(SEED_AT + 2), word(SEED_AT), 0, 4, sign | 0xFF00 * (sign > 0x7F))", "                call('048C', word(SEED_AT + 2), word(SEED_AT), 0, 4, sign)"),
    ("                call('048C', word(SEED_AT + 2), word(SEED_AT), 0, 4, sign | 0xFF00 * (sign > 0x7F))", "                call('048C', word(SEED_AT + 2), word(SEED_AT), 0, 4, sign | 0xFF00 * (sign > 0x80))"),
    ("                call('048C', word(SEED_AT + 2), word(SEED_AT), 0, 4, sign | 0xFF00 * (sign > 0x7F))", "                call('048C', word(SEED_AT + 2), word(SEED_AT), 0, 4, sign | 0xFF00 * (sign > 0x7E))"),
    ("                call('048C', word(SEED_AT + 2), word(SEED_AT), 0, 4, sign | 0xFF00 * (sign > 0x7F))", "                call('048C', word(SEED_AT + 2), word(SEED_AT), 0, 4, sign | 0xFF * (sign > 0x7F))"),
    ("                call('03BB')", "                call('0B53')"),
    ("            elif key == 2 or key == 1:\n                call('D5D6', 1)", "            elif key == 2:\n                call('D5D6', 1)"),
    ("            elif key == 2 or key == 1:\n                call('D5D6', 1)", "            elif key == 1:\n                call('D5D6', 1)"),
    ("            elif key == 2 or key == 1:\n                call('D5D6', 1)", "            elif key == 2 or key == 1:\n                call('D5D6', 2)"),
    ("            elif key == 0xD1:\n", "            elif key == 0xD0:\n"),
    ("                call('0256')", "                call('022E')"),
    ("            elif key == 0x52:\n", "            elif key == 0x51:\n"),
    ("            elif key == 0xD2:\n", "            elif key == 0xD3:\n"),
    ("                call('00AB')\n                call('0116', 0)", "                call('0116', 0)\n                call('00AB')"),
    ("                call('00AB')\n                call('0116', 0)", "                call('00AB')\n                call('0116', 1)"),
    ("                call('00AB')\n                call('0116', 0)", "                call('00AB')"),
    ("        elif ds[TAIL]:\n            call('DB68')", "        elif ds[HALT]:\n            call('DB68')"),
    ("        elif ds[TAIL]:\n            call('DB68')", "        elif not ds[TAIL]:\n            call('DB68')"),
    ("        elif ds[TAIL]:\n            call('DB68')", "        elif ds[TAIL] & 0x7F:\n            call('DB68')"),
    ("        if ds[HALT]:\n            call('022E')", "        if ds[TAIL]:\n            call('022E')"),
    ("        if ds[HALT]:\n            call('022E')", "        if ds[HALT] & 0x7F:\n            call('022E')"),
    ("        if ds[HALT]:\n            call('022E')", "        if ds[HALT]:\n            call('0256')"),
    ("        first, second, week, kind, flag = [a & 0xFF for a in args]", "        first, second, week, kind, flag = [a & 0xFFF for a in args]"),
    ("        first, second, week, kind, flag = [a & 0xFF for a in args]", "        first, second, week, kind, flag = [a & 0x7F for a in args]"),
    ("        first, second, week, kind, flag = [a & 0xFF for a in args]", "        second, first, week, kind, flag = [a & 0xFF for a in args]"),
    ("        first, second, week, kind, flag = [a & 0xFF for a in args]", "        first, second, kind, week, flag = [a & 0xFF for a in args]"),
    ("        first, second, week, kind, flag = [a & 0xFF for a in args]", "        first, second, week, flag, kind = [a & 0xFF for a in args]"),
    ("kind == 3 and week > 0x19 or", "kind == 3 and week >= 0x19 or"),
    ("kind == 3 and week > 0x19 or", "kind == 3 and week > 0x1A or"),
    ("kind == 3 and week > 0x19 or", "kind == 3 and week < 0x19 or"),
    ("or kind == 4 and week > 0x29 or", "or kind == 4 and week >= 0x29 or"),
    ("or kind == 4 and week > 0x29 or", "or kind == 4 and week > 0x2A or"),
    ("or kind == 4 and week > 0x29 or", "or kind == 3 and week > 0x29 or"),
    ("or kind == 6 and week == 0x39 or", "or kind == 6 and week >= 0x39 or"),
    ("or kind == 6 and week == 0x39 or", "or kind == 6 and week == 0x38 or"),
    ("or kind == 6 and week == 0x39 or", "or kind == 5 and week == 0x39 or"),
    ("or kind == 7 and week == 0x30)", "or kind == 7 and week >= 0x30)"),
    ("or kind == 7 and week == 0x30)", "or kind == 7 and week == 0x31)"),
    ("or kind == 7 and week == 0x30)", "or kind == 6 and week == 0x30)"),
    ("or kind == 7 and week == 0x30)", "or kind == 7 or week == 0x30)"),
    ("        single = int(kind == 3 and week > 0x19", "        single = int(kind == 3 or week > 0x19"),
    ("            at = (offset + 0xAE * club + 3 * week + 0xFF4F) & 0xFFFF", "            at = (offset + 0xAF * club + 3 * week + 0xFF4F) & 0xFFFF"),
    ("            at = (offset + 0xAE * club + 3 * week + 0xFF4F) & 0xFFFF", "            at = (offset + 0xAE * club + 3 * week + 0xFF4E) & 0xFFFF"),
    ("            at = (offset + 0xAE * club + 3 * week + 0xFF4F) & 0xFFFF", "            at = (offset + 0xAE * club + 2 * week + 0xFF4F) & 0xFFFF"),
    ("            at = (offset + 0xAE * club + 3 * week + 0xFF4F) & 0xFFFF", "            at = (offset + 0xAE * club + 3 * week + 0xFF4F) & 0xFFFE"),
    ("            at = (offset + 0xAE * club + 3 * week + 0xFF4F) & 0xFFFF", "            at = (offset + 0xAE * club + 3 * week + 0xFF4F) & 0x7FFFF"),
    ("            at = (offset + 0xAE * club + 3 * week + 0xFF4F) & 0xFFFF", "            at = (offset + 0xAE * club + 3 * week - 0xB1)"),
    ("            table[(at + 1) & 0xFFFF] = other", "            table[(at + 1) & 0xFFFF] = club"),
    ("            table[(at + 1) & 0xFFFF] = other", "            table[(at + 2) & 0xFFFF] = other"),
    ("            table[at] = kind", "            table[at] = kind & 0x7F"),
    ("            table[at] = kind", "            table[at] = flag"),
    ("            table[(at + 2) & 0xFFFF] = (16 * flag + ds[VENUES + single + venue]) & 0xFF", "            table[(at + 2) & 0xFFFF] = (16 * flag + ds[VENUES + single + venue])"),
    ("            table[(at + 2) & 0xFFFF] = (16 * flag + ds[VENUES + single + venue]) & 0xFF", "            table[(at + 2) & 0xFFFF] = (8 * flag + ds[VENUES + single + venue]) & 0xFF"),
    ("            table[(at + 2) & 0xFFFF] = (16 * flag + ds[VENUES + single + venue]) & 0xFF", "            table[(at + 2) & 0xFFFF] = (16 * flag | ds[VENUES + single + venue]) & 0xFF"),
    ("            table[(at + 2) & 0xFFFF] = (16 * flag + ds[VENUES + single + venue]) & 0xFF", "            table[(at + 2) & 0xFFFF] = (16 * flag + ds[VENUES + single + venue]) & 0x7F"),
    ("            table[(at + 2) & 0xFFFF] = (16 * flag + ds[VENUES + single + venue]) & 0xFF", "            table[(at + 2) & 0xFFFF] = (16 * kind + ds[VENUES + single + venue]) & 0xFF"),
    ("            table[(at + 2) & 0xFFFF] = (16 * flag + ds[VENUES + single + venue]) & 0xFF", "            table[(at + 2) & 0xFFFF] = (16 * flag + ds[VENUES + venue]) & 0xFF"),
    ("            table[(at + 2) & 0xFFFF] = (16 * flag + ds[VENUES + single + venue]) & 0xFF", "            table[(at + 2) & 0xFFFF] = (16 * flag + ds[VENUES + 2 * single + venue]) & 0xFF"),
    ("        entry(first, second, 0)\n        entry(second, first, 2)", "        entry(second, first, 2)\n        entry(first, second, 0)"),
    ("        entry(first, second, 0)\n        entry(second, first, 2)", "        entry(first, second, 0)\n        entry(second, first, 0)"),
    ("        entry(first, second, 0)\n        entry(second, first, 2)", "        entry(first, second, 2)\n        entry(second, first, 2)"),
    ("        entry(first, second, 0)\n        entry(second, first, 2)", "        entry(first, second, 1)\n        entry(second, first, 2)"),
    ("        entry(first, second, 0)\n        entry(second, first, 2)", "        entry(first, second, 0)\n        entry(second, first, 1)"),
    ("        entry(first, second, 0)\n        entry(second, first, 2)", "        entry(first, second, 0)"),
    ("    return None, calls, {'ds': ds, 'regions'", "    return 0, calls, {'ds': ds, 'regions'"),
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
