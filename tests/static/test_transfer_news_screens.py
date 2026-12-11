"""T223 (F220): the TRANSFER NEWS screen: the stored screen, the lines of the week's computer transfers (the player, the seller, the buyer) and the dialogs drawn over the page."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t223_check", ROOT / "runs/T223/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T223/news-r0001.json'
ANCHOR = ROOT / 'runs/T102/session-r0002/step-0010.json'      # three transfers
LINES = [('A', 'Thompson', 'Bolton W', 'Grimsby Town'), ('M', 'Ielpo', 'AC Milan', 'Sampdoria'), ('M', 'Jimenez', 'Sevilla', 'Besiktas')]


def many(n):
    return [(chr(65 + k % 26), f'Name{k}', f'Seller {k}', f'Buyer {k}') for k in range(n)]


def page(lines):
    return '\n'.join(check.draw(lines))


def edit(text, row, col, new):
    rows = [l.ljust(80) for l in text.split('\n')]
    rows[row - 1] = (rows[row - 1][:col - 1] + new + rows[row - 1][col - 1 + len(new):]).rstrip()
    return '\n'.join(rows)


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_and_the_tables_are_pinned():
    assert check.listing_errors() == [] and check.table_errors() == []
    assert len(check.CITED) == 320 and len(check.TABLE_SHAS) == 3
    assert {c[0] for c in check.CITED} == {'seg_06E8_05.asm', 'seg_06E8_06.asm', 'seg_1B55_07.asm', 'seg_26C9_02.asm', 'seg_1B55_02.asm', 'seg_232A_01.asm'}


def test_a_changed_instruction_or_table_is_refused(monkeypatch):
    name, addr, text = check.CITED[10]
    monkeypatch.setattr(check, 'CITED', [(name, addr, text + ' ')])
    assert check.listing_errors() == [f'{name} {addr}: {text} ']
    monkeypatch.setitem(check.TABLE_SHAS, (0x2706, 289), '0' * 64)
    assert check.table_errors() == ['DS:2706']


# ---------------------------------------------------------------- the model

def test_the_constants_of_the_page():
    assert (check.FIRST_ROW, check.LINES, check.INITIAL_COL, check.NAME_COL, check.SELLER_COL, check.BUYER_COL) == (3, 12, 12, 14, 33, 54)
    assert (check.SURNAME, check.WIDTH, check.PROMPT, check.PAGE_ROWS) == (10, 15, 0x4EDA, 15)


def test_the_stored_screen_is_the_frame_with_the_empty_player_fields_and_no_dashes():
    t = check.template(0x2706)
    assert t[0].strip() == '┌─TRANSFER─NEWS' + '─' * 46 + '┐' and t[0].index('┌') == 9 and t[1].strip().startswith('├─PLAYER') and t[14].strip() == '└' + '─' * 60 + '┘'
    assert all(t[r].strip() == '│ ' + '.' * 14 + ' ' * 45 + '│' for r in range(2, 14)) and t[24] == ''


def test_the_prompt_row_is_press_any_key():
    assert check.template(0x4EDA)[24].strip() == 'press any key' and check.draw([])[24] == check.template(0x4EDA)[24]


def test_an_empty_page_has_the_dots_and_the_dashes_in_the_twelve_rows():
    rows = check.draw([])
    for r in range(2, 14):
        assert rows[r][11:25] == '.' * 14 and rows[r][32:47] == '-' * 15 and rows[r][53:68] == '-' * 15
    assert rows[1][9:].startswith('├─PLAYER') and rows[14].strip().startswith('└') and rows[15] == ''


def test_the_page_of_an_anchor_is_drawn_exactly():
    text = json.loads(ANCHOR.read_text())['text']
    assert page(LINES) == text and check.explain(text) == [] and check.read(text) == LINES and check.overlay(text) is None


def test_a_line_is_the_initial_at_12_the_surname_at_14_and_the_clubs_over_the_dashes_at_33_and_54():
    row = check.draw([('A', 'Thompson', 'Bolton W', 'Grimsby Town')])[2]
    assert row[11] == 'A' and row[12] == '.' and row[13:21] == 'Thompson' and row[21:25] == '....' and row[25:32] == ' ' * 7
    assert row[32:40] == 'Bolton W' and row[40:47] == '-' * 7 and row[47:53] == ' ' * 6 and row[53:65] == 'Grimsby Town' and row[65:68] == '---'
    assert row.endswith('  │') and len(row) == 71


def test_a_surname_is_cut_at_ten_letters():
    row = check.draw([('X', 'Abcdefghijklmn', 'A', 'B')])[2]
    assert row[13:23] == 'Abcdefghij' and row[23:25] == '..' and 'k' not in row
    assert check.read('\n'.join(check.draw([('X', 'Abcdefghij', 'A', 'B')])))[0][1] == 'Abcdefghij'


def test_a_club_of_15_letters_fills_its_field():
    row = check.draw([('X', 'Y', 'Crewe Alexandra', 'Manchester City')])[2]
    assert row[32:47] == 'Crewe Alexandra' and row[53:68] == 'Manchester City' and row[47:53] == ' ' * 6


def test_the_lines_come_in_the_order_made_from_the_row_3_and_stop_after_twelve():
    rows = check.draw(many(5))
    assert [rows[2 + k][11] for k in range(5)] == list('ABCDE') and rows[7][11] == '.'
    rows = check.draw(many(14))
    assert rows[13][11] == 'L' and rows[14].strip().startswith('└') and 'Name12' not in '\n'.join(rows) and 'Name11' in '\n'.join(rows)


def test_a_page_of_every_size_reads_back():
    for n in range(0, 13):
        text = page(many(n))
        assert check.explain(text) == [] and check.read(text) == many(n)
    assert check.read(page(many(14))) == many(12)


# ---------------------------------------------------------------- the refusals

def test_a_wrong_cell_is_refused():
    text = page(LINES)
    assert any('row 4' in e for e in check.explain(edit(text, 4, 30, 'X')))              # the gap before the seller's field
    assert any('row 4' in e for e in check.explain(edit(text, 4, 50, 'X')))              # the gap before the buyer's
    assert check.explain(edit(text, 4, 43, 'X')) == []                                    # a letter of the field is a letter of the name: data
    assert any('row 3' in e for e in check.explain(edit(text, 3, 13, 'x')))               # the dot after the initial
    assert any('row 1' in e for e in check.explain(edit(text, 1, 11, 'X')))
    assert any('row 2' in e for e in check.explain(edit(text, 2, 12, 'x')))
    assert any('row 15' in e for e in check.explain(edit(text, 15, 11, 'x')))
    assert check.explain(edit(text, 25, 33, 'x')) == [] and check.overlay(edit(text, 25, 33, 'x')) == (25, 25)       # the prompt row is below the page
    assert any('row 3' in e for e in check.explain(edit(text, 3, 10, ' ')))                # the border
    assert check.explain(edit(text, 3, 12, ' ')) == [] and check.line_errors(check.read(edit(text, 3, 12, ' '))) == ['the initial is not a letter']


def test_a_letter_after_the_tenth_of_the_surname_is_refused():
    text = page([('X', 'Abcdefghij', 'A', 'B')])
    assert check.explain(text) == [] and check.explain(edit(text, 3, 24, 'k')) != []
    assert check.explain(edit(text, 3, 25, 'k')) != [] and check.read(edit(text, 3, 25, 'k'))[0][1] == 'Abcdefghij.k'      # the field read is the 12 cells 14 ... 25


def test_a_gap_between_two_lines_is_refused():
    lines = page(many(3)).split('\n')
    gap = '\n'.join(lines[:3] + [check.draw([])[3]] + lines[4:])
    assert len(check.read(gap)) == 1 and check.explain(gap) != []


def test_the_rows_below_the_page_are_not_the_pages_but_a_dialog_s():
    text = edit(page(LINES), 25, 1, 'Some message of a later dialog')
    assert check.explain(text) == [] and check.overlay(text) == (25, 25)
    text = edit(edit(text, 17, 13, '┌─BOX─┐'), 24, 13, '└─────┘')
    assert check.explain(text) == [] and check.overlay(text) == (17, 25)
    assert check.overlay(page(LINES)) is None and check.explain(edit(page(LINES), 16, 1, 'x')) == [] and check.overlay(edit(page(LINES), 16, 1, 'x')) == (16, 16)


def test_the_page_stops_at_the_row_15():
    text = edit(page(LINES), 15, 11, '─')
    assert check.explain(edit(page(LINES), 15, 11, 'x')) and check.overlay(edit(page(LINES), 16, 11, 'x')) == (16, 16)
    assert check.explain(text) == []
    assert check.overlay(edit(page(LINES), 15, 11, 'x')) is None and check.explain(edit(page(LINES), 15, 11, 'x')) != []       # the row 15 belongs to the page


# ---------------------------------------------------------------- the lines' rules

def test_the_lines_of_a_page_obey_the_rules():
    assert check.line_errors(LINES) == [] and check.line_errors(many(12)) == []
    assert check.line_errors([]) == ['the number of lines'] and check.line_errors(many(13)) == ['the number of lines']


def test_a_line_that_breaks_a_rule_is_named():
    assert check.line_errors([('1', 'X', 'A', 'B')]) == ['the initial is not a letter']
    assert check.line_errors([('.', 'X', 'A', 'B')]) == ['the initial is not a letter']
    assert check.line_errors([('X', '', 'A', 'B')]) == ['the surname is empty or longer than 10']
    assert check.line_errors([('X', 'Abcdefghijk', 'A', 'B')]) == ['the surname is empty or longer than 10']
    assert check.line_errors([('X', 'Abcdefghij', 'A', 'B')]) == []
    assert check.line_errors([('X', 'Y', '', 'B')]) == ['a line without a club'] and check.line_errors([('X', 'Y', 'A', '')]) == ['a line without a club']
    assert check.line_errors([('X', 'Y', 'A', 'A')]) == ['a player moves to his own club']
    assert check.line_errors([('X', 'Y', 'A', 'B'), ('X', 'Y', 'C', 'D')]) == ['a name twice on a page']
    assert check.line_errors([('X', 'Y', 'A', 'B'), ('Z', 'Y', 'C', 'D'), ('X', 'W', 'A', 'B')]) == []


# ---------------------------------------------------------------- the counts

def test_the_counts_of_the_pages():
    sc = [(page(many(n)), f'p{n}') for n in (1, 1, 3, 12)]
    counts, bad = check.invariants(sc)
    assert bad == [] and counts == {'screens': 4, 'lines': 17, 'screens of 1 lines': 2, 'screens of 3 lines': 1, 'screens of 12 lines': 1, 'longest surname': 6,
                                    'clubs filling the field': 0, 'pages shown alone': 4}
    full = [('X', 'Y', 'Crewe Alexandra', 'Manchester City')]
    mixed = [(page(full), 'a'), (edit(page(LINES), 25, 1, 'a message'), 'b'), (edit(edit(page(LINES), 17, 13, '┌──┐'), 24, 13, '└──┘'), 'c')]
    counts, bad = check.invariants(mixed)
    assert bad == [] and counts['clubs filling the field'] == 2 and counts['pages shown alone'] == 1
    assert counts['pages under a dialog on the rows 25 ... 25'] == 1 and counts['pages under a dialog on the rows 17 ... 24'] == 1 and counts['longest surname'] == 8


def test_a_bad_screen_is_reported_with_its_file_and_its_first_error():
    text = edit(page(LINES), 4, 30, 'X')
    counts, bad = check.invariants([(text, 'runs/x/step-1.json')])
    assert counts == {} and bad == [('runs/x/step-1.json', check.explain(text)[0])]
    counts, bad = check.invariants([(page([('X', 'Y', 'A', 'A')]), 'runs/y/step-2.json')])
    assert counts == {} and bad == [('runs/y/step-2.json', 'a player moves to his own club')]


# ---------------------------------------------------------------- the committed screens

def test_the_committed_screens_are_all_drawn_exactly():
    sc = check.corpus_screens()
    counts, bad = check.invariants(sc)
    assert bad == [] and len(sc) == 59 and counts == json.loads(REC.read_text())['counts']
    assert counts['lines'] == 142 and counts['longest surname'] == 10 and counts['pages shown alone'] == 49


def test_the_corpus_reads_a_screen_of_25_lines_whose_first_row_is_the_title(tmp_path, monkeypatch):
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    runs = tmp_path / 'runs/T1'
    runs.mkdir(parents=True)
    text = page(LINES)
    (runs / 'step-0001.json').write_text(json.dumps({'text': text}))
    (runs / 'step-0002.json').write_text(json.dumps({'text': text.rsplit('\n', 1)[0]}))                   # 24 lines
    (runs / 'step-0003.json').write_text(json.dumps({'text': text.replace('TRANSFER─NEWS', 'TRANSFER─NEW5')}))
    (runs / 'step-0004.json').write_text(json.dumps(['TRANSFER NEWS', 'text']))
    (runs / 'step-0005.json').write_text(json.dumps({'TRANSFER NEWS': 1}))
    (runs / 'step-0006.json').write_text(json.dumps({'text': text}))                                       # a duplicate
    (runs / 'step-0007.json').write_text(json.dumps({'text': '\n' + text.split('\n', 1)[1]}))             # the first row blank
    assert check.corpus_screens() == [(text, 'runs/T1/step-0001.json')]


def test_the_record_holds_the_counts_and_no_name():
    rec = json.loads(REC.read_text())
    assert rec['task'] == 'T223' and rec['counts']['screens'] == 59
    assert not any(k in REC.read_text() for k in ('Thompson', 'Bolton', 'Milan', 'Sevilla'))
