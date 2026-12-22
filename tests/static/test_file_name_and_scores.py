"""T525 (F520): the file name, save and quit, club lines and values as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t525_check', ROOT / 'runs/T525/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_machine_code_equals_the_model():
    assert check.all_problems() == []


def test_the_claims_hold():
    assert check.claim_problems() == []


def test_the_record_holds():
    assert check.listing_problems() == []


def test_a_changed_record_is_found():
    record = check.record_now()
    record['digest'] = '0' * 64
    assert check.listing_problems(record) == ['digest differs from the record']


def mutated_model(old, new):
    """The model with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    mod.__dict__['__file__'] = 'model.py'
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


MUTANTS = [     # each is a wrong reading of the routines
    ('if w.ds[0xDCD8] == 2:', 'if w.ds[0xDCD8] == 3:'),
    ("name.replace(b'.', b' ').replace(b' ', b'')", "name.replace(b' ', b'')"),
    ('while len(name) < 4:', 'while len(name) < 3:'),
    ('% 100\n    store', '% 1000\n    store'),
    ('return 0x0F', 'return 0x0E'),
    ('if not club:\n        return', 'if club == 1:\n        return'),
    ('int(low > high)', 'int(low < high)'),
    ('col + 2)', 'col + 3)'),
    ('if not weight:', 'if weight < 2:'),
    ('2 * staff_rating(w, club)', 'staff_rating(w, club)'),
    ('half = int(total / 2)', 'half = total // 2'),
    ('mine << 7', 'mine << 6'),
    ('name[:at][:15]', 'name[:at + 1][:15]'),
    ('if w.answers.pop(0) or not failed_1194(w, 0):', 'if not failed_1194(w, 0):'),
    ('!= 0xFF and ask_06e5', '!= 0xFE and ask_06e5'),
    ('game[(g + 0xF4) & 0xFFFF] or', 'game[(g + 0xF4) & 0xFFFF] and'),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (mutant_cap(old_limit), old_limit[1]))
    try:
        found = check.probe_problems(model=mutated_model(old, new)) != []
    except MemoryError:                     # a runaway mutant: the rule is found wrong
        found = True
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found
