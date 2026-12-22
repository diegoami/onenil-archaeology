"""T376 (F371): the exit routine `26C9:0116` with its entry `011A`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t376_check", ROOT / "runs/T376/check.py")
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
    assert check.build_state(check.call('HALT', (), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('EXIT_CODE = 0xA510', 'EXIT_CODE = 0xA511'),
    ('ERROR_OFF = 0xA512', 'ERROR_OFF = 0xA513'),
    ('ERROR_SEG = 0xA514', 'ERROR_SEG = 0xA515'),
    ('EXIT_PROC = 0xA50C', 'EXIT_PROC = 0xA50D'),
    ('IO_RESULT = 0xA51A', 'IO_RESULT = 0xA51B'),
    ('OVERLAYS = 0xA4EE', 'OVERLAYS = 0xA4EF'),
    ('PREFIX = 0xA516', 'PREFIX = 0xA517'),
    ('INPUT_FILE, OUTPUT_FILE = 0xF926, 0xFA26', 'INPUT_FILE, OUTPUT_FILE = 0xFA26, 0xF926'),
    ('VECTORS = 0xFB26', 'VECTORS = 0xFB27'),
    ('TABLE = 0x239', 'TABLE = 0x23A'),
    ('COUNT = 19', 'COUNT = 18'),
    ('MESSAGE, AT, STOP = 0x24C, 0x25B, 0x260', 'MESSAGE, AT, STOP = 0x25B, 0x24C, 0x260'),
    ('OPEN_IN, OPEN_OUT, CLOSED = 0xD7B1, 0xD7B2, 0xD7B0', 'OPEN_IN, OPEN_OUT, CLOSED = 0xD7B2, 0xD7B1, 0xD7B0'),
    ('OPEN_IN, OPEN_OUT, CLOSED = 0xD7B1, 0xD7B2, 0xD7B0', 'OPEN_IN, OPEN_OUT, CLOSED = 0xD7B1, 0xD7B2, 0xD7B1'),
    ('FLUSH, CLOSE = 0x14, 0x1C', 'FLUSH, CLOSE = 0x1C, 0x14'),
    ('NOT_OPEN = 0x67', 'NOT_OPEN = 0x66'),
    ("(0x4D01, 0x0000): 'FNA', (0x4E02, 0x0100): 'FNB'", "(0x4D01, 0x0000): 'FNB', (0x4E02, 0x0100): 'FNA'"),
    ('DATA_SEG = 0x2864', 'DATA_SEG = 0x2865'),
    ('    c = n + 0x30\n', '    c = n + 0x31\n'),
    ('c + 7 if c >= 0x3A else c', 'c + 6 if c >= 0x3A else c'),
    ('c + 7 if c >= 0x3A else c', 'c + 7 if c > 0x3A else c'),
    ("        r['dx'] = (r['dx'] & 0xFF00) | c\n", "        r['dx'] = c\n"),
    ("        r['ax'] = 0x0600 | c\n", "        r['ax'] = 0x0700 | c\n"),
    ("        r['cx'] = 4\n", "        r['cx'] = 3\n"),
    ('        putc(digit(byte >> 4))\n        putc(digit(byte & 0xF))', '        putc(digit(byte & 0xF))\n        putc(digit(byte >> 4))'),
    ('        stub = STUBS[(word(at + 2), word(at))]', '        stub = STUBS[(word(at), word(at + 2))]'),
    ("        calls.append((stub, r['es'], r['di']))", "        calls.append((stub, r['di'], r['es']))"),
    ('        if answered:\n            store(IO_RESULT, answered)', '        if not answered:\n            store(IO_RESULT, answered)'),
    ("        r['es'], r['di'] = DATA_SEG, record\n", "        r['es'], r['di'] = DATA_SEG, record + 2\n"),
    ('            call_pointer(record + FLUSH)', '            call_pointer(record + CLOSE)'),
    ("            r['bx'] = CLOSE\n            call_pointer(record + CLOSE)\n            store(record + 2, CLOSED)", "            r['bx'] = CLOSE\n            call_pointer(record + CLOSE)\n            store(record + 2, OPEN_IN)"),
    ('        if mode == OPEN_IN or mode == OPEN_OUT:', '        if mode == OPEN_IN:'),
    ('        if mode == OPEN_IN or mode == OPEN_OUT:', '        if mode == OPEN_OUT:'),
    ('            store(IO_RESULT, NOT_OPEN)', '            store(IO_RESULT, 0)'),
    ("    if name == 'HALT':\n        r['cx'], r['bx'] = 0, 0", "    if name == 'HALT':\n        r['cx'], r['bx'] = 0, 1"),
    ("    r['dx'], r['ds'] = DATA_SEG, DATA_SEG\n", "    r['dx'], r['ds'] = DATA_SEG, DATA_SEG + 1\n"),
    ("    store(EXIT_CODE, r['ax'])", "    store(EXIT_CODE, r['ax'] & 0xFF)"),
    ("    if r['cx'] | r['bx']:", "    if r['cx'] and r['bx']:"),
    ("    if r['cx'] | r['bx']:", "    if r['cx']:"),
    ("(r['bx'] - base) * 16 + r['cx'] < size", "(r['bx'] - base) * 16 < size"),
    ("(r['bx'] - base) * 16 + r['cx'] < size", "(r['bx'] - base) * 16 < size"),
    ("r['cx'], r['bx'] = (r['bx'] - base) * 16 + r['cx'], node", "r['cx'], r['bx'] = (r['bx'] - base) * 16 + r['cx'], r['bx']"),
    ('                node = data[0x14] | data[0x15] << 8', '                node = data[0x14]'),
    ("        r['bx'] = r['bx'] - word(PREFIX) - 0x10", "        r['bx'] = r['bx'] - word(PREFIX)"),
    ("        r['bx'] = r['bx'] - word(PREFIX) - 0x10", "        r['bx'] = r['bx'] - word(PREFIX) - 0x11"),
    ("    store(ERROR_OFF, r['cx'])\n    store(ERROR_SEG, r['bx'])", "    store(ERROR_OFF, r['bx'])\n    store(ERROR_SEG, r['cx'])"),
    ('        store(EXIT_PROC, 0)\n        store(EXIT_PROC + 2, 0)\n        store(IO_RESULT, 0)', '        store(EXIT_PROC, 0)\n        store(EXIT_PROC + 2, 0)'),
    ('        store(EXIT_PROC, 0)\n        store(EXIT_PROC + 2, 0)\n        store(IO_RESULT, 0)', '        store(EXIT_PROC + 2, 0)\n        store(IO_RESULT, 0)'),
    ('    while word(EXIT_PROC) | word(EXIT_PROC + 2):', '    if word(EXIT_PROC) | word(EXIT_PROC + 2):'),
    ('            store(EXIT_PROC, pointer[0])\n            store(EXIT_PROC + 2, pointer[1])', '            store(EXIT_PROC, pointer[1])\n            store(EXIT_PROC + 2, pointer[0])'),
    ("    r['bx'] = 0\n    close(INPUT_FILE)", "    r['bx'] = 1\n    close(INPUT_FILE)"),
    ("    r['bx'] = 0\n    close(INPUT_FILE)", "    r['bx'] = 1\n    close(INPUT_FILE)"),
    ('    close(INPUT_FILE)\n    close(OUTPUT_FILE)', '    close(OUTPUT_FILE)\n    close(INPUT_FILE)'),
    ("        r['ax'] = 0x2500 | cs[r['si']]", "        r['ax'] = 0x2400 | cs[r['si']]"),
    ("        r['si'] += 1\n", "        r['si'] += 2\n"),
    ("        r['dx'], keep = word(r['di']), r['ds']\n        r['ds'] = word(r['di'] + 2)", "        r['dx'], keep = word(r['di'] + 2), r['ds']\n        r['ds'] = word(r['di'])"),
    ("        r['ds'] = keep\n        r['di'] += 4", "        r['di'] += 4"),
    ("        r['di'] += 4\n", "        r['di'] += 2\n"),
    ('    if word(ERROR_OFF) | word(ERROR_SEG):', '    if word(ERROR_OFF) and word(ERROR_SEG):'),
    ('    if word(ERROR_OFF) | word(ERROR_SEG):', '    if word(ERROR_OFF):'),
    ("            while cs[r['bx']]:", "            while cs[r['bx']] != 0x20:"),
    ("                r['bx'] += 1\n", "                r['bx'] += 2\n"),
    ('for divisor, shown, low in ((100, code, 100), (10, code % 100, 10), (1, code % 10, 10)):', 'for divisor, shown, low in ((100, code, 100), (10, code % 100, 10), (1, code % 10, 1)):'),
    ('for divisor, shown, low in ((100, code, 100), (10, code % 100, 10), (1, code % 10, 10)):', 'for divisor, shown, low in ((100, code, 100), (10, code % 100, 100), (1, code % 10, 10)):'),
    ('        code = word(EXIT_CODE) & 0xFF\n', '        code = word(EXIT_CODE) & 0x7F\n'),
    ('        put_byte(word(ERROR_SEG) >> 8)\n        put_byte(word(ERROR_SEG) & 0xFF)\n        putc(0x3A)\n        put_byte(word(ERROR_OFF) >> 8)\n        put_byte(word(ERROR_OFF) & 0xFF)', '        put_byte(word(ERROR_OFF) >> 8)\n        put_byte(word(ERROR_OFF) & 0xFF)\n        putc(0x3A)\n        put_byte(word(ERROR_SEG) >> 8)\n        put_byte(word(ERROR_SEG) & 0xFF)'),
    ('        putc(0x3A)\n', '        putc(0x3B)\n'),
    ("    r['ax'] = 0x4C00 | (word(EXIT_CODE) & 0xFF)", "    r['ax'] = 0x4C00 | (word(EXIT_CODE) >> 8)"),
    ('        if pointer is not None:', '        if pointer is None:'),
    ("(r['bx'] - base) * 16 + r['cx'] < size", "(r['bx'] - base) * 16 + r['cx'] <= size"),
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
