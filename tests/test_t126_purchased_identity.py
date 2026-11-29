"""[designed] T126's identity derivation refuses a record that no longer says
what the league data and the rosters say: a mutated id, a missing roster
entry, a different landing slot or an unrefilled vacated slot must all fail.
"""
import copy
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('t126_identity', ROOT/'runs/T126/identity.py')
identity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(identity)


def record():
    return json.loads(identity.RECORD.read_text())


def test_check_passes(capsys):
    assert identity.check() == 0
    assert 'purchased identity: ready' in capsys.readouterr().out


def test_identity_is_the_pool_rule():
    found = identity.identity()
    assert found['name'] == 'Gould'
    assert found['pool_index'] == 2117
    assert found['save_id'] == 2118
    assert found['club'] == 106
    assert found['names_per_club'] == 20


@pytest.mark.parametrize('change', ['save_id', 'pool_index', 'baseline_missing',
                                    'post_missing', 'slot', 'refill', 'row_age', 'row_club'])
def test_check_rejects_mutated_record(change):
    data = copy.deepcopy(record())
    if change == 'save_id':
        data['identity']['save_id'] += 1
    elif change == 'pool_index':
        data['identity']['pool_index'] += 1
    elif change == 'baseline_missing':
        data['observed']['baseline']['coventry'][17] = 0
    elif change == 'post_missing':
        data['observed']['post_purchase']['blackburn'][18] = 0
    elif change == 'slot':
        row = data['observed']['post_purchase']['blackburn']
        row[17], row[18] = row[18], row[17]
    elif change == 'row_age':
        data['observed']['row_after']['age'] = 27
    elif change == 'row_club':
        data['observed']['row_after']['club'] = 106
    elif change == 'refill':
        data['observed']['post_purchase']['coventry'][17] = \
            data['observed']['baseline']['coventry'][17]
    with pytest.raises((ValueError, SystemExit, json.JSONDecodeError)):
        identity.check(data)
