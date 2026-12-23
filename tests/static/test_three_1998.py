"""T466 (F461): `1998:00D6`, `015A` and `01E0`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t466_check", ROOT / "runs/T466/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng) for _ in range(120)] + [named[1:] for named in check.NAMED] + check.boundary_cases()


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


def test_the_frames_of_the_model_and_the_harness_agree():
    assert check.MODEL.FRAMES == check.ORACLE.FRAMES
    assert {name: entry[1:] for name, entry in check.ORACLE.ENTRIES.items()} == {'00D6': (0x00D6, 1, True), '015A': (0x015A, 3, False), '01E0': (0x01E0, 1, True)}
    assert check.ORACLE.POINTERS == {0xD7D2: check.MODEL.SEG_RECORD}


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


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('[(m.pointers[0xD7D2] + 2) & 0xFFFF] != 0', '[(m.pointers[0xD7D2] + 1) & 0xFFFF] != 0'),
    ('[(m.pointers[0xD7D2] + 2) & 0xFFFF] != 0', '[(m.pointers[0xD7D2] + 2) & 0xFFFF] == 0'),
    ("while m.stub('24BC:0C58') & 0xFF == 0 and m.w(0xD088) != 0:", "while m.stub('24BC:0C58') & 0xFF != 0 and m.w(0xD088) != 0:"),
    ("while m.stub('24BC:0C58') & 0xFF == 0 and m.w(0xD088) != 0:", "while m.stub('24BC:0C58') & 0xFF == 0 and m.w(0xD088) == 0:"),
    ("while m.stub('24BC:0C58') & 0xFF == 0 and m.w(0xD088) != 0:", "while m.stub('24BC:0C58') == 0 and m.w(0xD088) != 0:"),
    ('        m.setw(0xD088, w)\n', '        m.setw(0xD088, w + 1)\n'),
    ('    if m.b(0xA2EC) != 0:', '    if m.b(0xA2EC) == 0:'),
    ('b = (b + m.b(0x0D5E)) & 0xFFFF', 'b = (b - m.b(0x0D5E)) & 0xFFFF'),
    ('    while b > 0xB:', '    while b >= 0xB:'),
    ('b = (b - 0xC) & 0xFFFF', 'b = (b - 0xB) & 0xFFFF'),
    ('a = (a + 1) & 0xFFFF', 'a = (a + 2) & 0xFFFF'),
    ("m.library('26C9:12EC', (0xB - b) & 0xFFFF, 0)", "m.library('26C9:12EC', (0xA - b) & 0xFFFF, 0)"),
    ("m.library('26C9:12EC', (0xF - a) & 0xFFFF, 0)", "m.library('26C9:12EC', (0xE - a) & 0xFFFF, 0)"),
    ("reg['cx'], reg['si'], reg['di'] = 0x84, 0, 0x4000", "reg['cx'], reg['si'], reg['di'] = 0x85, 0, 0x4000"),
    ("reg['cx'], reg['si'], reg['di'] = 0x84, 0, 0x4000", "reg['cx'], reg['si'], reg['di'] = 0x84, 0, 0x4001"),
    ("m.library('26C9:149C', 0x82, 0)", "m.library('26C9:149C', 0x83, 0)"),
    ("    reg['bx'] = 0\n", "    reg['bx'] = 1\n"),
    ("reg['cx'], reg['si'], reg['di'] = first", "reg['cx'], reg['si'], reg['di'] = first[1], first[0], first[2]"),
    ("reg['cx'], reg['si'], reg['di'] = second", "reg['cx'], reg['si'], reg['di'] = second[1], second[0], second[2]"),
    ("m.calls.append(('out', 0x42, ax & 0xFF))", "m.calls.append(('out', 0x43, ax & 0xFF))"),
    ("m.calls.append(('out', 0x42, ax >> 8))", "m.calls.append(('out', 0x42, ax & 0xFF))"),
    ('        m.sb(m.bp - 2, ax)\n        m.sb(m.bp - 1, ax >> 8)', '        m.sb(m.bp - 2, ax >> 8)\n        m.sb(m.bp - 1, ax)'),
    ('m.setw(0xD088, w * m.w(0x0D5C) & 0xFFFF)', 'm.setw(0xD088, w + m.w(0x0D5C) & 0xFFFF)'),
    ('r015a(m, 6, 9, own=False)', 'r015a(m, 6, 8, own=False)'),
    ('r015a(m, 6, 7, own=False)', 'r015a(m, 7, 7, own=False)'),
    ("if m.stub('24BC:0C58') & 0xFF != 0 or m.w(0xD088) == 0:", "if m.stub('24BC:0C58') & 0xFF != 0 and m.w(0xD088) == 0:"),
    ("    m.stub('232A:0240')\n", "    m.stub('232A:022E')\n"),
    ("    if not active(m):\n        return\n    m.stub", "    if active(m):\n        return\n    m.stub"),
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
        found = check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []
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
    record['cases'][0]['calls'].append([0])
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
