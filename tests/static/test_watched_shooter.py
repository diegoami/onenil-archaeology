"""T541 (F536): the checker passes and each wrong reading is found."""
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
    spec = importlib.util.spec_from_file_location('t541_test_check', ROOT / 'runs/T541/check.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


check = _load()
SOURCE = (ROOT / 'runs/T541/model.py').read_text()
RECORD = json.loads((ROOT / 'runs/T541/watched-r0001.json').read_text())
MUTANTS = [
    ('this_human or level != 0 or not other_human', 'this_human or level != 0'),
    ('this_human or level != 0 or not other_human', 'level != 0 or not other_human'),
    ('this_human or level != 0 or not other_human', 'this_human or not other_human'),
    ('if confidence < 0x20:', 'if confidence <= 0x20:'),
    ('base = stale + 0x20 if flag == 0 else 0', 'base = confidence + 1'),
    ('base = stale + 0x20 if flag == 0 else 0', 'base = 0'),
    ('base += 0x20 if number >= 0x15 else energy', 'base += energy'),
    ('value >>= 1', 'value >>= 0'),
    ('(value >> 2)', '(value >> 1)'),
    ('if flags[number]:', 'if True:'),
    ('if index < 12 and d29:', 'if d29:'),
    ('return max(total, 1)', 'return total'),
    ('value > draw', 'value >= draw'),
    ('if abs(across) > 4:', 'if abs(across) >= 0:'),
    ('across += 3', 'across += 2'),
    ('out[-1][0] -= 3', 'out[-1][0] -= 0'),
    ('if slot and [across, along] == out[-1]:', 'if False:'),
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
    module = types.ModuleType('t541_mutant')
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
    except MemoryError:
        found = True
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['ratings'][0]['ratings']['18'] += 1
    assert check.record_problems(record) != []
