"""T202 (F199): the league week's tail: 0AB9:9840 (random events) and the dummy results of the 96 clubs without a league: 0AB9:ECD8-ED8C."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t202_check", ROOT / "runs/T202/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

GOOD = {'league_weeks': 30, 'home_without': 0, 'foreign_with': 0, 'windows': 2, 'club_weeks': 384, 'sum': 1140, 'violations': 0,
        'one_week_max': 6, 'one_week_min': 0}


def test_the_cited_instructions_and_tables_are_in_the_listing():
    assert check.listing_errors() == [] and check.table_errors() == []


def test_the_level_bases_and_the_league_weeks():
    assert check.LEVEL_BASE == [0, 16, 32, 48, 64]
    weeks = check.league_weeks(0, 56)
    assert len(weeks) == 30 and weeks[:3] == [5, 6, 7] and weeks[-1] == 56 and check.league_weeks(4, 5) == [5] and check.league_weeks(5, 9) == [6, 7, 9]


def test_a_good_survey_is_accepted_and_each_relation_has_a_boundary():
    assert check.refused(GOOD) == []
    for key, value in (('league_weeks', 29), ('home_without', 1), ('foreign_with', 1)):
        assert check.refused({**GOOD, key: value}) == ['S1'], key
    for key, value in (('windows', 1), ('club_weeks', 383), ('violations', 1)):
        assert check.refused({**GOOD, key: value}) == ['S2'], key
    assert check.refused({**GOOD, 'sum': 1229}) == ['S2mean'] and check.refused({**GOOD, 'sum': 1075}) == ['S2mean']      # mean 3.2 is 1228.8; 2.8 is 1075.2
    assert check.refused({**GOOD, 'sum': 1228}) == [] and check.refused({**GOOD, 'sum': 1076}) == []
    assert check.refused({**GOOD, 'one_week_max': 5}) == ['S2mean'] and check.refused({**GOOD, 'one_week_min': 1}) == ['S2mean']


def test_the_expected_mean_follows_the_largest_goal():
    assert check.refused(GOOD, top=2) != [] and check.refused(GOOD, top=4) != []


def test_the_saved_season_holds_the_relations_and_changed_readings_do_not():
    path = check.T189.SAVES / "post-league30/SAVE1.1-0"
    if not path.exists():
        pytest.skip("no saves")
    final = path.read_bytes()
    games = sorted(check.T189.games() + [("post-league30", final)], key=lambda t: t[1][check.GAME])
    base = check.survey(games, final)
    assert check.refused(base) == [] and base['windows'] == 2 and base['club_weeks'] == 384 and base['home_without'] == 0 and base['foreign_with'] == 0
    for top in (2, 4):
        assert check.refused(check.survey(games, final, top), top), top


def fake_image():
    img = bytearray(check.T189.P15 + 15 * 20 + 15)
    top = max(check.T189.CLUB + 62 * 3, check.LIST + 176)
    return bytearray(max(len(img), top + 16))


def test_a_squad_s_goals_are_the_word_summed_over_the_squad():
    img = fake_image()
    club = 2
    base = check.T189.CLUB + 62 * (club - 1)
    img[base], img[base + 2] = 3, 4                         # two players in the squad
    p3, p4 = check.T189.P15 + 15 * 3, check.T189.P15 + 15 * 4
    img[p3 + 2], img[p3 + 3] = 0x02, 0x01                   # 258 goals: a word, not a byte
    img[p4 + 2] = 5
    assert check.club_goals(img, club) == 263


def test_the_windows_check_every_one_of_the_96_clubs_and_both_ends_of_the_bound(monkeypatch):
    final = fake_image()
    for i in range(176):
        final[check.LIST + i] = i + 1                       # club id = list position
    games = []
    for week in (4, 5):
        img = fake_image()
        img[check.GAME] = week
        games.append((str(week), img))
    monkeypatch.setattr(check, 'cal', lambda img, club, w: (0, 0, 0))
    monkeypatch.setattr(check, 'league_weeks', lambda lo, hi: [5])
    rises = {}
    monkeypatch.setattr(check, 'club_goals', lambda img, club: rises.get(club, 0) if img is games[1][1] else 0)
    assert check.window_survey(games, final)['violations'] == 0
    for club, value, bad in ((81, 7, 1), (81, -1, 1), (176, 7, 1), (176, 6, 0), (176, 0, 0), (80, 7, 0), (100, 6, 0)):
        rises.clear()
        rises[club] = value
        out = check.window_survey(games, final)
        assert out['violations'] == bad, (club, value)
        assert out['one_week_max'] == max(value if club > 80 else 0, 0) and out['windows'] == 1 and out['club_weeks'] == 96
