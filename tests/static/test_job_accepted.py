"""T703: the records of the accepted job (runs/T703) chain and hold what F696 states, and a changed record is refused."""
import copy
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t703_check', ROOT / 'runs/T703/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)


def test_the_records_hold():
    assert check.problems() == []


def test_a_broken_chain_is_refused():
    chains = {c: copy.deepcopy(check.chain(c)) for c in check.CHAINS}
    chains['c2'][3]['image_sha256'] = '0' * 64
    assert any('does not start' in p for p in check.problems(chains))


def test_a_hire_that_is_not_played_is_refused():
    record = copy.deepcopy(check.ways())
    record['cases']['hire, into the eleven, PLAY GAME']['played']['menu_reached'] = False
    assert any('does not get the week played' in p for p in check.problems(offers=record))
