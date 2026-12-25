"""T701: the record of the watched week 22 (runs/T701) holds what F695 states, and a changed record is refused."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t701_check', ROOT / 'runs/T701/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)


def test_the_record_holds():
    assert check.problems() == []


def test_other_words_are_refused():
    record = check.load()
    record['events'][1]['D144'] = 291
    assert any('three words' in p for p in check.problems(record))
