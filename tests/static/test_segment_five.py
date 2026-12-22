"""T509 (F504): the checker passes and each wrong reading is found."""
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
    spec = importlib.util.spec_from_file_location('t509_test_check', ROOT / 'runs/T509/check.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


check = _load()
SOURCE = (ROOT / 'runs/T509/model.py').read_text()
RECORD = json.loads((ROOT / 'runs/T509/five-r0001.json').read_text())
MUTANTS = [
    ('if x <= 0x20 else 0x61', 'if x < 0x20 else 0x61'),
    ("name[:max(dot - 1, 0)]", "name"),
    ("+ b'.1-0')", "+ b'.1-1')"),
    ("memory['backup'][SAVE_LINE:SAVE_LINE + 160] = memory['screen'][SAVE_LINE:SAVE_LINE + 160]", 'pass'),
    ('if level < 3 and', 'if level < 4 and'),
    ('(ds[REPUTATION + club] + 5) & 0xFF', '(ds[REPUTATION + club] + 4) & 0xFF'),
    ('if club in (ds[HUMANS[0]], ds[HUMANS[1]]):', 'if club in (ds[HUMANS[0]],):'),
    ('for round_ in range(1, 5):', 'for round_ in range(1, 4):'),
    ('for k in range(1, 12):', 'for k in range(1, 11):'),
    ('for k in range(1, 6):', 'for k in range(1, 5):'),
    ("ds[ORDER + 1:ORDER + 1 + CLUBS] = saved", 'pass'),
    ("memory['club'][(row(club) + 0x3A) & 0xFFFF] = 1", 'pass'),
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
    module = types.ModuleType('t509_mutant')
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
    record['calls']['0000'] += 1
    assert check.record_problems(record) != []
