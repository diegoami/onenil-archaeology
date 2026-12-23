"""T529 (F524): the checker passes and each wrong reading is found."""
import importlib.util
import json
import resource
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True


def _load():
    spec = importlib.util.spec_from_file_location('t529_test_check', ROOT / 'runs/T529/check.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


check = _load()
SOURCE = (ROOT / 'runs/T529/model.py').read_text()
RECORD = json.loads((ROOT / 'runs/T529/ten-r0001.json').read_text())
MUTANTS = [
    ("if memory['ds'][0x0D91] and flag & 0xFF:", "if flag & 0xFF:"),
    ("return []\n    if memory['p15']", "pass\n    if memory['p15']"),
    ('& (1 << 6):', '& (1 << 7):'),
    ('in (1, 2, 9) else 1', 'in (1, 2) else 1'),
    ('factor = 12', 'factor = 15'),
    ('min(value // 18, 11)', 'min(value // 18, 10)'),
    ('signed(0x1F - ', 'signed(0x1E - '),
    ('(weight * scale) & 0xFFFF) >> 8', '(weight * scale) & 0xFFFF) >> 7'),
    ('divisor = max(total, 1)', 'divisor = max(total, 100)'),
    ("decimals[0] = ord('0')", "decimals[0] = ord(' ')"),
    ("out[(record + 5) & 0xFFFF] = memory['p8'][8 * player + 7]", "out[(record + 5) & 0xFFFF] = 0"),
    ('history[head + 3] = 1 if', 'history[head + 3] = 0 if'),
    ("history[head:head + SHIFTED] = moved", "pass"),
    ("calls.append(('7826', code, (code + 7) & 0xFFFF))", "calls.append(('7826', code, code))"),
    ('game[0] = 0x3A', 'game[0] = game[0]'),
    ("filename = (name + b'.' + b'%d' % number)[:12]", "filename = (name + b'.' + b'%d' % number)[:11]"),
]


def _mutant_cap(old_limit):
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


def mutated_model(old, new):
    assert SOURCE.count(old) == 1, old
    module = types.ModuleType('t529_mutant')
    exec(compile(SOURCE.replace(old, new), 'model.py', 'exec'), module.__dict__)
    return module


def test_the_check_passes():
    assert check.listing_problems() == []
    assert check.comparison_problems() == []
    assert check.record_problems() == []


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (_mutant_cap(old_limit), old_limit[1]))
    try:
        found = check.comparison_problems(model=mutated_model(old, new)) != []
    except (MemoryError, IndexError, ValueError, KeyError, OverflowError):
        found = True
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['calls']['8A0F'] += 1
    assert check.record_problems(record) != []
