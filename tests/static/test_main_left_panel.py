"""T227 (F224): the main screen's left panel: the comma formatter, the season, the competition label, the drawing, the reading of a panel, the facts read from a saved game, the names, the controls and the record."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t227_check", ROOT / "runs/T227/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T227/panel-r0001.json'
HAVE_SAVES = (ROOT / '.cache/saves/new-season/SAVE1.1-0').exists()
Opp = check.Opponent
Panel = check.Panel
BLOCKS = None


def blocks():
    global BLOCKS
    if not check.T225.BLOCKS:
        check.T225._offsets()
    BLOCKS = check.T225.BLOCKS
    return BLOCKS


def rows(p):
    return check.draw(p)


SAMPLE = Panel('Rangers', 'Smith', 1234567, 3, 1994, 'Friendly #1', Opp('Celtic', 'Burns', 'EUROPEAN', None, 'away'))


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 709


def test_a_changed_cited_text_is_refused(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    assert check.listing_errors() == [f'{f} {a}: {t} x']
    monkeypatch.setattr(check, 'CITED', [(f, '0000', t)])
    assert len(check.listing_errors()) == 1


def test_the_strings_are_the_listings_text_and_a_changed_one_is_refused(monkeypatch):
    assert check.string_errors() == []
    assert check.CS[0x1195] == '/' and check.CS[0xBF] == '0' and check.CS[0x1429] == ' '
    f, a, t = check.STRINGS[3]
    monkeypatch.setattr(check, 'STRINGS', [(f, a, t + '!')])
    assert check.string_errors() == [f"{f} {a}: string {t + '!'!r}"]
    f, a, t = check.STRINGS[0]
    monkeypatch.setattr(check, 'STRINGS', [(f, a, 'x')])
    assert len(check.string_errors()) == 1
    monkeypatch.setattr(check, 'STRINGS', [(f, '0000', t)])
    assert len(check.string_errors()) == 1


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert len(check.TABLE_SHAS) == 6
    patched = dict(check.DS)
    patched[0xA26A + 8] = 4
    monkeypatch.setattr(check, 'DS', patched)
    assert check.table_errors() == ['DS:A26A']


@pytest.mark.parametrize('value', [0, 5, 99, 100, 999, 1000, 1001, 12345, 100000, 999999, 1000000, 1234567, 12345678, 2 ** 31 - 1,
                                   -1, -99, -100, -999, -1000, -1001, -48000, -999999, -1000000, -2 ** 31])
def test_the_comma_formatter_is_the_grouping_by_three(value):
    assert check.grouped(value) == format(value, ',')


def test_the_comma_formatter_never_puts_a_comma_after_the_minus_or_at_the_front():
    assert check.grouped(-100) == '-100'
    assert check.grouped(-48000) == '-48,000'
    assert check.grouped(100) == '100'
    assert check.grouped(1000) == '1,000'


def test_the_two_digit_year_has_a_leading_zero():
    assert [check.two_digits(y) for y in (0, 5, 9, 10, 95, 99, 100, 1995, 2000, 2009, 2010)] == ['00', '05', '09', '10', '95', '99', '00', '95', '00', '09', '10']


def test_the_season_is_the_year_the_slash_and_the_next_two_digits():
    assert [check.season(y) for y in (1993, 1994, 1995, 1999, 2008, 2099)] == ['1993/94', '1994/95', '1995/96', '1999/00', '2008/09', '2099/00']


@pytest.mark.parametrize('week,kind,label', [
    (1, 1, 'Friendly #1'), (4, 1, 'Friendly #4'), (35, 2, 'Friendly'), (5, 0, 'League match #1'), (7, 0, 'League match #3'), (9, 0, 'League match #4'),
    (8, 3, 'League Cup R#1'), (25, 3, 'League Cup QF'), (37, 3, 'League Cup Final'), (41, 4, 'FA Cup QF'), (46, 4, 'FA Cup SF'), (51, 4, 'FA Cup Final'),
    (10, 6, 'Eurpn Cup R#1 L#1'), (12, 6, 'Eurpn Cup R#1 L#2'), (20, 7, 'Cup Win. R#2 L#1'), (22, 8, 'UEFA Cup R#2 L#2'),
    (27, 5, 'Euro cups'), (10, 5, 'Euro cups R#1 L#1'), (58, 10, 'End of season'), (0, 0, 'League match'), (23, 7, 'Cup Win.'), (34, 8, 'UEFA Cup'),
    (27, 6, 'Eurpn Cup Group'), (57, 6, 'Eurpn Cup Final'), (27, 7, 'Cup Win. QF L#1'), (33, 7, 'Cup Win. QF L#2'), (39, 8, 'UEFA Cup SF L#1'), (43, 7, 'Cup Win. SF L#2'),
    (48, 7, 'Cup Win. Final'), (48, 8, 'UEFA Cup Final L#1'), (53, 8, 'UEFA Cup Final L#2')])
def test_the_competition_label(week, kind, label):
    assert check.competition(week, kind) == label


def test_the_round_labels_come_from_the_table_up_to_the_week_0x16_and_from_the_code_after_it():
    assert check.competition(0x16, 8) == 'UEFA Cup R#2 L#2'                  # DS:8826 + 8 * 0x16
    assert check.competition(0x17, 8) == 'UEFA Cup'                           # the week 0x17 is of the class 4: 1334 has no round for it
    assert check.competition(0x1B, 8) == 'UEFA Cup QF L#1'


def test_the_round_of_a_european_cup_after_the_week_0x16():
    assert [check.euro_round(0x39, 6), check.euro_round(0x1B, 6), check.euro_round(0x30, 6)] == ['Final', 'Group', 'Group']
    assert [check.euro_round(w, 7) for w in (0x1B, 0x21, 0x27, 0x2B, 0x30, 0x35, 0x1C, 0x39)] == ['QF L#1', 'QF L#2', 'SF L#1', 'SF L#2', 'Final', 'Final L#2', '', '']
    assert [check.euro_round(w, 8) for w in (0x1B, 0x21, 0x27, 0x2B, 0x30, 0x35, 0x1C, 0x39)] == ['QF L#1', 'QF L#2', 'SF L#1', 'SF L#2', 'Final L#1', 'Final L#2', '', '']


def test_a_label_is_cut_at_twenty_letters_and_one_trailing_space_is_dropped(monkeypatch):
    real = check.pstr
    monkeypatch.setattr(check, 'pstr', lambda a: 'x' * 19 if a == check.KIND_BASE else real(a))
    assert check.competition(5, 0) == 'x' * 19                                # 19 letters and the space make 20: the space goes
    monkeypatch.setattr(check, 'pstr', lambda a: 'x' * 18 if a == check.KIND_BASE else ('y' * 9 if a == check.ROUND_BASE + 40 else real(a)))
    assert check.competition(5, 0) == 'x' * 18 + ' ' + 'y'                    # 'xxxxxxxxxxxxxxxxxx ' and 'y' fill 20, the rest is cut
    monkeypatch.setattr(check, 'pstr', lambda a: 'x' * 25 if a == check.KIND_BASE else real(a))
    assert check.competition(5, 0) == 'x' * 20
    monkeypatch.setattr(check, 'pstr', lambda a: 'x' if a == check.KIND_BASE else ('  ' if a == check.ROUND_BASE + 40 else real(a)))
    assert check.competition(5, 0) == 'x  '                                   # only the last space is dropped


def test_the_venues_are_away_home_neutral():
    assert check.VENUES == ('away', 'home', 'neutral')


def test_the_panel_is_drawn_over_the_stored_screen_at_the_cells_of_the_routine():
    out = rows(SAMPLE)
    assert out[2] == '├ Rangers-------- ┤'
    assert out[4] == '├ Smith           ┤'
    assert out[6] == '├ 1,234,567       ┤'
    assert out[7] == '│ LEAGUE POS.   3 │'
    assert out[8] == '│ SEASON  1994/95 │'
    assert out[12] == '├ Celtic--------- ┤'
    assert out[14] == '├ Burns           ┤'
    assert out[16] == '├ EUROPEAN        │'
    assert out[17] == '│ LEAGUE POS.     │'
    assert out[20] == '├Friendly #1      ┤'
    assert out[21] == '│VENUE       away │'
    assert len(out) == 25 and all(r == '' for r in out[23:])


def test_the_opponents_place_is_right_aligned_when_it_is_drawn():
    p = SAMPLE._replace(opponent=Opp('Chelsea', 'Ball', 'PREMIER LEAGUE', 9, 'neutral'))
    out = rows(p)
    assert out[17] == '│ LEAGUE POS.   9 │'
    assert out[21] == '│VENUE    neutral │'
    assert rows(p._replace(opponent=p.opponent._replace(place=12)))[17] == '│ LEAGUE POS.  12 │'


def test_a_panel_without_an_opponent_keeps_the_stored_screen_below_the_header():
    out = rows(SAMPLE._replace(opponent=None))
    blank = check.T221.template(0x69C4)
    assert [out[i] for i in range(11, 19)] == blank[11:19] and out[21] == blank[21]
    assert out[20] == '├Friendly #1      ┤'


def test_the_club_0_draws_the_manager_and_nothing_else():
    out = rows(SAMPLE._replace(club=None))
    blank = check.T221.template(0x69C4)
    assert out[4] == '├ Smith           ┤'
    assert [r for i, r in enumerate(out) if r != blank[i]] == ['├ Smith           ┤']


def test_a_long_name_fills_the_field_without_a_dash():
    p = SAMPLE._replace(club='Slo. Bratislava')
    assert rows(p)[2] == '├ Slo. Bratislava ┤'


@pytest.mark.parametrize('p', [
    SAMPLE,
    SAMPLE._replace(opponent=Opp('Chelsea', 'Ball', 'PREMIER LEAGUE', 9, 'home'), money=-48000, place=12, year=1999, label='League match #28'),
    SAMPLE._replace(opponent=None, label='End of season', money=5),
    SAMPLE._replace(opponent=Opp('Slo. Bratislava', 'Galis', 'DIVISION TWO', 22, 'neutral'), club='Manchester Utd', year=2008)])
def test_a_panel_is_read_from_its_own_drawing(p):
    text = '\n'.join(rows(p))
    assert check.read(text) == p
    assert check.differences(text) == []
    assert check.explain(text) == []


def test_a_changed_cell_is_a_difference_on_its_row():
    lines = rows(SAMPLE)
    lines[6] = '├ 1,234,568       ┤'
    assert check.differences('\n'.join(lines)) == []                      # the money is read back as printed and drawn again
    lines = rows(SAMPLE)
    lines[8] = '│ SEASON  1994/96 │'
    assert [r for r, _, _ in check.differences('\n'.join(lines))] == [9]
    assert check.explain('\n'.join(lines)) == ["row 9: drawn '│ SEASON  1994/95 │', screen '│ SEASON  1994/96 │'"]
    lines = rows(SAMPLE)
    lines[6] = '├ 1234567         ┤'
    assert [r for r, _, _ in check.differences('\n'.join(lines))] == [7]
    lines = rows(SAMPLE)
    lines[21] = '│VENUE      away  │'
    assert [r for r, _, _ in check.differences('\n'.join(lines))] == [22]


def test_the_cells_beyond_the_box_are_not_the_panels():
    lines = rows(SAMPLE)
    lines[3] = lines[3] + '    anything'
    assert check.differences('\n'.join(lines)) == []


def test_the_labels_142b_can_make():
    labels = check.labels()
    assert len(labels) == 86
    assert {'Friendly #1', 'League match #30', 'End of season', 'Euro cups', 'UEFA Cup Final L#2', 'Eurpn Cup Group'} <= labels
    assert 'League match #31' not in labels


def test_the_rules_of_a_panel():
    assert check.panel_rules(SAMPLE) == []
    assert check.panel_rules(SAMPLE._replace(label='Friendly #9')) == ['the label is not one 142B makes']
    assert check.panel_rules(SAMPLE._replace(place=0)) == ['the place']
    assert check.panel_rules(SAMPLE._replace(place=23)) == ['the place']
    assert check.panel_rules(SAMPLE._replace(place=1)) == check.panel_rules(SAMPLE._replace(place=22)) == []
    assert check.panel_rules(SAMPLE._replace(opponent=SAMPLE.opponent._replace(club='Rangers'))) == ['the club meets itself']
    assert check.panel_rules(SAMPLE._replace(opponent=SAMPLE.opponent._replace(venue='abroad'))) == ['the venue']
    assert check.panel_rules(SAMPLE._replace(opponent=SAMPLE.opponent._replace(venue='neutral'))) == ['a neutral ground outside the semi-finals and the finals']
    for label in ('League Cup SF', 'FA Cup Final', 'League Cup Final', 'Eurpn Cup Final'):
        assert check.panel_rules(SAMPLE._replace(label=label, opponent=SAMPLE.opponent._replace(venue='neutral'))) == []
    assert check.panel_rules(SAMPLE._replace(label='UEFA Cup SF L#1', opponent=SAMPLE.opponent._replace(venue='neutral'))) == ['a neutral ground outside the semi-finals and the finals']


# ---------------------------------------------------------------- the corpus

def record_text(lines, name='step-0001.json'):
    return json.dumps({'text': '\n'.join(lines)})


def write(tmp, rel, content):
    f = tmp / 'runs' / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(content)


def test_the_corpus_is_the_panels_of_the_records_that_show_the_header(monkeypatch, tmp_path):
    full = rows(SAMPLE)
    other = rows(SAMPLE._replace(money=5))
    write(tmp_path, 'a/step-0001.json', record_text(full))
    write(tmp_path, 'a/step-0002.json', record_text(full))
    write(tmp_path, 'b/step-0001.json', record_text(other))
    covered = list(full)
    covered[11] = '│ NEXT OPPONENTS  ┌'
    write(tmp_path, 'c/step-0001.json', record_text(covered))
    write(tmp_path, 'c/step-0002.json', record_text(full[:24]))                       # 24 rows: not a screen
    write(tmp_path, 'c/step-0003.json', json.dumps({'other': 'NEXT OPPONENTS'}))      # no text
    write(tmp_path, 'c/step-0004.json', json.dumps(['NEXT OPPONENTS']))                # not a record
    write(tmp_path, 'c/step-0005.json', record_text(['x'] * 25))                       # without the header
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    panels, hidden = check.corpus_panels()
    assert hidden == 1
    assert sorted(v[1] for v in panels.values()) == [1, 2]
    assert {v[0] for v in panels.values()} == {'runs/a/step-0001.json', 'runs/b/step-0001.json'}
    assert all(len(k.split('\n')) == 23 and all(len(l) <= 19 for l in k.split('\n')) for k in panels)


def test_the_invariants_count_and_refuse_a_panel_that_is_not_drawn_by_the_routine():
    good = '\n'.join(l[:19] for l in rows(SAMPLE)[:23])
    friendly = '\n'.join(l[:19] for l in rows(SAMPLE._replace(label='League match #3', opponent=Opp('Chelsea', 'Ball', 'PREMIER LEAGUE', 9, 'home'), money=-48000, year=1995))[:23])
    counts, bad = check.invariants({good: ['a', 2], friendly: ['b', 1]})
    assert bad == []
    assert counts['panels'] == 2 and counts['records'] == 3
    assert counts['panels with an opponent'] == 2 and 'panels without an opponent' not in counts
    assert counts['panels with a negative sum of money'] == 1
    assert counts['panels of the season 1994'] == 1 and counts['panels of the season 1995'] == 1
    assert counts['panels of a league match'] == 1 and counts['panels of a friendly'] == 1
    assert counts['panels at the venue away'] == 1 and counts['panels at the venue home'] == 1
    assert counts["panels with the opponent's place"] == 1 and counts['panels of a European opponent'] == 1
    assert counts['labels'] == 2 and counts['distinct money groups'] == 2
    lines = good.split('\n')
    lines[8] = '│ SEASON  1994/96 │'
    counts, bad = check.invariants({'\n'.join(lines): ['c', 1]})
    assert counts == {} and bad == [('c', "row 9: drawn '│ SEASON  1994/95 │', screen '│ SEASON  1994/96 │'")]
    broken = '\n'.join(l[:19] for l in rows(SAMPLE._replace(label='Friendly #9'))[:23])
    assert check.invariants({broken: ['d', 1]})[1] == [('d', 'the label is not one 142B makes')]


def test_the_other_labels_are_counted_by_their_family():
    def panel(label, **kw):
        return '\n'.join(l[:19] for l in rows(SAMPLE._replace(label=label, opponent=None, **kw))[:23])
    counts, bad = check.invariants({panel('Eurpn Cup R#1 L#1'): ['a', 1], panel('Euro cups', money=6): ['b', 1], panel('League Cup R#1', money=7): ['c', 1],
                                    panel('FA Cup R#1', money=8): ['d', 1], panel('End of season', money=9): ['e', 1]})
    assert bad == []
    assert counts['panels of a European cup'] == 2 and counts['panels of a cup round'] == 2 and counts['panels of the end of the season'] == 1
    assert counts['panels of a league match'] == 0 and counts['panels of a friendly'] == 0


def test_the_committed_panels_are_all_drawn_by_the_routine():
    panels, hidden = check.corpus_panels()
    counts, bad = check.invariants(panels)
    assert bad == [] and hidden == 0
    assert counts['panels'] == len(panels) == 68 and counts['records'] == 1024
    assert counts['labels'] == 51


# ---------------------------------------------------------------- the facts of a saved game

def save_module():
    s = importlib.util.spec_from_file_location('save', ROOT / 'tools/data/save.py')
    mod = importlib.util.module_from_spec(s)
    s.loader.exec_module(mod)
    return mod


def put(img, offset, value, size=1):
    img[offset:offset + size] = value.to_bytes(size, 'little', signed=value < 0)


def put_name(img, entry, text):
    o = blocks()['[DS:DCCC]'] + 11 * entry
    img[o] = len(text)
    img[o + 1:o + 1 + len(text)] = text.encode('latin1')


def synthetic(week=4, number=1, base=1995, club=7, opp=9, kind=0, venue=1, money=-48000, place=4, opp_place=12, opp_league=1, opp_flag=1, human=1, manager=21, opp_manager=22):
    """A saved game (zero elsewhere): the human manager `human` with the club `club`, the calendar entry of the game week + 1 with the opponent `opp`, the records of both and the names."""
    b = blocks()
    img = bytearray(save_module().SIZE)
    g = b['[DS:D7D2]']
    put(img, g, week)
    put(img, g + 1, number)
    put(img, g + 4, human)
    put(img, g + 3 + 2 * human, manager, 2)
    put(img, b['DS:DCBA'] + human - 1, club)
    put(img, b['DS:DCDA'], base, 2)
    put(img, b['[DS:DCC4]'] + 94 * (human - 1) + 82, money, 4)
    put_name(img, manager, 'Dalglish')
    put_name(img, opp_manager, 'Keegan')
    put_name(img, 23, 'Assist')
    rec = lambda c, o: b['[DS:D7C2]'] + 62 * (c - 1) + o
    put(img, rec(club, 0x36), place)
    put(img, rec(club, 0x37), 0)
    entry = b['[DS:D7CA]'] + 174 * (club - 1) + 3 * week
    img[entry:entry + 3] = bytes([kind, opp, venue | 0x40])
    if opp:
        put(img, rec(opp, 0x28), opp_manager, 2)
        put(img, rec(opp, 0x2A), 23, 2)
        put(img, rec(opp, 0x36), opp_place)
        put(img, rec(opp, 0x37), opp_league)
        put(img, rec(opp, 0x38), 7)
        put(img, rec(opp, 0x3A), opp_flag)
    return check.T225.Image(bytes(img))


NAMES = {'club': {7: 'Rangers', 9: 'Celtic'}, 'league': {0: 'PREMIER LEAGUE', 1: 'DIVISION ONE', 6: 'EUROPEAN'}}


def test_the_facts_are_read_from_the_clubs_the_calendar_and_the_money():
    f = check.facts(synthetic())
    assert f == check.Facts(club=7, manager='Dalglish', money=-48000, place=4, year=1994, week=5, kind=0, opp=9, venue=1, opp_manager='Keegan', opp_league=1, opp_place=12, opp_flag=1)


def test_the_season_year_adds_the_season_number_to_the_base_less_two():
    assert check.facts(synthetic(number=1, base=1995)).year == 1994
    assert check.facts(synthetic(number=2, base=1995)).year == 1995
    assert check.facts(synthetic(number=3, base=2000)).year == 2001


def test_the_second_human_reads_his_own_club_manager_and_money():
    im = synthetic(human=2, club=8, opp=9, money=777, kind=3)
    f = check.facts(im, human=2)
    assert (f.club, f.manager, f.money, f.kind) == (8, 'Dalglish', 777, 3)


def test_the_money_is_a_signed_long_word():
    assert check.facts(synthetic(money=-1)).money == -1
    assert check.facts(synthetic(money=70000)).money == 70000
    assert check.facts(synthetic(money=2 ** 31 - 1)).money == 2 ** 31 - 1


def test_the_readings_of_the_controls_change_what_is_read():
    im = synthetic()
    assert check.facts(im, label_week=0).week == 4 and check.facts(im).week == 5
    assert check.facts(im, entry_week=-1).opp == 0
    assert check.facts(im, place=0x37).place == 0
    assert check.facts(im, opp_manager=0x2A).opp_manager == 'Assist'
    assert check.facts(im, opp_league=0x36).opp_league == 12


def test_a_club_without_an_opponent_reads_none_of_the_opponents_record():
    f = check.facts(synthetic(opp=0, kind=5))
    assert (f.opp, f.opp_manager, f.opp_league, f.opp_place, f.opp_flag) == (0, '', 0, 0, 0)


def test_the_panel_of_the_facts_draws_the_opponent_and_the_label():
    p = check.panel_of(check.facts(synthetic()), NAMES)
    assert p == Panel('Rangers', 'Dalglish', -48000, 4, 1994, 'League match #1', Opp('Celtic', 'Keegan', 'DIVISION ONE', 12, 'home'))


def test_the_opponents_place_is_drawn_only_for_the_leagues_below_five():
    for league, shown in ((0, True), (1, True), (4, True), (5, False), (6, False)):
        p = check.panel_of(check.facts(synthetic(opp_league=league)), {'club': NAMES['club'], 'league': {league: 'L'}})
        assert (p.opponent.place == 12) is shown and (p.opponent.place is None) is not shown


def test_there_is_no_opponent_in_the_game_week_0x3a_or_without_one_in_the_calendar():
    assert check.panel_of(check.facts(synthetic(opp=0, kind=5)), NAMES).opponent is None
    assert check.panel_of(check.facts(synthetic(week=0x39)), NAMES).opponent is None
    assert check.panel_of(check.facts(synthetic(week=0x38)), NAMES).opponent is not None


def test_the_venue_words_are_the_calendars_venue_nibble():
    assert [check.panel_of(check.facts(synthetic(venue=v)), NAMES).opponent.venue for v in (0, 1, 2)] == ['away', 'home', 'neutral']
    assert check.panel_of(check.facts(synthetic(venue=3)), NAMES).opponent.venue == '?'
    assert check.panel_of(check.facts(synthetic(venue=1)), NAMES, venues=('x', 'y', 'z')).opponent.venue == 'y'
    assert check.panel_of(check.facts(synthetic(venue=2)), NAMES, venues=('x', 'y')).opponent.venue == '?'


def test_an_unknown_name_is_drawn_as_a_question_mark():
    p = check.panel_of(check.facts(synthetic()), {'club': {}, 'league': {}})
    assert (p.club, p.opponent.club, p.opponent.league) == ('?', '?', '?')


def test_the_names_the_screen_gives_must_be_the_same_for_the_same_index():
    names = {'club': {}, 'league': {}}
    f = check.facts(synthetic())
    p = check.read('\n'.join(rows(Panel('Rangers', 'Dalglish', -48000, 4, 1994, 'League match #1', Opp('Celtic', 'Keegan', 'DIVISION ONE', 12, 'home')))))
    assert check.learn(names, f, p) == []
    assert names == {'club': {7: 'Rangers', 9: 'Celtic'}, 'league': {1: 'DIVISION ONE'}}
    assert check.learn(names, f, p) == []
    other = p._replace(club='Hearts')
    assert check.learn(names, f, other) == [('club', 7, 'Hearts')]
    nothing = p._replace(opponent=None)
    assert check.learn({'club': {}, 'league': {}}, f, nothing) == []


def test_the_names_must_be_one_to_one():
    assert check.one_to_one({'club': {1: 'a', 2: 'b'}, 'league': {}})
    assert not check.one_to_one({'club': {1: 'a', 2: 'a'}, 'league': {}})
    assert not check.one_to_one({'club': {1: 'a'}, 'league': {0: 'b', 1: 'b'}})
    assert check.one_to_one({'club': {1: 'a'}, 'league': {1: 'a'}})


def panel_text(p):
    return '\n'.join(l[:19] for l in rows(p)[:23])


class Sts(list):
    pass


def test_a_saved_game_is_explained_when_its_panel_is_the_committed_one_that_shows_its_money():
    im = synthetic()
    p = Panel('Rangers', 'Dalglish', -48000, 4, 1994, 'League match #1', Opp('Celtic', 'Keegan', 'DIVISION ONE', 12, 'home'))
    panels = {panel_text(p): ['x', 1]}
    sts = [('s', im, 'sha')]
    assert check.explained(sts, panels) == ([('s', True)], [])
    changed = {panel_text(p._replace(place=5)): ['x', 1]}
    assert check.explained(sts, changed) == ([('s', False)], [])
    elsewhere = {panel_text(p._replace(money=1)): ['x', 1]}
    assert check.explained(sts, elsewhere) == ([('s', False)], [])
    twice = {panel_text(p): ['x', 1], panel_text(p._replace(place=5)): ['y', 1]}
    assert check.explained(sts, twice) == ([('s', False)], [])
    assert check.explained(sts, panels, place=0x37)[0] == [('s', False)]
    assert check.explained(sts, panels, venues=check.CONTROL_VENUES)[0] == [('s', False)]
    assert check.explained(sts, panels, label_week=0)[0] == [('s', False)]


def test_two_saved_games_that_give_one_club_two_names_are_a_conflict():
    p = Panel('Rangers', 'Dalglish', -48000, 4, 1994, 'League match #1', Opp('Celtic', 'Keegan', 'DIVISION ONE', 12, 'home'))
    q = p._replace(club='Hearts', money=5)
    panels = {panel_text(p): ['x', 1], panel_text(q): ['y', 1]}
    sts = [('s', synthetic(), 'a'), ('t', synthetic(money=5), 'b')]
    out, conflicts = check.explained(sts, panels)
    assert conflicts == [('club', 7, 'Hearts')]
    assert out == [('s', True), ('t', False)]                       # the second drawing has the name the first gave
    r = p._replace(money=5)                                                          # the same names for the club 7 and the opponent 10 as the club 9 has: two indexes, one name
    out, conflicts = check.explained([('s', synthetic(), 'a'), ('t', synthetic(money=5, opp=10), 'b')], {panel_text(p): ['x', 1], panel_text(r): ['y', 1]})
    assert conflicts == [('names', 'not one to one', '')]


def test_the_calendar_survey_counts_matches_labels_and_the_numbering_of_the_league():
    im = synthetic()
    b = blocks()
    img = bytearray(im.img)
    for k, week in enumerate((5, 6, 7, 9)):
        e = b['[DS:D7CA]'] + 174 * 6 + 3 * (week - 1)
        img[e:e + 3] = bytes([0, 9, 1])
    sts = [('s', check.T225.Image(bytes(img)), 'x')]
    counts, found = check.calendar_survey(sts)
    assert counts['clubs with league matches'] == 1 and counts['clubs whose league matches are numbered #1, #2 ...'] == 1
    assert counts['matches'] == 4 and counts['matches with a venue of the three'] == 4 and counts['neutral matches'] == 0
    assert {'League match #1', 'League match #2', 'League match #3', 'League match #4'} <= found
    img[b['[DS:D7CA]'] + 174 * 6 + 3 * 6 + 1] = 0                      # one league match missing: the others are not numbered from #1
    counts, _ = check.calendar_survey([('s', check.T225.Image(bytes(img)), 'x')])
    assert counts['clubs whose league matches are numbered #1, #2 ...'] == 0 and counts['clubs with league matches'] == 1


def test_the_neutral_matches_of_a_calendar_are_counted_by_their_label():
    im = synthetic()
    b = blocks()
    img = bytearray(im.img)
    for week, kind in ((25, 3), (31, 3), (51, 4)):                         # the game weeks of a League Cup quarter-final and semi-final and of the FA Cup final
        e = b['[DS:D7CA]'] + 174 * 6 + 3 * (week - 1)
        img[e:e + 3] = bytes([kind, 9, 2])
    counts, _ = check.calendar_survey([('s', check.T225.Image(bytes(img)), 'x')])
    assert counts['neutral matches'] == 3 and counts['neutral matches of a semi-final or a final'] == 2


def test_without_saves_there_are_no_state_counts(monkeypatch):
    monkeypatch.setattr(check, 'states', lambda: [])
    assert check.state_counts({}) == ({}, [])


def test_the_state_counts_refuse_a_control_that_is_not_refused_and_a_panel_that_is_not_drawn(monkeypatch):
    im = synthetic()
    p = Panel('Rangers', 'Dalglish', -48000, 4, 1994, 'League match #1', Opp('Celtic', 'Keegan', 'DIVISION ONE', 12, 'home'))
    panels = {panel_text(p): ['x', 1]}
    monkeypatch.setattr(check, 'states', lambda: [('s', im, 'a')])
    counts, bad = check.state_counts(panels)
    assert counts['saved games'] == counts['saved games drawn as the committed panel'] == 1
    assert counts['saved games with an opponent'] == 1 and counts['saved games whose opponent has the byte +0x3A set'] == 1
    assert counts['saved games with a European opponent'] == 0
    assert bad == []                                      # the calendars of the synthetic game make the label; every control draws something else
    for key in check.CONTROLS:
        assert counts[f'saved games drawn as the committed panel with {key}'] == 0
    assert counts['saved games drawn as the committed panel with home and away exchanged'] == 0
    other = {panel_text(p._replace(place=9)): ['x', 1]}
    assert 's: not the committed panel' in check.state_counts(other)[1]


def test_a_control_that_draws_the_same_panel_is_not_refused(monkeypatch):
    im = synthetic(opp=0, kind=5, week=26)                # no opponent: only the place, the week of the calendar entry could change the panel
    p = Panel('Rangers', 'Dalglish', -48000, 4, 1994, 'Euro cups', None)
    monkeypatch.setattr(check, 'states', lambda: [('s', im, 'a')])
    counts, bad = check.state_counts({panel_text(p): ['x', 1]})
    assert counts['saved games drawn as the committed panel'] == 1
    assert sorted(bad) == sorted(['control not refused: the label of the game week itself', "control not refused: the opponent's league at +0x38", 'control not refused: the assistant of the opponent instead of the manager', 'control not refused: the venues'])
    assert 'control not refused: the venues' in bad and 'control not refused: the place at +0x35' not in bad and 'control not refused: the opponent of the week before' not in bad


def test_a_committed_label_that_no_calendar_makes_is_refused(monkeypatch):
    im = synthetic()
    p = Panel('Rangers', 'Dalglish', -48000, 4, 1994, 'League match #1', Opp('Celtic', 'Keegan', 'DIVISION ONE', 12, 'home'))
    q = p._replace(money=77, label='Euro cups', opponent=None)
    monkeypatch.setattr(check, 'states', lambda: [('s', im, 'a')])
    counts, bad = check.state_counts({panel_text(p): ['x', 1], panel_text(q): ['y', 1]})
    assert 'a committed label no calendar makes: Euro cups' in bad
    assert counts['committed labels the calendars make'] == 1


@pytest.mark.skipif(not HAVE_SAVES, reason='no saves under .cache (rule 14)')
def test_the_saves_draw_the_committed_panels():
    panels, _ = check.corpus_panels()
    counts, bad = check.state_counts(panels)
    assert bad == []
    assert counts == json.loads(REC.read_text())['states']
    assert counts['saved games'] == counts['saved games drawn as the committed panel'] == 12
    assert counts['saved games with an opponent'] == 8 and counts['saved games without an opponent'] == 4 and counts['saved games with a European opponent'] == 3
    assert counts['calendars: clubs whose league matches are numbered #1, #2 ...'] == counts['calendars: clubs with league matches'] == 960
    assert counts['calendars: neutral matches'] == counts['calendars: neutral matches of a semi-final or a final'] == 62
    assert counts['committed labels the calendars make'] == 51


def test_the_record_agrees_with_the_corpus():
    rec = json.loads(REC.read_text())
    panels, hidden = check.corpus_panels()
    counts, bad = check.invariants(panels)
    counts['records with a dialog over the panel'] = hidden
    assert bad == [] and rec['counts'] == counts and rec['task'] == 'T227'
    assert rec['counts']['panels'] == 68 and rec['counts']['records'] == 1024 and rec['counts']['labels'] == 51
    assert rec['counts']['panels with an opponent'] + rec['counts']['panels without an opponent'] == 68
    assert rec['states']['saved games'] == 12


def test_the_record_is_never_overwritten(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(sys, 'argv', ['check.py', '--record'])
    with pytest.raises(SystemExit) as e:
        check.main()
    assert 'records are immutable' in str(e.value) or REC.exists() is False


def test_the_constants_of_the_screen():
    assert (check.ROWS, check.COLS, check.WIDTH, check.PANEL_ROWS, check.FIELD, check.NAME, check.MONEY_MAX) == (25, 80, 19, 23, 15, 10, 14)
    assert (check.WEEKS, check.LAST_WEEK, check.PLACE_LEAGUES, check.EURO_SPLIT, check.LABEL_MAX, check.FLAG) == (59, 58, 5, 0x16, 20, 0x3A)
    assert check.NEUTRAL_ENDS == ('SF', 'Final')


def test_the_controls_are_the_five_changed_readings_and_the_venues():
    assert check.CONTROLS == {
        'the label of the game week itself': dict(label_week=0),
        'the opponent of the week before': dict(entry_week=-1),
        'the place at +0x35': dict(place=0x35),
        'the opponent\'s league at +0x38': dict(opp_league=0x38),
        'the assistant of the opponent instead of the manager': dict(opp_manager=0x2A)}
    assert check.CONTROL_VENUES == ('home', 'away', 'neutral')


def test_a_european_round_of_the_class_5_after_the_week_0x16_is_not_the_tables(monkeypatch):
    patched = dict(check.DS)
    patched[check.CLASS_BASE + 0x17] = 5                       # a class-5 week just after the split: 1334's round, which has none for this week
    monkeypatch.setattr(check, 'DS', patched)
    assert check.competition(0x17, 7) == 'Cup Win.'
    patched[check.CLASS_BASE + 0x16] = 4
    patched[check.CLASS_BASE + 0x15] = 5                       # a class-5 week up to the split: the table's round
    assert check.competition(0x15, 7) == 'Cup Win. ' + check.pstr(check.ROUND_BASE + 8 * 0x15)


def test_the_last_week_has_no_label_beyond_the_tables():
    assert len(check.labels()) == 86
    assert check.competition(check.WEEKS - 1, 10) == 'End of season'


def test_the_reading_takes_the_widest_cells_the_routine_can_draw():
    p = Panel('Slo. Bratislava', 'Abcdefghij', -2 ** 31, 255, 9999, 'Eurpn Cup R#1 L#1', Opp('Slo. Bratislava', 'Klmnopqrst', 'ABCDEFGHIJKLMNO', 255, 'neutral'))
    assert len(check.grouped(p.money)) == check.MONEY_MAX
    assert check.read('\n'.join(rows(p))) == p


def test_the_reading_ignores_the_cells_around_each_field():
    text = rows(SAMPLE._replace(opponent=SAMPLE.opponent._replace(place=5)))
    want = check.read('\n'.join(text))
    around = ((3, 2), (3, 18), (5, 2), (5, 13), (7, 2), (7, 17), (8, 14), (8, 18), (9, 10), (9, 18), (21, 1), (21, 19), (13, 2), (13, 18), (15, 2), (15, 13),
              (17, 2), (17, 18), (18, 14), (18, 18), (22, 10), (22, 18))                     # the cell before and the cell after each field the reading takes
    for row, col in around:
        lines = list(text)
        lines[row - 1] = lines[row - 1].ljust(19)[:col - 1] + 'X' + lines[row - 1].ljust(19)[col:]
        assert check.read('\n'.join(lines)) == want, (row, col)


def test_the_corpus_cuts_the_rows_at_the_box(monkeypatch, tmp_path):
    lines = [l.ljust(25) for l in rows(SAMPLE)]
    lines[3] = lines[3][:18] + 'XY' + lines[3][20:]                             # the cells 19 and 20 of a row
    write(tmp_path, 'a/step-0001.json', record_text(lines))
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    (key, _), = check.corpus_panels()[0].items()
    assert key.split('\n')[3] == lines[3][:18] + 'X' and len(key.split('\n')) == 23


def test_a_panel_with_no_money_is_not_negative():
    zero = '\n'.join(l[:19] for l in rows(SAMPLE._replace(money=0))[:23])
    minus = '\n'.join(l[:19] for l in rows(SAMPLE._replace(money=-1))[:23])
    assert check.invariants({zero: ['a', 1]})[0]['panels with a negative sum of money'] == 0
    assert check.invariants({minus: ['a', 1]})[0]['panels with a negative sum of money'] == 1


def test_a_name_word_has_two_bytes():
    f = check.facts(synthetic(manager=300, opp_manager=301))
    assert (f.manager, f.opp_manager) == ('Dalglish', 'Keegan')


def test_the_distinct_saved_games_are_the_distinct_files(monkeypatch, tmp_path):
    seq = list(check.T225.SEQ)
    base = synthetic().img
    other = bytearray(base)
    other[0] ^= 1
    for name, content in ((seq[0], base), (seq[1], bytes(other)), (check.EXTRA[0], base), (check.EXTRA[1], bytes(other)), ('unlisted', bytes(other))):
        d = tmp_path / '.cache' / 'saves' / name
        d.mkdir(parents=True)
        (d / 'SAVE1.1-0').write_bytes(content)
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    got = check.states()
    assert [n for n, _, _ in got] == [seq[0], seq[1]] and len({s for _, _, s in got}) == 2


def test_the_calendar_survey_refuses_a_venue_outside_the_three_and_a_neutral_ground_outside_the_finals(monkeypatch):
    im = synthetic()
    b = blocks()
    img = bytearray(im.img)
    e = b['[DS:D7CA]'] + 174 * 6 + 3 * 5
    img[e:e + 3] = bytes([0, 9, 3])                                      # the venue nibble 3
    e = b['[DS:D7CA]'] + 174 * 6 + 3 * 24
    img[e:e + 3] = bytes([3, 9, 2])                                      # a quarter-final on a neutral ground
    counts, _ = check.calendar_survey([('s', check.T225.Image(bytes(img)), 'x')])
    assert counts['matches'] == 3 and counts['matches with a venue of the three'] == 2 and counts['neutral matches'] == 1
    assert counts['neutral matches of a semi-final or a final'] == 0
    e = b['[DS:D7CA]'] + 174 * 6 + 3 * 30
    img[e:e + 3] = bytes([3, 9, 3])                                      # a semi-final on a ground of the nibble 3
    counts, _ = check.calendar_survey([('s', check.T225.Image(bytes(img)), 'x')])
    assert counts['neutral matches'] == 1 and counts['neutral matches of a semi-final or a final'] == 0
    img[e:e + 3] = bytes([3, 9, 2])
    counts, _ = check.calendar_survey([('s', check.T225.Image(bytes(img)), 'x')])
    assert counts['neutral matches'] == 2 and counts['neutral matches of a semi-final or a final'] == 1
    panels = {panel_text(Panel('Rangers', 'Dalglish', -48000, 4, 1994, 'League match #1', Opp('Celtic', 'Keegan', 'DIVISION ONE', 12, 'home'))): ['x', 1]}
    monkeypatch.setattr(check, 'states', lambda: [('s', check.T225.Image(bytes(img)), 'a')])
    bad = check.state_counts(panels)[1]
    assert bad.count('a match without one of the three venues') == 1 and bad.count('a neutral ground outside the semi-finals and the finals') == 1
    monkeypatch.setattr(check, 'states', lambda: [('s', im, 'a')])
    assert 'a match without one of the three venues' not in check.state_counts(panels)[1]
    assert 'a neutral ground outside the semi-finals and the finals' not in check.state_counts(panels)[1]


def test_a_european_opponent_is_one_of_the_league_5_and_above_and_the_flag_is_read(monkeypatch):
    p = Panel('Rangers', 'Dalglish', -48000, 4, 1994, 'League match #1', Opp('Celtic', 'Keegan', 'EUROPEAN', None, 'home'))
    panels = {panel_text(p): ['x', 1]}
    for league, european in ((4, 0), (5, 1), (6, 1)):
        monkeypatch.setattr(check, 'states', lambda league=league: [('s', synthetic(opp_league=league), 'a')])
        assert check.state_counts(panels)[0]['saved games with a European opponent'] == european
    monkeypatch.setattr(check, 'states', lambda: [('s', synthetic(opp_flag=0), 'a')])
    assert check.state_counts(panels)[0]['saved games whose opponent has the byte +0x3A set'] == 0
    monkeypatch.setattr(check, 'states', lambda: [('s', synthetic(opp=0, kind=5), 'a')])
    assert check.state_counts(panels)[0]['saved games whose opponent has the byte +0x3A set'] == 0
