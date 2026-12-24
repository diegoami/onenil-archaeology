"""T692: the two careers' records (runs/T692) chain, agree with T619 where it has the week, and a changed record is refused."""
import copy
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t692_check', ROOT / 'runs/T692/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)


def test_the_records_hold():
    assert check.problems() == []


def test_a_week_that_is_not_t619s_is_refused():
    steps = copy.deepcopy(check.chain('a'))
    steps[2]['image_sha256'] = '0' * 64
    assert any('not T619' in p for p in check.problems({'a': steps}))


def test_the_unfinished_week_breaks_the_chain():
    steps = check.chain('a')[:70] + [check.load('a', 71)] + check.chain('a')[71:]
    assert any('does not start' in p for p in check.problems({'a': steps}))
