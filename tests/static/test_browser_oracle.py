"""T399 (F394): the club browser of a new game as the original runs it: the record's claims and a changed record is found."""
import copy
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t399_check", ROOT / "runs/T399/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
ROWS = check.rows()


def test_the_record_holds_the_four_sets_and_every_claim():
    assert [r['declared']['id'] for r in ROWS] == ['A', 'B', 'C', 'D']
    for r in ROWS:
        assert check.row_problems(r) == []


def test_a_repeated_place_is_found():
    r = copy.deepcopy(ROWS[0])
    r['places'][5] = r['places'][6]
    assert any('176 different' in p for p in check.row_problems(r))


def test_a_cursor_that_skips_a_place_is_found():
    r = copy.deepcopy(ROWS[0])
    r['shown'][3][1] = r['shown'][4][1]
    assert any('Down moved' in p for p in check.row_problems(r))


def test_a_division_not_at_a_block_start_is_found():
    r = copy.deepcopy(ROWS[3])
    i = r['place_names'].index(r['shown'][1][1])
    r['place_names'][i], r['place_names'][i + 1] = r['place_names'][i + 1], r['place_names'][i]
    assert check.row_problems(r)


def test_a_choice_that_changes_two_manager_bytes_is_found():
    r = copy.deepcopy(ROWS[1])
    r['manager_clubs_after'][2] = 5
    assert any('changed the manager bytes' in p for p in check.row_problems(r))


def test_a_chosen_club_other_than_the_shown_one_is_found():
    r = copy.deepcopy(ROWS[1])
    r['screen_club'] = 'Arsenal'
    assert any('not the one the screen showed' in p for p in check.row_problems(r))


def test_a_game_byte_that_does_not_hold_the_club_is_found():
    r = copy.deepcopy(ROWS[2])
    r['game_bytes_0_to_7'][5] += 1
    assert any('byte +5' in p for p in check.row_problems(r))


def test_the_check_passes_without_the_originals():
    assert check.check(replay=False) == 0
