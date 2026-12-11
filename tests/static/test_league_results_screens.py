"""T222 (F219): the LEAGUE RESULTS screen: the stored screen, the game week's label, the league's name, the matches of a matchday and the double round robin the 30 matchdays form."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t222_check", ROOT / "runs/T222/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T222/results-r0001.json'
ANCHOR = ROOT / 'runs/T102/session-r0002/step-0007.json'      # matchday 28 of the Premier League
CLUBS = [f'Club {chr(65 + k)}' for k in range(16)]


def match(home, away, goals=(1, 0), ticks=()):
    return {'home': home, 'away': away, 'goals': goals, 'ticks': list(ticks), 'leg1': None, 'leg2': None}


def schedule():
    """A double round robin of the 16 clubs by the circle method: 30 matchdays, the second half the first with the sides swapped."""
    ring = list(range(16))
    days = []
    for d in range(15):
        pairs = [(ring[k], ring[15 - k]) for k in range(8)]
        pairs = [(a, b) if (k + d) % 2 else (b, a) for k, (a, b) in enumerate(pairs)]
        days.append(pairs)
        ring = [ring[0]] + [ring[-1]] + ring[1:-1]
    days += [[(b, a) for a, b in day] for day in days]
    return [[match(CLUBS[a], CLUBS[b], ((a + d) % 4, (b * d) % 3)) for a, b in sorted(day, key=lambda p: CLUBS[p[0]])] for d, day in enumerate(days)]


def screens(days=None, league='PREMIER LEAGUE', first=1):
    days = days or schedule()
    return [('\n'.join(check.draw(f'#{first + k}', league, ms, 'any key')), f'day {first + k}') for k, ms in enumerate(days)]


def edit(text, row, col, new):
    lines = [l.ljust(80) for l in text.split('\n')]
    lines[row - 1] = (lines[row - 1][:col - 1] + new + lines[row - 1][col - 1 + len(new):]).rstrip()
    return '\n'.join(lines)


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_the_string_and_the_tables_are_pinned():
    assert check.listing_errors() == [] and check.pstr_errors() == [] and check.table_errors() == []
    assert len(check.CITED) == 202 and len(check.PSTRS) == 1 and len(check.TABLE_SHAS) == 5
    assert {c[0] for c in check.CITED} == {'seg_01EF_06.asm', 'seg_232A_01.asm'}


def test_a_changed_instruction_string_or_table_is_refused(monkeypatch):
    name, addr, text = check.CITED[10]
    monkeypatch.setattr(check, 'CITED', [(name, addr, text + ' ')])
    assert check.listing_errors() == [f'{name} {addr}: {text} ']
    monkeypatch.setattr(check, 'PSTRS', [('seg_01EF_06.asm', '3ECA', 'No results')])
    assert check.pstr_errors() == ["seg_01EF_06.asm 3ECA: pstr 'No results'"]
    monkeypatch.setitem(check.TABLE_SHAS, (0x2B5, 4), '0' * 64)
    assert check.table_errors() == ['DS:2B5']


# ---------------------------------------------------------------- the model

def test_the_constants_of_the_screen():
    assert (check.FIRST_ROW, check.MATCH_COL, check.MATCHES, check.NUMBER_AT, check.LEAGUE_AT) == (6, 38, 8, (3, 10), (5, 21))
    assert (check.HALF, check.CLUBS, check.WEEKS) == (15, 16, 56)
    assert check.PROMPTS == {'any key': 0x4EDA, 'browse': 0x6C12}


def test_the_stored_screen_is_the_frame_with_its_words_and_the_prompts_are_the_two_rows():
    t = check.template(0x7204)
    assert t[0] == 'LEAGUE RESULTS' and t[2] == 'MATCH NO' and t[4].strip() == '┌' + '─' * 39 + '┐' and t[20].strip() == '└' + '─' * 39 + '┘'
    assert all(t[r].strip() == '│' + ' ' * 39 + '│' for r in range(5, 20)) and t[4].index('┌') == 18
    assert check.template(0x4EDA)[24].strip() == 'press any key' and check.template(0x6C12)[24].strip().startswith('◄┘,↓-next') and check.template(0x6C12)[24].strip().endswith('Esc-exit')


def test_the_labels_are_the_game_weeks_text():
    assert {'#1', '#4', '#15', '#30', 'R#1', 'R#1 L#2', 'QF', 'SF', 'Final'} <= check.LABELS
    assert {f'#{n}' for n in range(1, 31)} <= check.LABELS and '#31' not in check.LABELS and '#0' not in check.LABELS and '' in check.LABELS
    assert check.T215.pstr(0x8826 + 8 * 56) == '#30' and check.T215.pstr(0x8826 + 8 * 1) == '#1' and check.T215.pstr(0x8826 + 8 * 37) == 'Final'


def test_the_screen_of_an_anchor_is_drawn_exactly():
    text = json.loads(ANCHOR.read_text())['text']
    ms = [match('Arsenal', 'Nottingham F', (0, 0)), match('Everton', 'Sheffield Wed', (3, 2)), match('Leeds Utd', 'Southampton', (2, 0)), match('Manchester Utd', 'Liverpool', (5, 2)),
          match('Newcastle Utd', 'Blackburn R', (2, 0)), match('Q.P.R', 'Chelsea', (0, 2)), match('Tottenham H', 'Wimbledon', (2, 2)), match('West Ham Utd', 'Coventry City', (1, 0))]
    assert '\n'.join(check.draw('#28', 'PREMIER LEAGUE', ms, 'any key')) == text and check.explain(text) == []


def test_the_matches_stand_on_every_second_row_from_the_6_the_home_name_right_aligned_and_the_away_left():
    lines = check.draw('#1', 'LEAGUE', [match('Ab', 'Cd', (3, 4)), match('Efg', 'Hi', (0, 1))], 'any key')
    assert lines[5].rstrip().endswith(' │') and lines[7].rstrip().endswith(' │') and lines[6].strip() == '│' + ' ' * 39 + '│' and lines[8].strip() == '│' + ' ' * 39 + '│'
    row = lines[5]
    assert row[33:35] == 'Ab' and row[35] == ' ' and row[37] == '3' and row[38] == 'v' and row[39] == '4' and row[40] == ' ' and row[42:44] == 'Cd'
    assert row[20:35] == '-' * 13 + 'Ab' and row[42:57] == 'Cd' + '-' * 13


def test_the_label_the_league_and_the_prompt_are_drawn_at_their_cells():
    lines = check.draw('#17', 'DIVISION ONE', [], 'browse')
    assert lines[2] == 'MATCH NO #17' and lines[4][20:33] == 'DIVISION ONE─' and lines[4][19] == '─' and lines[0] == 'LEAGUE RESULTS'
    assert lines[24].strip().startswith('◄┘,↓-next') and check.draw('#1', 'X', [], 'any key')[24].strip() == 'press any key'
    assert lines[5] == check.template(0x7204)[5].rstrip()      # no match, no line


def test_a_screen_with_fewer_than_eight_matches_reads_back_and_the_ticks_are_the_match_line_printers():
    text = '\n'.join(check.draw('#2', 'PREMIER LEAGUE', [match('Ab', 'Cd', (0, 0), ['home']), match('Ef', 'Gh', (1, 12))], 'any key'))
    assert check.explain(text) == [] and check.read(text)[2][0]['ticks'] == ['home']


# ---------------------------------------------------------------- the refusals

def good():
    return screens()[3][0]


def test_a_wrong_cell_is_refused():
    text = good()
    assert any('row 6' in e for e in check.explain(edit(text, 6, 21, ' ')))              # a dash of the field
    assert any('row 3' in e for e in check.explain(edit(text, 3, 1, 'MATCH Nº')))
    assert check.explain(edit(text, 25, 1, 'x')) == ['the prompt row']
    assert any('row 1' in e for e in check.explain(edit(text, 1, 1, 'LEAGUE RESULT5')))
    assert check.explain(edit(text, 5, 21, 'x')) == []                                       # another name of the league: data
    assert check.explain(edit(text, 5, 19, 'x')) == ['the number or the league']


def test_a_label_that_is_no_game_weeks_is_refused():
    text = good()
    assert check.explain(edit(text, 3, 10, '#31 ')) == ['label #31'] and check.explain(edit(text, 3, 10, '#0  ')) == ['label #0']
    assert check.explain(edit(text, 3, 10, 'x   ')) == ['the number or the league']
    assert check.explain(edit(text, 5, 19, ' ' * 41)) == ['the number or the league']


def test_a_prompt_row_that_is_none_of_the_two_is_refused():
    assert check.explain(edit(good(), 25, 1, ' ' * 80)) == ['the prompt row']


def test_the_matches_end_at_the_first_row_that_is_no_match():
    lines = good().split('\n')
    broken = '\n'.join(lines[:9] + [lines[9].replace('v', 'w')] + lines[10:])
    assert len(check.read(broken)[2]) == 2 and check.explain(broken)       # the rest of the lines are then not what is drawn


# ---------------------------------------------------------------- the double round robin

def test_the_mirror_of_a_matchday_is_15_away():
    assert [check.mirror(d) for d in (1, 15, 16, 30)] == [16, 30, 1, 15]


def test_a_double_round_robin_of_the_30_matchdays_is_whole_and_counted():
    sc = screens()
    assert len(sc) == 30 and check.round_errors(sc) == []
    counts, bad = check.invariants(sc)
    assert bad == [] and counts['screens'] == 30 and counts['matchdays'] == 30 and counts['matches'] == 240 and counts['mirrored pairs'] == 240
    assert counts['home wins'] + counts['draws'] + counts['away wins'] == 240 and counts['prompt any key'] == 30 and 'prompt browse' not in counts


def test_a_missing_half_has_no_mirror_to_refuse():
    sc = screens()[:15]
    assert check.round_errors(sc) == [] and check.invariants(sc)[0]['mirrored pairs'] == 0


def test_a_mirror_on_the_wrong_matchday_is_refused():
    days = schedule()
    days[16], days[17] = days[17], days[16]
    errs = check.round_errors(screens(days))
    assert errs and {w for w, _ in errs} == {'the mirror of a pair is not 15 matchdays away'}


def test_a_pair_on_two_matchdays_is_refused():
    days = schedule()
    days[2] = days[1]
    assert ('a pair is played on two matchdays', 'day 3') in check.round_errors(screens(days))


def test_a_matchday_must_be_the_16_clubs_once():
    days = schedule()
    days[4] = days[4][:7]
    assert ('a matchday is not the 16 clubs once', 'day 5') in check.round_errors(screens(days))
    days = schedule()
    days[4] = days[4][:7] + [match(days[4][7]['home'], days[4][0]['away'])]
    assert ('a matchday is not the 16 clubs once', 'day 5') in check.round_errors(screens(days))


def test_the_home_sides_must_be_in_the_order_of_their_names():
    days = schedule()
    days[5] = list(reversed(days[5]))
    assert ('the home sides are not in the order of the names', 'day 6') in check.round_errors(screens(days))


def test_the_same_matchday_must_show_the_same_results():
    days = schedule()
    other = [dict(e) for e in days[6]]
    other[3]['goals'] = (9, 9)
    sc = screens(days) + screens([other], first=7)
    assert ('the same matchday shows other results', 'day 7') in check.round_errors(sc)
    assert check.round_errors(screens(days) + screens([days[6]], first=7)) == []


def test_another_league_is_another_round_robin():
    days = schedule()
    sc = screens(days[:2]) + screens(days[:2], league='DIVISION ONE')
    assert check.round_errors(sc) == []


def test_the_counts_of_the_results():
    counts, _ = check.invariants(screens())
    assert counts['goals'] == sum(sum(e['goals']) for day in schedule() for e in day)
    assert counts['home wins'] == sum(e['goals'][0] > e['goals'][1] for day in schedule() for e in day)
    assert counts['draws'] == sum(e['goals'][0] == e['goals'][1] for day in schedule() for e in day)
    sc = screens()
    text = '\n'.join(check.draw('#1', 'PREMIER LEAGUE', schedule()[0], 'browse'))
    counts, _ = check.invariants(sc + [(text, 'b')])
    assert counts['prompt browse'] == 1 and counts['prompt any key'] == 30 and counts['screens'] == 31 and counts['matchdays'] == 30


def test_a_bad_screen_is_reported_with_its_file_and_its_first_error():
    sc = screens()
    sc[0] = (edit(sc[0][0], 6, 21, ' '), 'runs/x/step-1.json')
    counts, bad = check.invariants(sc)
    assert counts == {} and bad == [('runs/x/step-1.json', check.explain(sc[0][0])[0])]


# ---------------------------------------------------------------- the committed screens

def test_the_committed_screens_are_all_drawn_exactly_and_form_a_season():
    sc = check.corpus_screens()
    counts, bad = check.invariants(sc)
    assert bad == [] and len(sc) == 31 and counts == json.loads(REC.read_text())['counts']
    assert counts['matchdays'] == 30 and counts['matches'] == 240 and counts['mirrored pairs'] == 240 and counts['prompt browse'] == 1


def test_the_corpus_reads_a_screen_of_25_lines_whose_first_row_is_the_title(tmp_path, monkeypatch):
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    runs = tmp_path / 'runs/T1'
    runs.mkdir(parents=True)
    text = '\n'.join(check.draw('#1', 'PREMIER LEAGUE', [], 'any key'))
    (runs / 'step-0001.json').write_text(json.dumps({'text': text}))
    (runs / 'step-0002.json').write_text(json.dumps({'text': text.rsplit('\n', 1)[0]}))                   # 24 lines
    (runs / 'step-0003.json').write_text(json.dumps({'text': text.replace('LEAGUE RESULTS', 'LEAGUE RESULT')}))
    (runs / 'step-0004.json').write_text(json.dumps(['LEAGUE RESULTS', 'text']))
    (runs / 'step-0005.json').write_text(json.dumps({'LEAGUE RESULTS': 1}))
    (runs / 'step-0006.json').write_text(json.dumps({'text': text}))                                       # a duplicate
    (runs / 'step-0007.json').write_text(json.dumps({'text': '\n' + text.split('\n', 1)[1]}))             # the first row blank
    assert check.corpus_screens() == [(text, 'runs/T1/step-0001.json')]


def test_the_record_holds_the_counts_and_no_name():
    rec = json.loads(REC.read_text())
    assert rec['task'] == 'T222' and rec['counts']['screens'] == 31
    assert not any(k in REC.read_text() for k in ('Arsenal', 'Everton', 'Chelsea', 'PREMIER'))
