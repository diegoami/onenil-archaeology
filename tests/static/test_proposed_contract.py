"""T711 (F703): a new contract on the proposed terms."""
import copy
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t711_check', ROOT / 'runs/T711/check.py')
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
    for claims in (changed('menu_draws', 3),
                   changed('a_record_byte', [38727, '66', 'e8']),
                   changed('refused_week', ['too many goalkeepers', 257]),
                   changed('parts', {**check.CLAIMS['parts'], 'b-r0002': [44, 16, 358, check.REFUSED]}),
                   changed('week', {**check.CLAIMS['week'], 'draws': 22038}),
                   changed('scan', {**check.CLAIMS['scan'], 43: {check.CHAIRMAN: [2]}})):
        assert check.problems(DATA, claims)


def test_a_changed_record_is_refused():
    data = copy.deepcopy(DATA)
    data['b-r0002']['changes'].append({'block': '[DS:DCC4]', 'at': 58, 'length': 1, 'before': '00', 'after': '01'})
    assert any('b changes' in p for p in check.problems(data))
