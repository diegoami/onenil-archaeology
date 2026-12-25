"""T698: the half-time sale and release records (runs/T698) hold, and a changed record is refused."""
import copy
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t698_check', ROOT / 'runs/T698/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)


def test_the_records_hold():
    assert check.problems() == []


def test_a_sale_that_writes_nothing_is_refused():
    docs = copy.deepcopy(check.load())
    docs['B']['changed_at_the_screen'] = []
    assert check.problems(docs)


def test_a_release_that_asks_is_refused():
    docs = copy.deepcopy(check.load())
    docs['release-in-the-player-panel']['waits'][3]['message'] = 'the release question'
    assert check.problems(docs)
