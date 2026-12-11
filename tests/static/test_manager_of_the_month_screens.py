"""T224 (F221): the MANAGER OF THE MONTH award: the weeks, the winner of a league, his reward and the box the routine draws, over what the screen showed before."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t224_check", ROOT / "runs/T224/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T224/award-r0001.json'
ANCHOR = ROOT / 'runs/T54/session-r0001/step-0121.json'      # the box over a page of one transfer
LEAGUES = ['SUPER LEAGUE', 'PREMIER LEAGUE', 'DIVISION ONE', 'DIVISION TWO', 'DIVISION THREE']
LINES = [('SUPER LEAGUE', 'Stevens', 'Roda'), ('PREMIER LEAGUE', 'Evans', 'Liverpool'), ('DIVISION ONE', 'Ball', 'Manchester City'),
         ('DIVISION TWO', 'Macari', 'Stoke City'), ('DIVISION THREE', 'Ward', 'Bristol Rovers')]


def box(lines=LINES):
    return '\n'.join(check.draw(lines))


def over_news(lines=LINES, news=(('M', 'Robson', 'Charlton Ath', 'Huddersfield T'),)):
    rows = check.T223.draw(list(news))[:16]
    return '\n'.join(rows + check.draw(lines)[16:])


def over_cash(lines=LINES):
    top = ['┌───────────────────────────────────┐', '│ CASH FLOW FOR     Blackburn R---- │ ┌─Cash out──'] + ['║ some row'] * 14
    return '\n'.join(top + check.draw(lines)[16:])


def edit(text, row, col, new):
    rows = [l.ljust(80) for l in text.split('\n')]
    rows[row - 1] = (rows[row - 1][:col - 1] + new + rows[row - 1][col - 1 + len(new):]).rstrip()
    return '\n'.join(rows)


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_the_bytes_and_the_tables_are_pinned():
    assert check.listing_errors() == [] and check.bytes_errors() == [] and check.table_errors() == []
    assert len(check.CITED) == 393 and len(check.BYTES) == 2 and len(check.TABLE_SHAS) == 4
    assert {c[0] for c in check.CITED} == {'seg_1B55_11.asm', 'seg_1B55_07.asm', 'seg_01EF_07.asm', 'seg_26C9_02.asm', 'seg_1B55_02.asm', 'seg_232A_01.asm'}


def test_a_changed_instruction_byte_or_table_is_refused(monkeypatch):
    name, addr, text = check.CITED[10]
    monkeypatch.setattr(check, 'CITED', [(name, addr, text + ' ')])
    assert check.listing_errors() == [f'{name} {addr}: {text} ']
    monkeypatch.setattr(check, 'BYTES', [('seg_01EF_07.asm', '4CE8', '00 02 04 82 20 08 21 03')])
    assert check.bytes_errors() == ['seg_01EF_07.asm 4CE8']
    monkeypatch.setattr(check, 'BYTES', [('seg_01EF_07.asm', '4CE9', '00')])
    assert check.bytes_errors() == ['seg_01EF_07.asm 4CE9']
    monkeypatch.setitem(check.TABLE_SHAS, (0x716A, 153), '0' * 64)
    assert check.table_errors() == ['DS:716A']


# ---------------------------------------------------------------- the model

def test_the_constants_of_the_award():
    assert (check.LEAGUES, check.SLOTS, check.FIRST_ROW, check.LEAGUE_COL, check.MANAGER_COL, check.CLUB_COL, check.MANAGER) == (5, 16, 19, 15, 32, 51, 10)
    assert (check.BOX_FIRST, check.PAGE_ROWS, check.REWARD, check.RATING_MAX, check.CLEARED, check.PROMPT) == (17, 15, 4, 0xB0, 0xB0, 0x4EDA)


def test_the_weeks_of_the_award_are_the_set_of_the_listing():
    assert check.month_weeks() == [9, 18, 25, 31, 37, 43, 48, 53, 57]


def test_the_set_reads_the_bit_e_and_7_of_the_byte_e_shr_3(monkeypatch):
    monkeypatch.setattr(check, 'BYTES', [('seg_01EF_07.asm', '4CE8', ''), ('seg_01EF_07.asm', '4CF8', '')])
    monkeypatch.setattr(check, '_db', lambda name, addr: ['4CE8  db 01 80 00 00 00 00 00 00   ; x', '4CF8  db 00 00 00 00 00 00 00 40   ; y'] if addr == '4CE8' else ['4CF8  db 00 00 00 00 00 00 00 40   ; y'])
    assert check.month_weeks() == [0, 15, 8 * 15 + 6]


def test_the_stored_screen_is_the_box_with_one_dashed_field_and_the_prompt_is_press_any_key():
    t = check.template(0x716A)
    assert all(r == '' for r in t[:16]) and t[16].strip() == '┌─MANAGER OF THE MONTH' + '─' * 32 + '┐' and t[16].index('┌') == 12 and t[17].strip() == '├' + '─' * 53 + '┤'
    assert all(t[r].strip() == '│' + ' ' * 19 + '-' * 15 + ' ' * 19 + '│' for r in range(18, 23)) and t[23].strip() == '└' + '─' * 53 + '┘' and t[24] == ''
    assert t[18].index('-') == 32 and check.draw([('', '', '')] * 5)[24].strip() == 'press any key'


def test_the_box_of_an_anchor_is_drawn_exactly():
    text = json.loads(ANCHOR.read_text())['text']
    assert check.explain(text) == [] and check.read(text) == LINES and check.above(text) == 'transfer news'
    assert '\n'.join(check.draw(LINES)[16:]) == '\n'.join(text.split('\n')[16:])


def test_a_winner_is_a_league_a_manager_over_the_dashes_and_a_club_over_its_own_dashes():
    row = check.draw(LINES)[18]
    assert row[14:26] == 'SUPER LEAGUE' and row[26:31] == ' ' * 5 and row[31:38] == 'Stevens' and row[38:47] == '-' * 9 and row[47:50] == ' ' * 3
    assert row[50:54] == 'Roda' and row[54:65] == '-' * 11 and row[65:] == ' │' and len(row) == 67
    assert check.draw(LINES)[22][14:28] == 'DIVISION THREE'


def test_a_manager_is_cut_at_ten_letters_and_a_club_of_15_fills_its_field():
    lines = [LINES[0][:1] + ('Abcdefghijklm', 'Crewe Alexandra')] + LINES[1:]
    row = check.draw(lines)[18]
    assert row[31:41] == 'Abcdefghij' and row[41:47] == '-' * 6 and 'k' not in row and row[50:65] == 'Crewe Alexandra'
    assert check.read('\n'.join(check.draw(lines)))[0] == ('SUPER LEAGUE', 'Abcdefghij', 'Crewe Alexandra')


def test_a_league_name_is_read_up_to_the_column_31():
    lines = [('ABCDEFGHIJKLMNOPQ', 'M', 'C')] + LINES[1:]
    assert check.read('\n'.join(check.draw(lines)))[0][0] == 'ABCDEFGHIJKLMNOPQ'


def test_the_rows_above_the_box_are_left_as_they_were():
    assert check.draw(LINES)[:16] == [''] * 16


# ---------------------------------------------------------------- the winner and the reward

def test_the_winner_has_the_highest_byte_the_first_of_equals_and_none_above_zero_leaves_the_last():
    assert check.winner([(3, 5), (4, 9), (5, 9), (6, 2)], 77) == 4
    assert check.winner([(3, 5)], 77) == 3 and check.winner([(3, 0), (4, 0)], 77) == 77 and check.winner([], 5) == 5
    assert check.winner([(9, 1), (8, 0)], 0) == 9 and check.winner([(1, 255), (2, 255)], 0) == 1


def test_the_staff_ratings_are_raised_by_4_within_1_and_0xb0():
    assert [check.raised(r) for r in (1, 100, 0xAC, 0xAD, 0xB0, 0, 0xFF)] == [5, 104, 0xB0, 0xB0, 0xB0, 4, 0xB0]
    assert [check.raised(r) for r in (-3, -4, -10)] == [1, 1, 1]       # the clamp is signed in the listing (4AEF: jge)


# ---------------------------------------------------------------- the refusals

def test_a_wrong_cell_of_the_box_is_refused():
    text = box()
    assert any('row 17' in e for e in check.explain(edit(text, 17, 14, 'x')))
    assert any('row 20' in e for e in check.explain(edit(text, 20, 49, 'x')))                # the gap before the club
    assert any('row 24' in e for e in check.explain(edit(text, 24, 14, 'x')))
    assert any('row 25' in e for e in check.explain(edit(text, 25, 40, 'x')))                # the prompt row is the box's
    assert check.explain(edit(text, 19, 40, 'x')) == [] and check.explain(edit(text, 19, 52, 'x')) == []     # a letter of a field: data


def test_what_lies_above_the_box_is_blank_a_transfer_page_or_the_cash_flow_screen():
    assert check.above(box()) == 'blank' and check.above(over_news()) == 'transfer news' and check.above(over_cash()) == 'cash flow'
    assert check.above(edit(box(), 5, 5, 'x')) == 'other' and check.above(edit(box(), 16, 5, 'x')) == 'other' and check.above(edit(box(), 1, 5, 'x')) == 'other'
    for text in (box(), over_news(), over_cash()):
        assert check.explain(text) == []
    assert check.explain(edit(box(), 5, 5, 'x')) == ['rows above the box that are no known screen']


def test_a_transfer_page_must_be_exact_and_end_at_the_row_15():
    text = over_news()
    assert any('news row 3' in e for e in check.explain(edit(text, 3, 13, 'x')))
    assert any('news row 15' in e for e in check.explain(edit(text, 15, 11, 'x')))
    assert 'rows between the page and the box' in check.explain(edit(text, 16, 11, 'x'))
    assert check.explain(edit(text, 16, 11, ' ')) == []


def test_the_cash_flow_screen_above_is_taken_as_it_is():
    assert check.explain(edit(over_cash(), 10, 20, 'zzz')) == [] and check.above(edit(over_cash(), 2, 3, 'x')) == 'other'


# ---------------------------------------------------------------- the rules of the winners

def test_the_winners_of_a_screen_obey_the_rules():
    assert check.winner_errors(LINES) == []
    assert check.winner_errors([('', 'A', 'B')] + LINES[1:]) == ['a winner without a league, a manager or a club']
    assert check.winner_errors([LINES[0][:1] + ('', 'B')] + LINES[1:]) == ['a winner without a league, a manager or a club']
    assert check.winner_errors([LINES[0][:2] + ('',)] + LINES[1:]) == ['a winner without a league, a manager or a club']
    assert check.winner_errors([LINES[0], LINES[1][:2] + (LINES[0][2],)] + LINES[2:]) == ['a club or a manager twice on a screen']
    assert check.winner_errors([LINES[0], (LINES[1][0], LINES[0][1], 'Other')] + LINES[2:]) == ['a club or a manager twice on a screen']
    assert check.winner_errors([LINES[0], (LINES[0][0], 'Other', 'Another')] + LINES[2:]) == ['a league twice on a screen']
    assert check.winner_errors([LINES[0][:1] + ('Abcdefghijk', 'B')] + LINES[1:]) == ['a manager longer than 10']
    assert check.winner_errors([LINES[0][:1] + ('Abcdefghij', 'B')] + LINES[1:]) == []


def test_the_counts_of_the_screens():
    other = [(l, m + 'x', c[:6] + 'z') for l, m, c in LINES]
    sc = [(box(), 'a'), (over_news(), 'b'), (over_cash(other), 'c')]
    counts, bad = check.invariants(sc)
    assert bad == [] and counts == {'screens': 3, 'winners': 15, 'boxes over blank': 1, 'boxes over transfer news': 1, 'boxes over cash flow': 1, 'distinct managers': 10, 'distinct clubs': 10,
                                    'distinct league lists': 1, 'managers who won again': 5, 'weeks of the award': 9, 'managers seen with two clubs': 0, 'clubs seen in two leagues': 0}
    swapped = [(l, m, 'Else') if k == 0 else (l, m, c) for k, (l, m, c) in enumerate(LINES)]
    counts, bad = check.invariants([(box(), 'a'), (box(swapped), 'b')])
    assert counts['managers seen with two clubs'] == 1 and counts['clubs seen in two leagues'] == 0 and bad == []
    moved = [LINES[0][:2] + ('Liverpool',)] + LINES[1:]
    moved[1] = (LINES[1][0], LINES[1][1], 'Roda')
    counts, bad = check.invariants([(box(), 'a'), (box(moved), 'b')])
    assert counts['clubs seen in two leagues'] == 2


def test_a_bad_screen_is_reported_with_its_file_and_its_first_error():
    text = edit(box(), 20, 49, 'x')
    counts, bad = check.invariants([(text, 'runs/x/step-1.json')])
    assert counts == {} and bad == [('runs/x/step-1.json', check.explain(text)[0])]
    counts, bad = check.invariants([(box([LINES[0]] * 5), 'runs/y/step-2.json')])
    assert counts == {} and bad == [('runs/y/step-2.json', 'a club or a manager twice on a screen')]


# ---------------------------------------------------------------- the committed screens

def test_the_committed_screens_are_all_drawn_exactly():
    sc = check.corpus_screens()
    counts, bad = check.invariants(sc)
    assert bad == [] and len(sc) == 9 and counts == json.loads(REC.read_text())['counts']
    assert counts['boxes over transfer news'] == 6 and counts['boxes over cash flow'] == 3 and counts['winners'] == 45 and counts['weeks of the award'] == 9


def test_the_corpus_reads_a_screen_of_25_lines_whose_row_17_is_the_box(tmp_path, monkeypatch):
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    runs = tmp_path / 'runs/T1'
    runs.mkdir(parents=True)
    text = box()
    (runs / 'step-0001.json').write_text(json.dumps({'text': text}))
    (runs / 'step-0002.json').write_text(json.dumps({'text': text.rsplit('\n', 1)[0]}))                   # 24 lines
    (runs / 'step-0003.json').write_text(json.dumps({'text': text.replace('MANAGER OF THE MONTH', 'MANAGER OF THE MONTH ')}))
    (runs / 'step-0004.json').write_text(json.dumps(['MANAGER MONTH', 'text']))
    (runs / 'step-0005.json').write_text(json.dumps({'MANAGER MONTH': 1}))
    (runs / 'step-0006.json').write_text(json.dumps({'text': text}))                                       # a duplicate
    (runs / 'step-0007.json').write_text(json.dumps({'text': text.replace('MANAGER', 'MANAGEX')}))
    (runs / 'step-0008.json').write_text(json.dumps({'text': text.replace('MONTH', 'MONTX')}))
    assert check.corpus_screens() == [(text, 'runs/T1/step-0001.json')]


def test_the_record_holds_the_counts_and_no_name():
    rec = json.loads(REC.read_text())
    assert rec['task'] == 'T224' and rec['counts']['screens'] == 9
    assert not any(k in REC.read_text() for k in ('Stevens', 'Roda', 'Liverpool', 'LEAGUE'))
