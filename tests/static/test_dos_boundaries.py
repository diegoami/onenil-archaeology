"""T372 (F367): the DOS boundaries `26C9:0232`, `021F`, `0218`, `0602` and `26B8:00A7`, `00B2`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t372_check", ROOT / "runs/T372/check.py")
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
    assert check.build_state(check.call('PUTC', (), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('DOS = 0x21', 'DOS = 0x20'),
    ('CONSOLE = 0x06', 'CONSOLE = 0x07'),
    ('IO_RESULT = 0xA51A', 'IO_RESULT = 0xA51B'),
    ("(0x4D01, 0x0000): 'FNA', (0x4E02, 0x0100): 'FNB'", "(0x4D01, 0x0000): 'FNB', (0x4E02, 0x0100): 'FNA'"),
    ('DATA_SEG = 0x2864', 'DATA_SEG = 0x2865'),
    ('FLAGS = 0x0ED5', 'FLAGS = 0x0ED4'),
    ('FLAGS = 0x0ED5', 'FLAGS = 0x0FD5'),
    ('FLAGS = 0x0ED5', 'FLAGS = 0x08D5'),
    ("INIT = {'bx': 0xB0B0,", "INIT = {'bx': 0xB0B1,"),
    ("'cx': 0xC0C0,", "'cx': 0xC0C1,"),
    ("'dx': 0xDE << 8,", "'dx': 0xDF << 8,"),
    ("'si': 0x5151", "'si': 0x5150"),
    ("'di': 0xD1D1", "'di': 0xD1D0"),
    ('    c = n + 0x30\n', '    c = n + 0x31\n'),
    ('c + 7 if c >= 0x3A else c', 'c + 6 if c >= 0x3A else c'),
    ('c + 7 if c >= 0x3A else c', 'c + 7 if c > 0x3A else c'),
    ('c + 7 if c >= 0x3A else c', 'c + 7 if c >= 0x39 else c'),
    ("'HEX4': [[ax >> 8], [ax & 0xFF]]", "'HEX4': [[ax & 0xFF], [ax >> 8]]"),
    ("'HEX4': [[ax >> 8], [ax & 0xFF]]", "'HEX4': [[ax >> 9], [ax & 0xFF]]"),
    ('[digit(byte >> 4), digit(byte & 0xF)]', '[digit(byte & 0xF), digit(byte >> 4)]'),
    ('[digit(byte >> 4), digit(byte & 0xF)]', '[digit(byte >> 3), digit(byte & 0xF)]'),
    ('[digit(byte >> 4), digit(byte & 0xF)]', '[digit(byte >> 4), digit(byte & 0x7)]'),
    ("r['cx'] = (r['cx'] & 0xFF00) | 4 ", "r['cx'] = (r['cx'] & 0xFF00) | 3 "),
    ("r['cx'] = (r['cx'] & 0xFF00) | 4 ", "r['cx'] = 4 "),
    ("r['cx'] = (r['cx'] & 0xFF00) | 4 ", "r['cx'] = (r['cx'] & 0xFE00) | 4 "),
    ("r['dx'] = (r['dx'] & 0xFF00) | c", "r['dx'] = c"),
    ("r['dx'] = (r['dx'] & 0xFF00) | c", "r['dx'] = (r['dx'] & 0xFF) | c"),
    ("r['ax'] = CONSOLE << 8 | c", "r['ax'] = CONSOLE << 8 | c | (r['ax'] & 0xF0)"),
    ('                    r.update(out)\n', "                    r.update({k: v for k, v in out.items() if k != 'bx'})\n"),
    ("'PUTC': [[ax & 0xFF]]", "'PUTC': [[ax >> 8]]"),
    ("'HEX2': [[ax & 0xFF]]", "'HEX2': [[ax >> 8]]"),
    ("at = (r['bx'] + r['di']) & 0xFFFF", "at = (r['bx'] - r['di']) & 0xFFFF"),
    ("at = (r['bx'] + r['di']) & 0xFFFF", "at = r['bx'] & 0xFFFF"),
    ("at = (r['bx'] + r['di']) & 0xFFFF", "at = r['di'] & 0xFFFF"),
    ("at = (r['bx'] + r['di']) & 0xFFFF", "at = (r['bx'] + r['di'])"),
    ("target = (int.from_bytes(rec[at + 2:at + 4], 'little'), int.from_bytes(rec[at:at + 2], 'little'))", "target = (int.from_bytes(rec[at:at + 2], 'little'), int.from_bytes(rec[at + 2:at + 4], 'little'))"),
    ("calls.append((stub, r['es'], r['di']))", "calls.append((stub, r['di'], r['es']))"),
    ("calls.append((stub, r['es'], r['di']))", "calls.append((stub, r['es'], r['bx']))"),
    ('value = (queue.get(stub) or [0])[0]', 'value = (queue.get(stub) or [0])[0] & 0xFF'),
    ('        if value:\n', '        if not value:\n'),
    ("ds[IO_RESULT:IO_RESULT + 2] = value.to_bytes(2, 'little')", 'ds[IO_RESULT] = value & 0xFF'),
    ("number, (seg, off) = (args[0], args[1]) if name == 'INTR' else (DOS, args[0])", "number, (seg, off) = (args[0], args[1]) if name == 'INTR' else (0x20, args[0])"),
    ('for i in range(len(ORDER))]', 'for i in range(8)]'),
    ('calls, number & 0xFF, dict', 'calls, number & 0x7F, dict'),
    ('calls, number & 0xFF, dict', 'calls, number, dict'),
    ('new = [out[k] for k in ORDER] + [flags]', 'new = [out[k] for k in ORDER] + [flags | 0x200]'),
    ('        value = flags\n', '        value = new[0]\n'),
    ("ORDER = ('ax', 'bx', 'cx', 'dx', 'bp', 'si', 'di', 'ds', 'es')", "ORDER = ('ax', 'bx', 'cx', 'dx', 'si', 'bp', 'di', 'ds', 'es')"),
    ("ORDER = ('ax', 'bx', 'cx', 'dx', 'bp', 'si', 'di', 'ds', 'es')", "ORDER = ('ax', 'cx', 'bx', 'dx', 'bp', 'si', 'di', 'ds', 'es')"),
    ('(out[9] & FLAGS) | 2', '(out[9] & FLAGS)'),
    ('(out[9] & FLAGS) | 2', 'out[9] | 2'),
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
