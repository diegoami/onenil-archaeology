"""T537 (F532): the checker passes and each wrong reading is found."""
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
    spec = importlib.util.spec_from_file_location('t537_test_check', ROOT / 'runs/T537/check.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


check = _load()
SOURCE = (ROOT / 'runs/T537/model.py').read_text()
RECORD = json.loads((ROOT / 'runs/T537/ten-r0001.json').read_text())
MUTANTS = [
    ('min(record[(4 * staff + 2) & 0xFFFF], 0xB0)', 'min(record[(4 * staff + 2) & 0xFFFF], 0x90)'),
    ("memory['ds'][CHIN_FLAG] == 9", "memory['ds'][CHIN_FLAG] == 8"),
    ('toward_zero(value - 1, 8)', 'toward_zero(value - 1, 7)'),
    ('row += 4\n', 'row += 3\n'),
    ('return memory[\'ds\'][(MARKS + club) & 0xFFFF] * 1000', "return memory['ds'][(MARKS + club) & 0xFFFF] * 100"),
    ('or game[0x19] == club or', 'or'),
    ("step = min(toward_zero(ds[(D935 + club) & 0xFFFF], 0x12), 0x0B)", "step = min(toward_zero(ds[(D935 + club) & 0xFFFF], 0x11), 0x0B)"),
    ('which = 1 if ds[0xDCBA] == club else 2', 'which = 2 if ds[0xDCBA] == club else 1'),
    ('confidence = min(signed(p15[(base + 6) & 0xFFFF], 8), 0x20)', 'confidence = min(p15[(base + 6) & 0xFFFF], 0x20)'),
    ('put_word(ds, 0xD1D4, max(word(ds, 0xD1D4), 1))', 'pass'),
    ('word(ds, FUNDS + 4 * k) >> 2', 'word(ds, FUNDS + 4 * k) >> 3'),
    ('if tactics & (1 << (number - 1)) else 0', 'if tactics & (1 << number) else 0'),
    ('half = toward_zero(signed(total, 16), 2)', 'half = signed(total, 16) // 2'),
    ('toward_zero(signed(value, 32), 4)', 'toward_zero(value, 4)'),
    ('(half * 10000)', '(half * 1000)'),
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
    module = types.ModuleType('t537_mutant')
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
    record['calls']['1D7E'] += 1
    assert check.record_problems(record) != []
