"""T691: stop watching in week 1 and the week after (runs/T691). The records hold; a changed one is refused."""
import copy
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t691_check', ROOT / 'runs/T691/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)

RUNS = check.records()


def changed(edit):
    runs = copy.deepcopy(RUNS)
    edit(runs)
    return check.problems(runs)


def test_the_records_hold():
    assert check.problems(RUNS) == []


def test_an_r_that_acts_at_once_in_run_c_is_refused():
    assert changed(lambda r: r['c']['at_R'][0]['after_step'].update(D074=1)) == ['c: R with the clock stopped is not held in D1CC']


def test_a_word_of_r_in_week_2_is_refused():
    assert changed(lambda r: r['a']['flags_at_first_tick'][1].update(D075=1)) == ["a: a word of R stands at week 2's first tick"]


def test_a_week_2_without_its_statistics_is_refused():
    def edit(r):
        r['c']['statistics_drawn'] = [s for s in r['c']['statistics_drawn'] if s['week'] == 1]
    assert changed(edit) == ['c: week 2 is not watched to its end']


def test_runs_a_and_b_that_differ_are_refused():
    assert changed(lambda r: r['b']['weeks'][1].update(draws=1)) == ['a and b differ in week 2']
