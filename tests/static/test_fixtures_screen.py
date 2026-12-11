"""T231 (F228): the fixtures of a game week: the cited listing, the stored screens, the drawing, the reading of a screen, the list 421A, the paging, the saved games' survey and the record."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t231_check", ROOT / "runs/T231/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T231/screen-r0001.json'
HAVE_SAVES = (ROOT / '.cache/saves/new-season/SAVE1.1-0').exists()
Match, Row, Screen = check.Match, check.Row, check.Screen
LEAGUE, FRIENDLY = check.T227.competition(12, 0), check.T227.competition(12, 1)
SAMPLE = Screen(12, 17, (Row(True, Match('Arsenal', 'Chelsea', None, ()), LEAGUE), Row(False, Match('Leeds', 'Derby', (2, 1), ('home',)), LEAGUE)))


def text_of(s):
    return '\n'.join(check.draw(s))


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 471


def test_a_changed_cited_text_is_refused(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    assert check.listing_errors() == [f'{f} {a}: {t} x']
    monkeypatch.setattr(check, 'CITED', [(f, '0000', t)])
    assert len(check.listing_errors()) == 1


def test_the_string_is_the_listings_text_and_a_changed_one_is_refused(monkeypatch):
    assert check.string_errors() == []
    f, a, t = check.STRINGS[0]
    assert (f, a, t) == ('seg_1B55_07.asm', '42D5', '\xfb')
    monkeypatch.setattr(check, 'STRINGS', [(f, a, 'x')])
    assert len(check.string_errors()) == 1
    monkeypatch.setattr(check, 'STRINGS', [(f, '0000', t)])
    assert len(check.string_errors()) == 1
    f, a, t = 'seg_1B55_05.asm', '2EF8', '\x02'          # a string of one letter is listed as bytes
    monkeypatch.setattr(check, 'STRINGS', [(f, a, t)])
    assert check.string_errors() == []


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert len(check.TABLE_SHAS) == 5
    base = dict(check.DS)
    for (a, n) in check.TABLE_SHAS:
        for off in (0, n - 1):
            patched = dict(base)
            patched[a + off] ^= 1
            monkeypatch.setattr(check, 'DS', patched)
            assert check.table_errors() == [f'DS:{a:X}']


def test_the_constants_of_the_routine():
    assert (check.LAST_WEEK, check.HEADER, check.FIRST_ROW, check.PAGE) == (57, (2, 24), 6, 16)
    assert (check.NUMBER_COL, check.TICK_COL, check.MATCH_COL, check.LABEL_COL) == (17, 19, 39, 62)
    assert (check.NUMBER_CELLS, check.LABEL_CELLS, check.TICK) == ((16, 17), (62, 79), '√')
    assert (check.CLUB_RECORD, check.DONE_AT, check.ENTRY_BASE, check.ENTRY_SIZE) == (62, 0x3A, 3, 174)
    assert (check.UNSORTED, check.BLOCKS, check.BLOCK) == ((0,), (1, 9, 17, 25, 33), 8)
    assert (check.SCREEN_ROWS, check.SCREEN_COLS) == (25, 80)
    assert [check.DS[0x1327 + k] for k in range(6)] == [0, 1, 9, 17, 25, 33]


def test_the_week_classes_pick_the_sorted_list():
    assert [check.is_sorted_week(w) for w in range(1, 6)] == [check.class_of(w) == 0 for w in range(1, 6)]
    assert check.class_of(2) == 1 and check.class_of(57) == 5
    assert not check.is_sorted_week(2) and not check.is_sorted_week(57)
    assert any(check.is_sorted_week(w) for w in range(1, 58))
    assert len(check.LABELS) == 84 and {'League match', 'Friendly', 'Cup Win. Final L#2'} <= check.LABELS and 'Testimonial' not in check.LABELS
    assert check.T227.competition(12, 9) == 'Testimonial'


# ---------------------------------------------------------------- the screen

def test_the_drawing_has_the_frame_the_week_and_the_rows():
    lines = check.draw(SAMPLE)
    assert len(lines) == 25 and {len(l) for l in lines} == {80}
    assert lines[1].startswith('│ FIXTURES FOR GAME # 12 │')
    assert '│17│√│' in lines[5] and '│18│ │' in lines[6]
    assert lines[5][61:61 + len(LEAGUE)] == LEAGUE and lines[6][61:61 + len(LEAGUE)] == LEAGUE
    assert '--------Arsenal   v   Chelsea--------' in lines[5] and 'Leeds√ 2v1  Derby' in lines[6]
    assert '◄┘-watch' in lines[22]
    assert lines[1][20:24] == '# 12'
    assert check.draw(SAMPLE._replace(week=5))[1].startswith('│ FIXTURES FOR GAME #  5 │')
    assert check.draw(SAMPLE._replace(week=57))[1].startswith('│ FIXTURES FOR GAME # 57 │')


def test_the_drawing_is_read_back_to_its_values():
    assert check.read(text_of(SAMPLE)) == SAMPLE
    rows = tuple(Row(k % 3 == 0, Match(f'Home{k}', f'Away{k}', None, ()), FRIENDLY) for k in range(16))
    full = Screen(57, 50, rows)
    assert check.read(text_of(full)) == full
    assert check.read(text_of(Screen(9, 1, rows[:1]))) == Screen(9, 1, rows[:1])
    lines = check.draw(SAMPLE)
    lines[1] = lines[1][:21] + '9' + lines[1][22:]
    assert check.read('\n'.join(lines)).week == 912


def test_a_screen_without_rows_reads_no_first_row():
    s = check.read(text_of(Screen(7, 1, ())))
    assert s.week == 7 and s.first is None and s.rows == ()


def test_the_reading_stops_at_the_first_row_without_a_number():
    lines = check.draw(SAMPLE)
    lines[6] = lines[6][:15] + '  ' + lines[6][17:]
    s = check.read('\n'.join(lines))
    assert len(s.rows) == 1


def test_the_page_is_16_rows():
    rows = tuple(Row(False, Match(f'H{k}', f'A{k}', None, ()), LEAGUE) for k in range(16))
    assert len(check.read(text_of(Screen(2, 1, rows))).rows) == 16
    assert [r[15:17].strip() for r in check.draw(Screen(2, 1, rows))[5:21]] == [str(k) for k in range(1, 17)]


def test_the_tick_cell_and_the_neighbours():
    lines = check.draw(SAMPLE)
    row = lines[5]
    assert row[18] == '√' and lines[6][18] == ' '
    swapped = [l for l in lines]
    swapped[6] = lines[6][:18] + '√' + lines[6][19:]
    assert check.read('\n'.join(swapped)).rows[1].done is True
    for col in (17, 19):          # a tick in the neighbouring cells is not the tick of the row
        other = list(lines)
        other[6] = lines[6][:col] + '√' + lines[6][col + 1:]
        assert check.read('\n'.join(other)).rows[1].done is False


def test_the_number_cells_and_the_label_cells():
    lines = check.draw(SAMPLE)
    assert check.number('12') == 12 and check.number('1 ') is None and check.number('') is None
    other = list(lines)
    other[5] = lines[5][:60] + '9' + lines[5][61:]
    assert check.read('\n'.join(other)).rows[0].label == LEAGUE
    cut = list(lines)
    cut[5] = lines[5][:79] + 'x'
    assert check.read('\n'.join(cut)).rows[0].label == LEAGUE
    cut[5] = lines[5][:78] + 'x' + lines[5][79:]
    assert check.read('\n'.join(cut)).rows[0].label == LEAGUE + ' ' * 5 + 'x'
    longest = max(check.LABELS, key=len)
    assert len(longest) == 18 == check.LABEL_CELLS[1] - check.LABEL_CELLS[0] + 1
    assert check.read(text_of(Screen(12, 1, (Row(False, Match('A', 'B', None, ()), longest),)))).rows[0].label == longest


def test_a_screen_is_compared_with_its_drawing():
    text = text_of(SAMPLE)
    assert check.differences(text) == [] and check.explain(text) == []
    lines = text.split('\n')
    lines[10] = lines[10][:30] + 'X' + lines[10][31:]
    d = check.differences('\n'.join(lines))
    assert [r for r, *_ in d] == [11] and 'row 11' in check.explain('\n'.join(lines))[0]
    assert check.differences('\n'.join(check.draw(Screen(3, 1, ())))) == [(0, 'a value', 'unreadable')]
    lines = text.split('\n')
    lines[5] = lines[5][:38] + ' ' * 40 + lines[5][78:]
    assert check.differences('\n'.join(lines)) == [(0, 'a value', 'unreadable')]
    lines = text.split('\n')
    lines[1] = lines[1].replace('12', 'xx')
    assert check.differences('\n'.join(lines)) == [(0, 'a value', 'unreadable')]


def test_the_rules_of_a_screens_values():
    assert check.screen_rules(SAMPLE) == []
    assert check.screen_rules(SAMPLE._replace(week=58)) == ['the week'] and check.screen_rules(SAMPLE._replace(week=57)) == []
    assert check.screen_rules(SAMPLE._replace(week=-1)) == ['the week'] and check.screen_rules(SAMPLE._replace(week=0)) == []
    assert check.screen_rules(SAMPLE._replace(first=0)) == ['the first row'] and check.screen_rules(SAMPLE._replace(first=1)) == []
    assert check.screen_rules(SAMPLE._replace(rows=())) == ['the rows']
    sixteen = SAMPLE.rows[:1] * 16
    assert check.screen_rules(SAMPLE._replace(rows=sixteen)) == [] and check.screen_rules(SAMPLE._replace(rows=sixteen + sixteen[:1])) == ['the rows']
    assert check.screen_rules(SAMPLE._replace(rows=(Row(False, Match('A', 'A', None, ()), LEAGUE),))) == ['a club against itself']
    assert check.screen_rules(SAMPLE._replace(rows=(Row(False, Match('A', 'B', None, ()), 'Nonsense'),))) == ['the label']
    assert check.screen_rules(SAMPLE._replace(rows=(Row(False, Match('A', 'B', None, ()), 'x'),))) == ['the label']


def test_the_entry_of_a_match_for_the_match_line():
    assert check.entry_of(Match('A', 'B', (1, 0), ('home',))) == dict(home='A', away='B', goals=(1, 0), ticks=['home'], leg1=None, leg2=None)


# ---------------------------------------------------------------- the corpus

def test_the_corpus_counts_the_committed_screens_and_their_rules():
    screens = check.corpus_screens()
    assert len(screens) == 3 and sum(n for _, n in screens.values()) == 7
    counts, bad = check.invariants(screens)
    assert bad == []
    assert counts == {'distinct rows': 18, 'labels': 2, 'records': 7, 'rows': 33, 'rows with a score': 0, 'rows with a tick': 1, 'screens': 3, 'screens from the second row': 1, 'weeks': 2}
    assert {check.read(t).week for t in screens} == {2, 57}
    assert sorted((check.read(t).week, check.read(t).first) for t in screens) == [(2, 1), (2, 2), (57, 1)]


def write_step(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'text': '\n'.join(lines)}))


def test_the_corpus_takes_only_the_fixtures_screens(tmp_path, monkeypatch):
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    good = check.draw(SAMPLE)
    write_step(tmp_path / 'runs/A/step-0001.json', good)
    write_step(tmp_path / 'runs/B/step-0001.json', good)
    write_step(tmp_path / 'runs/B/step-0002.json', [l.replace('FIXTURES', 'FIXTURAS') for l in good])
    write_step(tmp_path / 'runs/C/step-0001.json', good[:24])
    write_step(tmp_path / 'runs/C/step-0002.json', ['x'] + ['x FIXTURES FOR GAME # 12'] + ['x'] * 23)
    (tmp_path / 'runs/D').mkdir()
    (tmp_path / 'runs/D/step-0001.json').write_text(json.dumps(['FIXTURES FOR GAME']))
    (tmp_path / 'runs/D/step-0002.json').write_text(json.dumps({'text': 'FIXTURES FOR GAME', 'x': 1}))
    (tmp_path / 'runs/D/step-0003.json').write_text(json.dumps({'nothing': 'FIXTURES FOR GAME'}))
    found = check.corpus_screens()
    assert list(found.values()) == [['runs/A/step-0001.json', 2]]
    assert list(found) == ['\n'.join(l.rstrip() for l in good)]


def test_the_invariants_refuse_a_screen_the_routine_does_not_draw_and_two_screens_that_disagree():
    good = text_of(SAMPLE)
    bad_text = good.replace('GAME #', 'GAMA #')
    counts, bad = check.invariants({good: ['a', 1], bad_text: ['b', 1]})
    assert counts == {} and bad == [('b', check.explain(bad_text)[0])] and 'row 2' in bad[0][1]
    other = SAMPLE._replace(rows=(SAMPLE.rows[0]._replace(label=FRIENDLY), SAMPLE.rows[1]))
    counts, bad = check.invariants({good: ['a', 1], text_of(other): ['b', 1]})
    assert bad == [('b', 'the rows of two screens of the week disagree')]
    ruled = SAMPLE._replace(week=58)
    counts, bad = check.invariants({text_of(ruled): ['c', 1]})
    assert bad and bad[0][0] == 'c'
    counts, bad = check.invariants({good: ['a', 2]})
    assert bad == [] and counts['records'] == 2 and counts['rows with a tick'] == 1 and counts['rows with a score'] == 1 and counts['screens from the second row'] == 1
    assert counts['labels'] == 1 and counts['distinct rows'] == 2 and counts['weeks'] == 1 and counts['rows'] == 2 and counts['screens'] == 1


# ---------------------------------------------------------------- the list 421A

def blank_image():
    save = importlib.util.spec_from_file_location('save', ROOT / 'tools/data/save.py')
    mod = importlib.util.module_from_spec(save)
    save.loader.exec_module(mod)
    return bytearray(mod.SIZE)


def entry(img, club, week, kind, opp, status, shift=1):
    b = check.blocks()
    o = b['[DS:D7CA]'] + 174 * (club - 1) + 3 * (week - shift)
    img[o:o + 3] = bytes([kind, opp, status])


def order(img, clubs):
    b = check.blocks()
    for i, c in enumerate(clubs):
        img[b['DS:D7D6'] + i] = c


def synthetic():
    """Week 2: 3 v 4 (home 3), 2 v 1 (neutral), 6 has the opponent 5 but no venue; the order is 3 4 2 1 6 5 (the club list DS:D7D6 has 176 slots)."""
    img = blank_image()
    order(img, [3, 4, 2, 1, 6, 5])
    entry(img, 3, 2, 1, 4, 0x01)
    entry(img, 4, 2, 1, 3, 0x00)
    entry(img, 2, 2, 3, 1, 0x22)
    entry(img, 1, 2, 3, 2, 0x22)
    entry(img, 6, 2, 2, 5, 0x00)
    entry(img, 5, 2, 2, 6, 0x00)
    return img


def test_the_calendar_entry_of_a_week():
    img = synthetic()
    assert check.calendar(img, 3, 2) == (1, 4, 1) and check.calendar(img, 2, 2) == (3, 1, 0x22)
    assert check.calendar(img, 3, 3) == (0, 0, 0) and check.calendar(img, 3, 1) == (0, 0, 0)
    assert check.calendar(img, 3, 1, shift=0) == (1, 4, 1) and check.calendar(img, 4, 2) == (1, 3, 0)
    img2 = blank_image()
    entry(img2, 176, 57, 7, 9, 0x21)
    assert check.calendar(img2, 176, 57) == (7, 9, 0x21)


def test_the_list_is_the_home_clubs_in_the_order_with_an_opponent_and_a_venue():
    img = synthetic()
    assert check.fixtures(img, 2) == [(3, 4, 1, 1), (2, 1, 3, 0x22)]
    assert check.fixtures(img, 1) == [] and check.fixtures(img, 3) == []
    assert check.fixtures(img, 2, paired=False) == [(3, 4, 1, 1), (2, 1, 3, 0x22), (1, 2, 3, 0x22)]
    assert check.fixtures(img, 2, venue=False) == [(3, 4, 1, 1), (2, 1, 3, 0x22), (6, 5, 2, 0)]
    assert check.fixtures(img, 2, shift=0) == [] and check.fixtures(img, 1, shift=0) == [(3, 4, 1, 1), (2, 1, 3, 0x22)]
    assert check.fixtures(img, 2, by_number=True) == [(1, 2, 3, 0x22), (3, 4, 1, 1)]
    order(img, [1, 2, 3, 4, 5, 6])
    assert check.fixtures(img, 2) == [(1, 2, 3, 0x22), (3, 4, 1, 1)]


def test_the_clubs_by_number_are_the_clubs_1_to_176_only():
    img = blank_image()
    base = check.blocks()['[DS:D7CA]']
    entry(img, 176, 2, 1, 9, 0x01)
    entry(img, 9, 2, 1, 176, 0x00)
    img[base - 174 + 3:base - 174 + 6] = bytes([1, 5, 1])          # the entry of a club 0 (the bytes before the block)
    img[base + 174 * 176 + 3:base + 174 * 176 + 6] = bytes([1, 6, 1])      # the entry of a club 177 (the bytes after it)
    assert check.fixtures(img, 2, by_number=True) == [(176, 9, 1, 1)]
    entry(img, 1, 2, 1, 2, 0x01)
    assert check.fixtures(img, 2, by_number=True) == [(1, 2, 1, 1), (176, 9, 1, 1)]


def test_a_club_with_an_opponent_in_the_first_slot_keeps_its_place():
    img = synthetic()
    order(img, [4, 3, 2, 1, 6, 5])
    assert check.fixtures(img, 2) == [(3, 4, 1, 1), (2, 1, 3, 0x22)]
    entry(img, 4, 2, 1, 3, 0x01)
    assert check.fixtures(img, 2) == [(4, 3, 1, 1), (2, 1, 3, 0x22)]


def test_the_list_obeys_the_rules_or_is_refused():
    img = synthetic()
    assert check.list_errors(img, 2) == []
    entry(img, 4, 2, 1, 9, 0x00)
    assert check.list_errors(img, 2) == ['the opponent does not face the club']
    img = synthetic()
    entry(img, 4, 2, 1, 3, 0x01)
    assert check.list_errors(img, 2) == ['the venues']
    img = synthetic()
    entry(img, 3, 2, 1, 4, 0x02)
    assert check.list_errors(img, 2) == ['the venues']
    img = synthetic()
    entry(img, 3, 2, 12, 4, 0x01)
    assert check.list_errors(img, 2) == ['the label']
    img = synthetic()
    entry(img, 2, 2, 3, 1, 0x01)
    entry(img, 1, 2, 3, 2, 0x01)
    assert check.list_errors(img, 2) == ['the venues']
    entry(img, 2, 2, 3, 1, 0x22)
    entry(img, 1, 2, 3, 2, 0x22)
    order(img, [3, 4, 2, 1, 2, 5])
    assert check.list_errors(img, 2) == []


def test_a_sorted_week_holds_five_blocks_of_eight(monkeypatch):
    img = blank_image()
    clubs = list(range(1, 81))
    order(img, clubs)
    for k in range(40):
        entry(img, clubs[2 * k], 1, 0, clubs[2 * k + 1], 0x01)
        entry(img, clubs[2 * k + 1], 1, 0, clubs[2 * k], 0x00)
    monkeypatch.setattr(check, 'class_of', lambda w: 0)
    assert len(check.fixtures(img, 1)) == 40 and check.list_errors(img, 1) == []
    entry(img, clubs[0], 1, 0, 0, 0)
    entry(img, clubs[1], 1, 0, 0, 0)
    assert check.list_errors(img, 1) == ['the sorted list is not five blocks of eight']
    monkeypatch.setattr(check, 'class_of', lambda w: 1)
    assert check.list_errors(img, 1) == []
    monkeypatch.setattr(check, 'class_of', lambda w: 0)
    assert check.list_errors(blank_image(), 1) == []


# ---------------------------------------------------------------- the paging

def test_the_window_is_reached_by_the_keys():
    assert not check.reachable(40, 0) and check.reachable(40, 1) and check.reachable(40, 17) and check.reachable(40, 25) and check.reachable(40, 2)
    assert not check.reachable(10, 2) and check.reachable(10, 1)
    assert check.reachable(88, 73) and not check.reachable(88, 90)
    assert check.reachable(1, 1) and not check.reachable(1, 2)
    assert check.reachable(20, 5, page=16) and not check.reachable(20, 6, page=16)


def test_a_screen_shows_the_window_of_a_list():
    items = [(k, k + 100, 0, 0x01) for k in range(1, 21)]
    label = check.T227.competition(2, 0)
    rows = tuple(Row(False, Match('A', 'B', None, ()), label) for _ in range(16))
    assert check.shows(Screen(2, 1, rows), items, 2)
    assert not check.shows(Screen(3, 1, rows), items, 2)
    assert not check.shows(Screen(2, 1, rows[:15]), items, 2) and not check.shows(Screen(2, 1, rows + rows[:1]), items, 2)
    assert check.shows(Screen(2, 17, rows[:4]), items, 2) and not check.shows(Screen(2, 17, rows[:5]), items, 2)
    assert check.shows(Screen(2, 2, rows[:16]), items, 2) and not check.shows(Screen(2, 2, rows[:15]), items, 2)
    other = rows[:15] + (rows[0]._replace(label='x'),)
    assert not check.shows(Screen(2, 1, other), items, 2)
    kinds = [(1, 2, 3, 1)] * 4
    assert check.shows(Screen(2, 1, (rows[0]._replace(label=check.T227.competition(2, 3)),) * 4), kinds, 2)
    assert not check.shows(Screen(2, 1, (rows[0]._replace(label=label),) * 4), kinds, 2)


def test_the_matches_of_the_screens_in_the_saved_games():
    img = synthetic()
    sts = [('s', check.T225.Image(bytes(img)), 'sha')]
    label = check.T227.competition(2, 1)
    rows = (Row(False, Match('A', 'B', None, ()), label), Row(False, Match('C', 'D', None, ()), check.T227.competition(2, 3)))
    text = text_of(Screen(2, 1, rows))
    assert check.matches({text: ['a', 1]}, sts) == {text: ['s']}
    assert check.matches({text: ['a', 1]}, sts, shift=0) == {text: []}
    assert check.matches({text: ['a', 1]}, sts, paired=False) == {text: []}
    assert check.matches({text: ['a', 1]}, sts, by_number=True) == {text: []}
    assert check.matches({text: ['a', 1]}, [('t', check.T225.Image(bytes(blank_image())), 'x')]) == {text: []}


def test_the_survey_counts_the_weeks_of_a_saved_game():
    img = synthetic()
    c, bad = check.survey([('s', check.T225.Image(bytes(img)), 'sha')])
    assert bad == []
    assert c['weeks with a list'] == 1 and c['fixtures'] == 2 and c['weeks without a fixture'] == 56
    assert c['fixtures played'] == 1 and c['lists above one page'] == 0 and c['lists of one fixture'] == 0 and c['weeks of the sorted list'] == 0
    entry(img, 4, 2, 1, 9, 0x00)
    c, bad = check.survey([('s', check.T225.Image(bytes(img)), 'sha')])
    assert bad == ['s week 2: the opponent does not face the club']
    sixteen = blank_image()
    order(sixteen, list(range(1, 33)))
    for k in range(16):
        entry(sixteen, 1 + 2 * k, 1, 0, 2 + 2 * k, 0x01)
        entry(sixteen, 2 + 2 * k, 1, 0, 1 + 2 * k, 0x00)
    c, bad = check.survey([('s', check.T225.Image(bytes(sixteen)), 'sha')])
    assert bad == [] and c['fixtures'] == 16 and c['lists above one page'] == 0
    one = blank_image()
    order(one, [1, 2])
    entry(one, 1, 2, 0, 2, 0x01)
    entry(one, 2, 2, 0, 1, 0x00)
    for k in range(17):
        entry(one, 3 + 2 * k, 3, 0, 4 + 2 * k, 0x01)
        entry(one, 4 + 2 * k, 3, 0, 3 + 2 * k, 0x00)
    order(one, list(range(1, 40)))
    c, bad = check.survey([('s', check.T225.Image(bytes(one)), 'sha')])
    assert c['lists of one fixture'] == 1 and c['lists above one page'] == 1 and c['weeks with a list'] == 2 and c['fixtures'] == 18


def test_the_controls_name_their_readings():
    assert check.CONTROLS == {'week index 3*week': dict(shift=0), 'a club listed twice': dict(paired=False), 'no venue nibble': dict(venue=False), 'clubs by number': dict(by_number=True)}


def test_the_state_counts_of_a_synthetic_saved_game(monkeypatch):
    img = synthetic()
    sts = [('s', check.T225.Image(bytes(img)), 'sha')]
    label = check.T227.competition(2, 1)
    rows = (Row(False, Match('A', 'B', None, ()), label), Row(False, Match('C', 'D', None, ()), check.T227.competition(2, 3)))
    screens = {text_of(Screen(2, 1, rows)): ['a', 1]}
    monkeypatch.setattr(check, 'states', lambda: sts)
    c, bad = check.state_counts(screens)
    assert bad == []
    assert c['saved games'] == 1 and c['screens that are a window of a list of a saved game'] == 1 and c['screens reached by the keys'] == 1
    assert c['controls refused'] == 4
    assert c['control week index 3*week: pairs of (screen, saved game) lost'] == 1 and c['control a club listed twice: pairs of (screen, saved game) lost'] == 1
    assert c['control no venue nibble: pairs of (screen, saved game) lost'] == 1 and c['control clubs by number: pairs of (screen, saved game) lost'] == 1
    assert c['survey: fixtures'] == 2
    nowhere = {text_of(Screen(3, 1, rows)): ['b', 1]}
    c, bad = check.state_counts(nowhere)
    assert bad == ['3: no saved game holds the list']
    monkeypatch.setattr(check, 'states', lambda: [])
    assert check.state_counts(screens) == ({}, [])


# ---------------------------------------------------------------- the committed record and the saved games

def test_the_record_agrees_with_the_committed_screens():
    rec = json.loads(REC.read_text())
    counts, _ = check.invariants(check.corpus_screens())
    assert rec['task'] == 'T231' and rec['counts'] == counts


@pytest.mark.skipif(not HAVE_SAVES, reason='the saved games are private (.cache)')
def test_the_record_agrees_with_the_saved_games():
    rec = json.loads(REC.read_text())
    state, bad = check.state_counts(check.corpus_screens())
    assert bad == [] and rec['states'] == state
    assert state['screens that are a window of a list of a saved game'] == 3 and state['controls refused'] == 2
    assert state['survey: weeks of the sorted list'] == 360 and state['survey: weeks with a list'] == 566


@pytest.mark.skipif(not HAVE_SAVES, reason='the saved games are private (.cache)')
def test_the_committed_screens_are_windows_of_lists_of_saved_games():
    sts = check.states()
    found = check.matches(check.corpus_screens(), sts)
    assert all(found.values()) and len(found) == 3
