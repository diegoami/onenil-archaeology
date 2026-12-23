"""T572 (F567): the cup round lists of T262 and T263 run again with `167D`, `18BB` and `12B1` as machine code: the second-leg line adds 1 to the list's row, so two-legged ties are two rows apart;
the rule against the machine code, the rows that change against T262's and T263's records, the committed screens, the record."""
import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t572_check', ROOT / 'runs/T572/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())
PAGES = check.all_pages()
SMALL = [p for _, p in check.NAMED] + check.full_pages() + check.random_pages()[:24]
SCREENS = check.S.corpus_screens()


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


def test_the_routines_run_are_pinned():
    assert check.listing_problems() == []


def test_the_rule_is_the_machine_code_on_every_page():
    assert check.comparison_problems() == []


def test_the_unchanged_rule_loads_as_a_mutant_does():
    assert check.comparison_problems(model=mutated_model('def colour(club):', 'def colour(club):'), cases=SMALL) == []


MUTANTS = [
    # the second-leg line leaves the list's row alone, as T262's and T263's stubs did
    ("    return array('H', bytes(out['regions']['buf'])).pop()", "    return row"),
    ("                    row = legs(state, events, club, week, flag, row, column)", "                    legs(state, events, club, week, flag, row, column)"),
    ("                counter = legs(state, events, club, week_, leg, counter, column)", "                legs(state, events, club, week_, leg, counter, column)"),
    # the column switches after another row, or does not restart at the row 6
    ("                if row > first.LAST_ROW:", "                if row > first.LAST_ROW + 1:"),
    ("                    row, column = 6, first.SECOND_COLUMN", "                    row, column = 7, first.SECOND_COLUMN"),
    ("                    row, column = 6, first.SECOND_COLUMN", "                    column = first.SECOND_COLUMN"),
    # the title, the colour and the column of the box
    ("        title(events, kind, week, 2, 1)", "        title(events, kind, week, 3, 1)"),
    ("events.append(('put', '232A:041B', 7,", "events.append(('put', '232A:041B', 5,"),
    ("            counter += 1\n", "            counter += 2\n"),
    ("            title(events, kind_, week_, (row - 1) & 0xFF, (column - 0x12) & 0xFF)", "            title(events, kind_, week_, row & 0xFF, (column - 0x12) & 0xFF)"),
    # the group lines are not drawn
    ("            line(state, events, club, week_, row, column)\n\n    second.box", "            events.append(('line', club, week_, row, column))\n\n    second.box"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []


def test_two_legged_ties_go_two_rows_apart_and_switch_column_after_eight():
    page = next(p for p in check.full_pages() if p[0] == 'b' and len(p[3]) == 9)
    rows = check.rows_of(check.machine_run(page, *check.world(page[3], 0))['events'])
    assert [r[2:] for r in rows] == [[r, 19] for r in range(6, 21, 2)] + [[6, 59]]


def test_the_single_leg_list_goes_one_row_apart_and_switches_after_sixteen():
    page = next(p for p in check.full_pages() if p[0] == 'a' and len(p[3]) == 17)
    rows = check.rows_of(check.machine_run(page, *check.world(page[3], 0))['events'])
    assert [r[2:] for r in rows] == [[r, 19] for r in range(6, 22)] + [[6, 59]]


# ---------------------------------------------------------------- the committed screens

def test_every_committed_cup_screen_is_drawn_by_the_machine_code_and_the_rule():
    assert check.screen_problems(SCREENS) == []
    counts, bad = check.screen_comparison(SCREENS)
    assert bad == [] and counts == RECORD['screens'] and counts['full two-legged round lists'] == 6


FULL_PAGE = next(s for s in SCREENS if '1st leg' in s[0] and len(check.match_rows(s[0].split('\n'))) == 16)


def test_the_screen_comparison_refuses_a_different_screen(monkeypatch):
    draw = check.canvas
    monkeypatch.setattr(check, 'canvas', lambda events: draw(events[:40]))          # most of the page is left out
    assert check.screen_comparison([FULL_PAGE])[1] == [FULL_PAGE[1]]


def test_a_rule_that_keeps_the_row_differs_on_a_committed_screen():
    old = mutated_model("    return array('H', bytes(out['regions']['buf'])).pop()", "    return row")
    assert check.screen_problems([FULL_PAGE], old) == [f'the rule differs from the machine code on the page of {FULL_PAGE[1]}']


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_the_record_lists_the_rows_that_move():
    assert RECORD['changed against the records of T262 and T263'] == {
        "a:the European cups' first page lists the week 10 with the second leg of the week 12": {'ties': 2, 'moved': [[9, 10, 7, 8]], 'other than the row differs': False}}


def test_a_changed_record_is_found():
    rec = copy.deepcopy(RECORD)
    rec['cases'][0]['rows'].pop()
    assert check.record_problems(rec) == ['the record differs in cases']


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--check'], capture_output=True, text=True)
    assert out.returncode == 0 and out.stdout.startswith('T572 ok')
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
