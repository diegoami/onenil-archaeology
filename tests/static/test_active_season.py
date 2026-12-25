"""T704 (F697): one season with a manager who acts, weeks 1 to 44."""
import copy
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t704_check', ROOT / 'runs/T704/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
DATA = check.load()


def changed(key, value):
    claims = copy.deepcopy(check.CLAIMS)
    claims[key] = value
    return claims


def test_the_claims_hold_on_the_records():
    assert check.problems(DATA) == []


def test_wrong_claims_are_refused():
    for claims in (changed('weeks', 45),
                   changed('draws', 782950),
                   changed('club_matches', {'won': 19, 'drawn': 3, 'lost': 14}),
                   changed('rule_q', [[16, 358, 2594]]),
                   changed('boxes', {6: [5, 21533]}),
                   changed('replay_bar', {**check.CLAIMS['replay_bar'], 9: 11}),
                   changed('under_the_bar', [[4, 15, 2588]]),
                   changed('stop_bench_eligible', [2598]),
                   changed('team_not_done', {})):
        assert check.problems(DATA, claims)


def test_a_broken_chain_is_refused():
    data = copy.deepcopy(DATA)
    data['weeks'][20]['image_sha256'] = '0' * 64
    assert 'week 22 does not start where week 21 ends' in check.problems(data)


def test_name_values_in_a_replay_are_refused():
    data = copy.deepcopy(DATA)
    next(c for r in data['replay'] for c in r['changes'] if c['block'] == '[DS:D7AA]')['after'] = '41'
    assert any('name table values' in p for p in check.problems(data))
