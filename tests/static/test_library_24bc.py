"""T493 (F488): the checker passes and each wrong reading is found."""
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
    spec = importlib.util.spec_from_file_location('t493_test_check', ROOT / 'runs/T493/check.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


check = _load()
SOURCE = (ROOT / 'runs/T493/model.py').read_text()
RECORD = json.loads((ROOT / 'runs/T493/library-r0002.json').read_text())
MUTANTS = [
    ('if spare >= 2 else', 'if spare >= 3 else'),
    ('spare >> 1', '(spare + 1) >> 1'),
    ('if len(result) < width:', 'if len(result) <= width:'),
    ('cut(result + SPACE)', 'cut(SPACE + result)'),
    ('return {-2 * i:', 'return {2 * i:'),
    ('return True if source else before', 'return True'),
    ('return True if source else before', 'return bool(source)'),
    ('source[len(source) - 1 - i]', 'source[i]'),
    ('if mode > GRAPHICS:\n        x', 'if mode >= GRAPHICS:\n        x'),
    ('(2 * position - 2)', '(2 * position)'),
    ('writes[(start + 2 * i + 1) & 0xFFFF] = attribute & 0xFF', 'writes[(start + 2 * i + 1) & 0xFFFF] = attribute >> 8'),
    ('(attribute & 0xFFFF) >> 4', 'attribute >> 8'),
    ('return 0, [(\'1B30\', 0, mode, 0)]', 'return 0, [(\'1B30\', mode, 0, 0)]'),
    ('return CELLS, []', 'return CELLS - 1, []'),
    ('if flag & 0xFF else []', 'if flag else []'),
    ("('0116', 0)", "('0116', 1)"),
    ('(4, x & 0xFFFF, y & 0xFFFF)', '(4, y & 0xFFFF, x & 0xFFFF)'),
    ('(2 * left) & 0xFFFF', 'left & 0xFFFF'),
    ('(8, top & 0xFFFF', '(8, bottom & 0xFFFF'),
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
    module = types.ModuleType('t493_mutant')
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
    except (MemoryError, IndexError, ValueError, OverflowError):
        found = True
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['calls']['00E4'] += 1
    assert check.record_problems(record) != []
