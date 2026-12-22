"""T505 (F500): the checker passes and each wrong reading is found."""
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
    spec = importlib.util.spec_from_file_location('t505_test_check', ROOT / 'runs/T505/check.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


check = _load()
SOURCE = (ROOT / 'runs/T505/model.py').read_text()
RECORD = json.loads((ROOT / 'runs/T505/segment-r0001.json').read_text())
MUTANTS = [
    ('if streak[base + current] > streak[base + best]:', 'if streak[base + current] != streak[base + best]:'),
    ('game[(at + 0x43 + kind) & 0xFFFF] < streak', 'game[(at + 0x43 + kind) & 0xFFFF] <= streak'),
    ('game[(at + 0x2F + kind) & 0xFFFF] = club & 0xFF', 'game[(at + 0x2F + kind) & 0xFFFF] = 0'),
    ('return value - 256 if value >= 128 else value', 'return value'),
    ('(15 * player + 5)', '(15 * player + 6)'),
    ('if low < j:', 'if False:'),
    ('if player and memory', 'if memory'),
    ('if count < LIST_MAX:', 'if count <= LIST_MAX:'),
    ('add_scorers(memory, \'game\', 0x80)', 'add_scorers(memory, \'game\', 0x58)'),
    ('sort_by_goals(memory, 1, word(ds, COUNT))', 'sort_by_goals(memory, 2, word(ds, COUNT))'),
    ('LIST + 2:LIST + 42', 'LIST + 4:LIST + 44'),
    (', word(memory[cursor_region], cursor_at) + 16)', ', word(memory[cursor_region], cursor_at) + 15)'),
    ('>> 5) + 16 +', '>> 4) + 16 +'),
    ('enumerate(reversed(words))', 'enumerate(words)'),
    ('(40 * manager + 0x30) & 0xFFFF', '(40 * manager + 0x58) & 0xFFFF'),
    ('if not club:\n            continue', 'if not club:\n            break'),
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
    module = types.ModuleType('t505_mutant')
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
    except (MemoryError, IndexError, ValueError, RecursionError, OverflowError):
        found = True
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['calls']['210F'] += 1
    assert check.record_problems(record) != []
