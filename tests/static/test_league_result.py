"""T620 (F615): the store of a league result as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t620_check', ROOT / 'runs/T620/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_machine_code_equals_the_model():
    assert check.all_problems() == []


def test_the_claims_hold():
    assert check.claim_problems() == []


def test_the_record_holds():
    assert check.listing_problems() == []


def test_every_pinned_instruction_runs():
    run, pinned = check.coverage()
    assert run == pinned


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
    ('home, away = score & 0x0F, score >> 4', 'away, home = score & 0x0F, score >> 4'),
    ("w.add('table', row(winner) + 1, w.ds[0xDCE0])", "w.add('table', row(winner) + 1, 3)"),
    ("w.add('table', row(side) + 1, 1)", "w.add('table', row(side) + 1, w.ds[0xDCE0])"),
    ("w.add('clubs', club_record(winner) + 0x35, 2)", "w.add('clubs', club_record(winner) + 0x35, 1)"),
    ('(opponent, 5)', '(opponent, 4)'),
    ("w.add_word('table', row(side) + 10, conceded)", "w.add_word('table', row(side) + 10, scored)"),
    ("w.put('form', form(side) + DEFEATS, 0)", "pass"),
    ("w.put('form', form(loser) + NO_DEFEAT, 0)", "pass"),
    ("if value > w.get('game'", "if value >= w.get('game'"),
    ('division -= 256 * (division >> 7)', 'division -= 0'),
    ('    for side in (club, opponent):\n        records_210f', '    for side in (opponent, club):\n        records_210f'),
    ("max(w.get('form', best), w.get('form', form(club) + counter))", "w.get('form', form(club) + counter)"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (mutant_cap(old_limit), old_limit[1]))
    try:
        found = check.comparison_problems(model=mutated_model(old, new)) != []
    except MemoryError:                     # a runaway mutant: the rule is found wrong
        found = True
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found
