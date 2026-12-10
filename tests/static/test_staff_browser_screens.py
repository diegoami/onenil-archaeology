"""T221 (F218): the staff browser: the stored screen, the list of 20, the panel (name, country, rating, teams, cost, bonus), the footer and the message bars, as the committed screens show them."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t221_check", ROOT / "runs/T221/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T221/staff-r0001.json'
NAMES = [f'{chr(65 + k)} Name{k}' for k in range(20)]
ANCHOR = ROOT / 'runs/T137/session-r0002/step-0224.json'      # T Ivic, an Assistant of Porto at 928 a game


def make(role=1, selected=3, team='Porto', previous=None, country='ENGLAND', cost=928, own=False, message=None, names=NAMES):
    """A screen as the routines draw it, with the record's highlighted cells: (the text, the highlighted)."""
    lines = check.draw(role, names, team, previous, country, cost, own, selected, message)
    row = check.LIST_FIRST + selected
    cells = check.cells([l.ljust(80) for l in lines], row, 11, 76) if row in (15, 17) else names[selected]
    return '\n'.join(lines), [[1, check.role_name(role).strip()], [row - 1, cells]]


def edit(screen, row, col, text):
    """The screen with the cells of the row (1-based) from the column replaced."""
    lines = [l.ljust(80) for l in screen.split('\n')]
    line = lines[row - 1]
    lines[row - 1] = (line[:col - 1] + text + line[col - 1 + len(text):]).rstrip()
    return '\n'.join(lines)


def errors(screen, hl):
    return check.explain(screen, hl)


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_the_strings_and_the_tables_are_pinned():
    assert check.listing_errors() == [] and check.pstr_errors() == [] and check.table_errors() == []
    assert len(check.CITED) == 1088 and len(check.PSTRS) == 9 and len(check.TABLE_SHAS) == 8
    assert {c[0] for c in check.CITED} == {'seg_01EF_04.asm', 'seg_01EF_05.asm', 'seg_06E8_01.asm', 'seg_1B55_02.asm', 'seg_1B55_03.asm', 'seg_24BC_01.asm', 'seg_26C9_02.asm', 'seg_26C9_03.asm', 'seg_232A_01.asm'}


def test_a_changed_instruction_string_or_table_is_refused(monkeypatch):
    name, addr, text = check.CITED[100]
    monkeypatch.setattr(check, 'CITED', [(name, addr, text + ' ')])
    assert check.listing_errors() == [f'{name} {addr}: {text} ']
    monkeypatch.setattr(check, 'PSTRS', [('seg_01EF_05.asm', '3372', 'SACKS')])
    assert check.pstr_errors() == ["seg_01EF_05.asm 3372: pstr 'SACKS'"]
    monkeypatch.setitem(check.TABLE_SHAS, (0xF10, 16), '0' * 64)
    assert check.table_errors() == ['DS:F10']


# ---------------------------------------------------------------- the roles, the cost, the bonus, the rating

def test_the_roles_their_names_their_bases_and_their_cycle():
    assert [check.role_name(r) for r in check.ROLES] == [' Assistants ', ' Physios ', ' Scouts ']
    assert [check.base(r) for r in check.ROLES] == [8, 4, 4]
    assert [check.next_role(r) for r in check.ROLES] == [2, 3, 1]
    assert [check.previous_role(r) for r in check.ROLES] == [3, 1, 2]


def test_the_cost_is_the_level_times_the_base_and_the_bonus_is_58_times_it_or_nothing():
    assert [check.cost_of(r, 116) for r in check.ROLES] == [928, 464, 464]
    assert check.bonus_of(928, True) == 53824 == 58 * 928
    assert check.bonus_of(928, False) == 0 and check.bonus_of(0, True) == 0


@pytest.mark.parametrize('role, level, word', [(1, 116, 'Good'), (1, 126, 'Useful'), (3, 56, 'Fair'), (1, 1, check.rating_word(1, 1)), (1, 176, check.rating_word(1, 200))])
def test_the_rating_of_a_level(role, level, word):
    assert check.rating_word(role, level) == word
    assert word[0].isupper()


def test_the_rating_follows_the_levels_in_steps_of_8_for_the_role_1_and_of_16_for_the_others_and_is_capped_at_176():
    for role, step in ((1, 8), (2, 16), (3, 16)):
        blocks = [check.rating_word(role, level) for level in range(1, 177, step)]
        assert len(blocks) == 176 // step and len(set(blocks)) > 5
        assert all(check.rating_word(role, level) == blocks[(level - 1) // step] for level in range(1, 177))
    assert all(check.rating_word(role, level) == check.rating_word(role, 176) for role in check.ROLES for level in (177, 200, 255))
    assert check.rating_word(1, 1) != check.rating_word(1, 176) and check.rating_word(2, 1) != check.rating_word(2, 176) and check.rating_word(3, 1) != check.rating_word(3, 176)


def test_the_words_of_the_ratings_are_capitalised_at_the_first_letter_only():
    words = {check.rating_word(r, l) for r in check.ROLES for l in range(1, 177)}
    assert 'Good' in words and 'Fair' in words and len(words) > 20
    assert all(w[0] == w[0].upper() for w in words)
    assert check.rating_word(1, 116) == 'Good' and 'good' not in words


def test_the_countries_are_the_129_entries_of_the_table():
    assert check.COUNTRIES == 129 and check.country(0) == 'UNKNOWN' and check.country(1) == 'ALBANIA'
    assert all(check.country(k) == check.country(k).upper() and check.country(k) for k in range(check.COUNTRIES))


# ---------------------------------------------------------------- the numbers

@pytest.mark.parametrize('n', [0, 7, 99, 100, 999, 1000, 1008, 9999, 12345, 53824, 123456, 1234567, 99999999])
def test_the_grouping_is_the_comma_every_three_digits(n):
    assert check.group(str(n)) == f'{n:,}'


def test_a_minus_sign_is_not_grouped_off():
    assert check.group('-123') == '-123' and check.group('-1234') == '-1,234' and check.group('-123456') == '-123,456'


def test_a_number_is_drawn_two_cells_a_digit_from_the_column_76_with_the_comma_to_the_right_of_the_next_digit():
    cv = check.Canvas(check.template(0x6CC2))
    check.draw_number(cv, 15, 928)
    check.draw_number(cv, 17, 53824)
    lines = cv.lines()
    assert [lines[14][c - 1] for c in (72, 74, 76)] == ['9', '2', '8'] and lines[14][68] == '│' and lines[14][69] == ' '      # the cell of a digit not drawn stays blank
    assert [lines[16][c - 1] for c in (68, 70, 71, 72, 74, 76)] == ['5', '3', ',', '8', '2', '4']
    assert lines[16][66] == '│' and lines[16][72] == '│' and lines[16][74] == '│'      # the borders between the digits stay


def test_reading_a_number_back_is_the_inverse():
    for n in (0, 8, 928, 1008, 53824, 123456):
        cv = check.Canvas(check.template(0x6CC2))
        check.draw_number(cv, 15, n)
        assert check.read_number(cv.lines(), 15) == (n, f'{n:,}')
    assert check.read_number(check.Canvas(check.template(0x6CC2)).lines(), 15) is None


# ---------------------------------------------------------------- the screen

def test_the_screen_of_an_anchor_is_drawn_exactly_and_the_stored_screen_is_the_frame():
    d = json.loads(ANCHOR.read_text())
    assert check.explain(d['text'], d['highlighted']) == []
    lines = check.draw(1, [l[10:23].strip() for l in d['text'].split('\n')[3:23]], 'Porto', None, 'YUGOSLAVIA', 928, False, 16)
    assert lines == d['text'].split('\n')
    frame = check.template(0x6CC2)
    assert frame[1].strip() == 'Currently viewing :' and frame[2].strip() == '┌──────────────┐' and frame[24] == ''
    assert check.template(0x6322)[24].strip() == 'Esc-exit'


def test_a_drawn_screen_reads_back_as_drawn_for_each_role_and_each_position():
    for role in check.ROLES:
        for selected in (0, 3, 11, 13, 19):
            assert errors(*make(role=role, selected=selected)) == []


def test_the_role_is_the_title_at_61_and_the_other_two_are_the_footer_at_43():
    screen, hl = make(role=2)
    lines = screen.split('\n')
    assert lines[1].endswith('Currently viewing :  Physios') and lines[20].endswith('INS- Scouts') and lines[21].endswith('DEL- Assistants')
    assert lines[1].index('Physios') == 61 and lines[20].index('Scouts') == 43 and lines[21].index('Assistants') == 43


def test_the_list_holds_the_initial_at_the_column_11_and_the_surname_at_the_13_on_the_rows_4_to_23():
    screen, hl = make()
    lines = screen.split('\n')
    assert [(l[10], l[12:].split()[0]) for l in lines[3:23]] == [(n[0], n[2:]) for n in NAMES]


def test_the_panel_is_right_aligned_to_the_column_75_with_the_initial_before_the_surname():
    screen, hl = make(selected=3, country='THE NETHERLANDS')
    lines = screen.split('\n')
    assert lines[4][:75].endswith('D Name3') and lines[6][:75].endswith('THE NETHERLANDS') and lines[6][75] == ' '


def test_a_team_is_over_a_dashed_field_of_15_and_none_and_unemployed_are_plain():
    screen, hl = make(team='Roda', previous='Bristol City')
    lines = screen.split('\n')
    assert lines[10][59:75] == ' ' + '-' * 11 + 'Roda' and lines[12][59:75] == ' ' + '---' + 'Bristol City'
    screen, hl = make(team=None, previous=None)
    lines = screen.split('\n')
    assert lines[10][:75].endswith('  Unemployed') and lines[12][:75].endswith('  None') and '-' not in lines[10][59:] and '-' not in lines[12][59:]


def test_an_unemployed_staff_has_a_bonus_of_nothing_and_the_zero_is_drawn():
    screen, hl = make(team=None, cost=464, role=2)
    lines = screen.split('\n')
    assert lines[16][75] == '0' and lines[16][73] == ' '
    assert errors(screen, hl) == []


def test_the_sack_replaces_the_hire_and_the_name_follows_at_49():
    screen, hl = make(selected=5, own=True)
    assert screen.split('\n')[22].endswith('◄┘ - SACK Name5') and errors(screen, hl) == []
    screen, hl = make(selected=5)
    assert screen.split('\n')[22].endswith('◄┘ - Hire Name5') and screen.split('\n')[22].index('Name5') + 1 == 49


def test_the_list_may_be_shorter_than_twenty_and_a_blank_row_is_not_selectable():
    names = NAMES[:12] + [''] * 8
    screen, hl = make(selected=4, names=names)
    assert errors(screen, hl) == [] and screen.split('\n')[15][10:23].strip() == ''
    hl2 = [hl[0], [check.LIST_FIRST + 14 - 1, '']]
    assert errors(screen, hl2) and 'highlighted' in errors(screen, hl2)[0]


def test_the_highlight_of_a_digit_row_runs_to_the_last_digit():
    for selected, row in ((11, 15), (13, 17)):
        screen, hl = make(selected=selected)
        assert hl[1][0] == row - 1 and hl[1][1].startswith(f'{chr(65 + selected)} Name{selected}') and hl[1][1] != NAMES[selected]
        assert errors(screen, hl) == []
        hl[1][1] = NAMES[selected]
        assert errors(screen, hl) and 'highlighted entry' in errors(screen, hl)[0]


# ---------------------------------------------------------------- the refusals

def test_a_wrong_rating_a_wrong_bonus_or_a_wrong_cost_is_refused():
    screen, hl = make()
    assert any('row 9' in e for e in errors(edit(screen, 9, 70, 'Fair'), hl))
    assert any('row 17' in e for e in errors(edit(screen, 17, 76, '5'), hl))
    assert errors(edit(edit(screen, 15, 74, '3'), 15, 76, '6'), hl) and any('row 17' in e for e in errors(edit(edit(screen, 15, 74, '3'), 15, 76, '6'), hl))       # 936 is a cost of the role, its bonus is not 53824
    assert errors(edit(screen, 15, 76, '9'), hl) == ['cost 929 is not a multiple of 8']
    assert errors(edit(screen, 15, 72, ' '), hl) and errors(edit(screen, 15, 72, '0'), hl)
    screen, hl = make(cost=1008)
    assert errors(edit(screen, 15, 76, '9'), hl) == ['cost 1009 is not a multiple of 8']      # the number, not its digits' text


def test_a_misplaced_comma_or_a_missing_one_is_refused():
    screen, hl = make(cost=1008)
    assert errors(screen, hl) == []
    assert errors(edit(screen, 15, 71, '│'), hl) and errors(edit(screen, 15, 71, '.'), hl)


def test_an_unknown_country_or_a_cost_of_level_zero_is_refused():
    screen, hl = make(country='ATLANTIS')
    assert errors(screen, hl) == ["country 'ATLANTIS'"]
    screen, hl = make(cost=0)
    assert 'level 0' in errors(screen, hl)


def test_the_sack_of_an_unemployed_one_is_refused():
    screen, hl = make(team=None, own=True)
    assert errors(screen, hl) == ['SACK of an unemployed one']


def test_a_wrong_dash_a_wrong_footer_or_a_wrong_prompt_is_refused():
    screen, hl = make(team='Roda')
    assert errors(edit(screen, 11, 63, ' '), hl) == ["team ' --------Roda'"]
    assert any('row 11' in e for e in errors(edit(screen, 11, 72, 'Rida'), hl) + errors(edit(screen, 11, 76, '-'), hl))
    screen, hl = make()
    assert any('row 21' in e for e in errors(edit(screen, 21, 43, ' Scouts  '), hl))
    assert any('row 22' in e for e in errors(edit(screen, 22, 43, ' Physios '), hl))
    assert any('row 25' in e for e in errors(edit(screen, 25, 72, 'Esc-quit'), hl))
    assert any('row 23' in e for e in errors(edit(screen, 23, 44, 'Fire'), hl))


def test_a_wrong_title_a_malformed_entry_or_a_missing_highlight_is_refused():
    screen, hl = make()
    assert errors(edit(screen, 2, 61, ' Managers '), hl)[0].startswith('role ')
    assert errors(edit(screen, 5, 11, 'NName0 x'), hl)[0].startswith('list entry')
    assert errors(edit(screen, 5, 11, 'N  Name0'), hl)[0].startswith('list entry')
    assert errors(screen, None)[0].startswith('highlighted') and errors(screen, [])[0].startswith('highlighted')
    assert errors(screen, [hl[0], [30, 'x']])[0].startswith('highlighted') and errors(screen, [[1, 'Scouts'], hl[1]])[0].startswith('highlighted')
    assert errors(screen, [hl[0], [2, 'x']])[0].startswith('highlighted')


def test_the_selected_entry_must_be_the_panel_name():
    screen, hl = make(selected=3)
    hl[1] = [check.LIST_FIRST + 4 - 1, NAMES[4]]
    assert errors(screen, hl) == ["the highlighted entry 'E Name4' is not the panel name 'D Name3'"]


def test_the_highlighted_row_must_be_a_row_of_the_list():
    screen, hl = make()
    for row0 in (2, 23, 24, 30):          # the rows 3 and 24 are the frame, 25 and 31 are out of it
        assert errors(screen, [hl[0], [row0, 'x']])[0].startswith('highlighted')
    assert errors(screen, [hl[0], [3, 'A Name0']]) == ["the highlighted entry 'A Name0' is not the panel name 'D Name3'"]      # the first row of the list is a row of the list
    assert errors(screen, [hl[0], [22, 'T Name19']]) == ["the highlighted entry 'T Name19' is not the panel name 'D Name3'"]      # and so is the last


def test_the_list_names_may_be_as_short_as_an_initial_and_one_letter_and_as_long_as_13_cells():
    names = ['A B'] + NAMES[1:19] + ['X Abcdefghijk']
    for selected in (0, 19):
        screen, hl = make(selected=selected, names=names)
        assert errors(screen, hl) == [] and screen.split('\n')[3 + selected][10:23].rstrip() == names[selected]
    assert screen.split('\n')[22][10:23] == 'X Abcdefghijk'


def test_a_number_missing_from_the_panel_is_refused():
    screen, hl = make()
    assert errors(edit(screen, 17, 76, ' '), hl) == ['a number is missing'] and errors(edit(screen, 15, 76, '│'), hl) == ['a number is missing']


# ---------------------------------------------------------------- the message bars

def test_the_bars_are_centred_with_the_smaller_share_on_the_left():
    row = check.bar_row('refused', 'Pezzotti')
    assert len(row) == 80 and row.strip() == 'Pezzotti is not interested in joining you : hit any key' and len(row) - len(row.lstrip()) == 12
    row = check.bar_row('agrees', 'Szulc')
    assert row == '■' * 20 + ' Szulc agrees to join you. Okay? (Y/N) ' + '■' * 21
    row = check.bar_row('sack', 'Szulc')
    assert row == '■' * 30 + ' Sack Szulc? (Y/N) ' + '■' * 31 and len(row) == 80


@pytest.mark.parametrize('kind', ['refused', 'agrees', 'sack'])
def test_a_screen_with_a_message_reads_back_and_the_bar_names_the_selected_surname(kind):
    screen, hl = make(selected=5, message=kind)
    assert errors(screen, hl) == [] and check.message_of(screen.split('\n')) == kind
    assert screen.split('\n')[24].count('Name5') == 1 and 'Esc-exit' not in screen.split('\n')[24]
    lines = screen.split('\n')
    lines[24] = lines[24].replace('Name5', 'Name6')
    assert errors('\n'.join(lines), hl)


def test_the_prompt_row_is_none_of_the_bars():
    screen, hl = make()
    assert check.message_of(screen.split('\n')) == 'none'


# ---------------------------------------------------------------- the committed screens

def test_the_committed_screens_are_all_drawn_exactly_and_counted():
    screens = check.corpus_screens()
    counts, bad = check.invariants(screens)
    assert bad == [] and len(screens) == 1002
    assert counts == json.loads(REC.read_text())['counts']
    assert counts['role 1'] + counts['role 2'] + counts['role 3'] == 1002 and counts['employed'] + counts['unemployed'] == 1002
    assert counts['message agrees'] == 1 and counts['message refused'] == 3 and counts['message sack'] == 1 and counts['own staff (SACK)'] == 7


def test_the_corpus_reads_a_screen_of_25_lines_that_says_currently_viewing(tmp_path, monkeypatch):
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    runs = tmp_path / 'runs/T1'
    runs.mkdir(parents=True)
    good = '\n'.join([''] + ['                                        Currently viewing :  Scouts'] + [''] * 23)
    (runs / 'step-0001.json').write_text(json.dumps({'text': good, 'highlighted': [[1, 'Scouts']]}))
    (runs / 'step-0002.json').write_text(json.dumps({'text': good.rsplit('\n', 1)[0], 'highlighted': None}))       # 24 lines
    (runs / 'step-0003.json').write_text(json.dumps({'text': good.replace('Currently', 'Presently'), 'highlighted': None}))
    (runs / 'step-0004.json').write_text(json.dumps([1, 2]))
    (runs / 'step-0005.json').write_text(json.dumps({'text': good, 'highlighted': [[1, 'Scouts']]}))       # a duplicate
    (runs / 'step-0006.json').write_text(json.dumps({'text': good, 'highlighted': [[1, 'Scouts'], [5, 'x']]}))       # the same text with other highlighted cells
    (runs / 'step-0007.json').write_text(json.dumps(['Currently viewing', 'text']))       # a list that holds the words
    (runs / 'step-0008.json').write_text(json.dumps({'Currently viewing': 1}))            # a record without a text
    screens = check.corpus_screens()
    assert [(hl, f) for _, hl, f in screens] == [([[1, 'Scouts']], 'runs/T1/step-0001.json'), ([[1, 'Scouts'], [5, 'x']], 'runs/T1/step-0006.json')]


def test_a_bad_screen_is_reported_with_its_file_and_its_first_error():
    screen, hl = make(country='ATLANTIS')
    screen = edit(screen, 9, 70, 'Fair')
    counts, bad = check.invariants([(screen, hl, 'runs/x/step-1.json')])
    assert bad == [('runs/x/step-1.json', check.explain(screen, hl)[0])] and bad[0][1] == "country 'ATLANTIS'"
    assert counts == {'screens': 1, 'rating words': 0}
    good = make()
    counts, bad = check.invariants([(good[0], good[1], 'a')])
    assert bad == [] and counts['screens'] == 1 and counts['role 1'] == 1 and counts['message none'] == 1 and counts['employed'] == 1 and counts['for hire'] == 1


def test_the_record_holds_the_counts_and_no_name():
    rec = json.loads(REC.read_text())
    assert rec['task'] == 'T221' and rec['counts']['screens'] == 1002
    assert not any(k in REC.read_text() for k in ('Ivic', 'Porto', 'ENGLAND'))
