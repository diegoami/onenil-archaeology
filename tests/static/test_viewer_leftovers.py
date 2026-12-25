"""T706: what a visit to the seasonal-history viewer leaves outside the save (runs/T706). The record holds; a changed one is refused."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t706_check', ROOT / 'runs/T706/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)

RECORD = json.loads(check.RECORD.read_text())


def changed(edit):
    record = copy.deepcopy(RECORD)
    edit(record)
    return check.problems(record)


def test_the_record_and_the_finding_hold():
    assert check.problems(RECORD) == []
    assert check.finding_problems((ROOT / 'findings/F699.md').read_text()) == []


def test_a_week_that_differs_is_refused():
    assert changed(lambda r: r['weeks']['fill-A5'].update(draws=17158)) == ['the five weeks are not one week']


def test_a_missing_week_is_refused():
    assert changed(lambda r: r['weeks'].pop('fill-00'))


def test_a_byte_above_the_stack_pointer_is_refused():
    assert changed(lambda r: r['runs'].append(['linear 50000', 1]))


def test_a_saved_byte_is_refused():
    assert changed(lambda r: r.update(saved_bytes_that_differ=1)) == ['a saved byte differs after the visit']
