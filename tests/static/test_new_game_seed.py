"""T708: the record of the rating bar under both seeds holds what F646's correction states, and a changed record is refused."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t708_rating', ROOT / 'runs/T708/rating.py')
rating = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = rating
spec.loader.exec_module(rating)
RECORD = json.loads((ROOT / 'runs/T708/rating-r0001.json').read_text())


def test_the_record_and_the_call_graph_hold():
    assert rating.problems(RECORD) == []


def test_a_bar_that_does_not_differ_is_refused():
    record = copy.deepcopy(RECORD)
    record['runs']['pointer null'] = record['runs']['pointer at A51C, clock 0C1E:1E32']
    assert any('column 52' in p for p in rating.problems(record))
