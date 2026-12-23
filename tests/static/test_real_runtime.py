"""T482 (F477): the Pascal Real routines of segment 26C9 (`0FB1` ... `1330`): the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t482_check", ROOT / "runs/T482/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return check.random_cases(rng, 60) + [named[1:] for named in check.NAMED] + check.boundary_cases()


SMALL = small_cases()
_machine = check.machine
_cache = {}


def cached_machine(*case):
    """The machine code's answer, kept (it does not depend on the model): each mutant is compared with the same runs."""
    key = repr(case)
    if key not in _cache:
        _cache[key] = _machine(*case)
    return _cache[key]


check.machine = cached_machine


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing and the table

def test_the_listing_holds_every_pinned_routine_and_cited_line():
    assert check.listing_problems() == []


def test_pins_are_the_generated_ones():
    assert subprocess.run([sys.executable, '-B', str(check.HERE / 'gen_pins.py'), '--check']).returncode == 0


def test_the_routines_of_the_harness_are_the_fifteen():
    assert sorted(check.ORACLE.ENTRIES) == sorted(['0FB1', '0FB5', '117B', '11F2', '1209', '121C', '1258', '12C6', '12D8', '12DE', '12EC', '12F8', '1312', '131C', '1330'])
    assert check.MODEL.KEPT.keys() == check.ORACLE.ENTRIES.keys()


@pytest.mark.parametrize('key', sorted(check.PINS))
def test_a_changed_routine_is_found(key):
    name = check.PINS[key][0]
    lines = check.read_listing(name).splitlines()
    head = next(i for i, l in enumerate(lines) if l.startswith(f'; ---- routine {key[0]}:{key[1]}'))
    body = next(i for i in range(head + 1, len(lines)) if lines[i][:4].isalnum() and lines[i][4:6] == '  ')
    lines[body] = lines[body][:6] + ('00' if lines[body][6:8] != '00' else '01') + lines[body][8:]
    problems = check.listing_problems(read=lambda n: '\n'.join(lines) if n == name else check.read_listing(n))
    assert problems == [f'{key[0]}:{key[1]} in {name} changed']


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_17.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_17.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}:{s[2][:12]}')
def test_a_changed_line_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_registers_kept_are_the_machine_codes():
    assert check.kept_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('(dx & 0x7FFF) << 24', '(dx & 0x7FFF) << 23'),
    ('    if d >= 0x29:', '    if d > 0x29:'),
    ('near, far = (m1 << 8) >> d, m2 << 8', 'near, far = (m1 << 7) >> d, m2 << 8'),
    ('    if s1 == s2:\n        total', '    if s1 != s2:\n        total'),
    ('        total += 0x80', '        total += 0x7F'),
    ('return None if e > 0xFF else (e, s2, total >> 8)', 'return None if e >= 0xFF else (e, s2, total >> 8)'),
    ('    while not diff >> 47:', '    while not diff >> 46:'),
    ('    diff += 0x80', '    diff += 0x7F'),
    ('    return e, sign, diff >> 8', '    return e, sign ^ 1, diff >> 8'),
    ('product, e = m1 * m2, e1 + e2 - 0x81', 'product, e = m1 * m2, e1 + e2 - 0x80'),
    ('shift = 40 if product >> 79 else 39', 'shift = 40 if product >> 78 else 39'),
    ('mant = (product + (1 << shift - 1)) >> shift', 'mant = (product + (1 << shift)) >> shift'),
    ('    if 0 in (e1, e2):', '    if 0 in (e1,):'),
    ('return None if e > 0xFF else (max(e, 0), s1 ^ s2, mant)', 'return None if e > 0xFF else (max(e, 1), s1 ^ s2, mant)'),
    ('e = e1 - e2 + 0x81', 'e = e1 - e2 + 0x82'),
    ('quotient = (m1 << 48) // m2', 'quotient = (m1 << 47) // m2'),
    ('    else:\n        e -= 1', '    else:\n        e -= 2'),
    ('(quotient + 0x80) >> 8', '(quotient + 0x7F) >> 8'),
    ('return 0x81 + p, sign, magnitude << 39 - p', 'return 0x80 + p, sign, magnitude << 39 - p'),
    ('magnitude = (1 << 32) - value if sign else value', 'magnitude = (1 << 31) - value if sign else value'),
    ('magnitude << 39 - p', 'magnitude << 38 - p'),
    ('magnitude = ((m << e) + (rounded << 0xA7)) >> 0xA8', 'magnitude = ((m << e) + (rounded << 0xA6)) >> 0xA8'),
    ('return -magnitude if magnitude <= 1 << 31 else None', 'return -magnitude if magnitude < 1 << 31 else None'),
    ('return magnitude if magnitude < 1 << 31 else None', 'return magnitude if magnitude <= 1 << 31 else None'),
    ('return int(x < y), int(x == y)', 'return int(x <= y), int(x == y)'),
    ('        return 0, 1\n    return int', '        return 1, 1\n    return int'),
    ("return {'cf': r['dx'] >> 15, 'zf': 0}", "return {'cf': r['di'] >> 15, 'zf': 0}"),
    ("return {'cf': 0, 'zf': 1} if out['zf'] else {'cf': 1 - out['cf'], 'zf': 0}", "return {'cf': 0, 'zf': 1} if out['zf'] else {'cf': out['cf'], 'zf': 0}"),
    ("r['cx'] & 0xFF | r['dx'] >> 8 << 8", "r['cx'] & 0xFF | r['dx'] >> 9 << 8"),
    ("{'halt': 0xC8} if r['cx'] & 0xFF == 0", "{'halt': 0xC9} if r['cx'] & 0xFF == 0"),
    ("halt_on_carry(add_rule(r, False), 0xCD)", "halt_on_carry(add_rule(r, False), 0xCE)"),
    ("halt_on_carry(int_rule(r, True), 0xCF)", "halt_on_carry(int_rule(r, True), 0xCE)"),
    ("b = dict(r, di=r['di'] ^ 0x8000) if negate else r", "b = dict(r, di=r['di'] ^ 0x4000) if negate else r"),
    ("    if b['cx'] & 0xFF == 0:", "    if r['ax'] & 0xFF == 0:"),
    ("'117B': ('si',), '12DE': ('si',)", "'117B': (), '12DE': ('si',)"),
    ("'12F8': ('si', 'di')", "'12F8': ('si',)"),
    ("int_rule(r, r['cx'] >> 8 != 0)", "int_rule(r, True)"),
    ("'dx': value >> 16 & 0xFFFF", "'dx': value >> 15 & 0xFFFF"),
]


def _mutant_cap(old_limit):
    """The address-space cap for one mutant: 6 GiB above what the process already maps (the tests before it in a CI chunk
    can leave it large), never above the limits already set."""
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


class MutantTimeout(BaseException):
    pass


def _timeout(signum, frame):
    raise MutantTimeout('mutant timed out')


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    signal.signal(signal.SIGALRM, _timeout)
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (_mutant_cap(old_limit), old_limit[1]))      # a looping mutant fails with MemoryError, not an OOM kill
    signal.alarm(120)
    try:
        found = (check.comparison_problems(model=(mutant := mutated_model(old, new)), cases=SMALL) + check.kept_problems(model=mutant, cases=SMALL)) != []
    except (MutantTimeout, MemoryError):    # a runaway mutant: the rule is found wrong (the real rule stays far below the cap)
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
    record['cases'][0]['out']['ax'] += 1
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
