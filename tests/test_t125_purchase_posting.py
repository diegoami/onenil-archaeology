"""[designed] T125's statement derivation refuses a statement whose own rows
stop reconciling: the check must not accept a mutated grid the way earlier
checkers accepted edited receipts (review findings on T105/T106/T110/T112).
"""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('t125_statement', ROOT/'runs/T125/statement.py')
statement = importlib.util.module_from_spec(spec)
spec.loader.exec_module(statement)


def test_check_passes(capsys):
    assert statement.check() == 0
    assert 'purchase posting: ready' in capsys.readouterr().out


def test_statement_rows_are_the_witnessed_ones():
    text = statement.SESSION.joinpath('step-0065.json').read_text()
    import json
    rows = statement.verify(statement.parse_statement(json.loads(text)['text']))
    assert rows['Players bought'] == 370_000
    assert rows['Contracts'] == 37_000
    assert rows['Gate receipts'] == 38_761
    assert rows['Player salaries'] == 58_060
    assert rows['Club funds'] == 13_751


@pytest.mark.parametrize('change', ['salaries', 'funds', 'fee', 'signing',
                                    'gate', 'total_out'])
def test_verify_rejects_mutated_rows(change):
    import json
    text = json.loads(statement.SESSION.joinpath('step-0065.json').read_text())['text']
    rows = statement.parse_statement(text)
    rows[{'salaries': 'Player salaries', 'funds': 'Club funds',
          'fee': 'Players bought', 'signing': 'Contracts',
          'gate': 'Gate receipts', 'total_out': 'TOTAL OUT'}[change]] += 100
    with pytest.raises(ValueError):
        statement.verify(rows)
