"""T220 (F217): the league table and the European Cup group tables: the stored screens, the rows and the ten columns, the arithmetic and the order, as the committed screens show them."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t220_check", ROOT / "runs/T220/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T220/table-r0001.json'


def mk(name, hw, hd, hl, aw, ad, al, f, a):
    """A row of the table: the games and the points from the six results."""
    return name, {'P': hw + hd + hl + aw + ad + al, 'HW': hw, 'HD': hd, 'HL': hl, 'AW': aw, 'AD': ad, 'AL': al, 'F': f, 'A': a, 'PTS': 2 * (hw + aw) + hd + ad}


def league(n=16):
    """n rows in the order of the table whose home and away columns do not cross-check unless the rows are complete: rows are only used for drawing here."""
    return [mk(f'Club {k}', 10 - k // 2, 1, 1, 6 - k // 3, 1, 2, 60 - 3 * k, 20 + 2 * k) for k in range(n)]


def screen(lines):
    return '\n'.join(lines)


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_and_the_tables_are_pinned():
    assert check.listing_errors() == [] and check.table_errors() == []
    assert len(check.CITED) == 636 and len(check.TABLE_SHAS) == 5
    assert {c[0] for c in check.CITED} == {'seg_01EF_06.asm', 'seg_01EF_07.asm', 'seg_1B55_02.asm', 'seg_232A_01.asm'}


def test_a_changed_instruction_or_table_is_refused(monkeypatch):
    name, addr, text = check.CITED[100]
    monkeypatch.setattr(check, 'CITED', [(name, addr, text + ' ')])
    assert check.listing_errors() == [f'{name} {addr}: {text} ']
    monkeypatch.setitem(check.TABLE_SHAS, (0x2BC, 2), '0' * 64)
    assert check.table_errors() == ['DS:2BC']


# ---------------------------------------------------------------- the columns

def test_the_record_bytes_of_the_ten_columns():
    assert [(k, off, w, end) for k, off, w, end in check.FIELDS] == [
        ('P', 0, 1, 26), ('HW', 2, 1, 31), ('HD', 4, 1, 36), ('HL', 6, 1, 41), ('AW', 3, 1, 46), ('AD', 5, 1, 51), ('AL', 7, 1, 56), ('F', 8, 2, 62), ('A', 10, 2, 68), ('PTS', 1, 1, 74)]
    assert sorted(off for _, off, w, _ in check.FIELDS for off in range(off, off + w)) == list(range(12)) and len({k for k, _, _, _ in check.FIELDS}) == 10      # the 12 bytes of the record, each once


def test_the_stored_screens_hold_the_separators_of_the_columns():
    league = check.template(0x7766)
    assert [i + 1 for i, c in enumerate(league[3]) if c == '│'] == [2, 5] + list(check.SEPS)
    assert all(check.SEPS[k] < end < check.SEPS[k + 1] for k, (_, _, _, end) in enumerate(check.FIELDS))
    groups = check.template(0x5666)
    assert [i + 1 for i, c in enumerate(groups[7]) if c == '│'] == [5] + list(check.SEPS)
    assert league[2] == ' ┌──┬─────────────────┬──P─┬─HW─┬─HD─┬─HL─┬─AW─┬─AD─┬─AL─┬───F─┬───A─┬─PTS─┐'
    assert [league[2 + k][2:4].strip() for k in range(1, 17)] == [str(k) for k in range(1, 17)] and league[19].startswith(' └──┴') and league[1] == ''


def test_the_group_tables_start_at_two_rows_of_the_table():
    assert check.GROUP_FIRST == {'A': 8, 'B': 17} and check.GROUP_SIZE == 4
    groups = check.template(0x5666)
    assert groups[1].strip() == 'EUROPEAN CUP GROUP STAGE' and groups[5].strip() == 'GROUP A' and groups[14].strip() == 'GROUP B'
    assert groups[2].strip() == 'Group A winner plays group B winner in final'
    assert groups[6] == groups[15] and groups[11] == groups[20] and groups[11].startswith('    └')


def test_the_prompt_rows():
    assert check.template(0x4EDA)[24] == ' ' * 32 + 'press any key'
    assert check.template(0x6C6C)[24] == ' ◄┘,↓-next Del,↑-last' + ' ' * 37 + 'F5-Print-out Esc-exit'
    assert check.PROMPTS == {'any key': 0x4EDA, 'browse': 0x6C6C} and len(check.template(0x6C6C)[24]) == 79


# ---------------------------------------------------------------- the drawing

def test_a_row_is_a_dashed_name_and_ten_right_aligned_numbers():
    cv = check.Canvas(check.template(0x7766))
    check.draw_row(cv, 4, 'Ajax', mk('x', 12, 2, 0, 9, 1, 4, 67, 30)[1])
    assert cv.lines()[3] == ' │ 1│ Ajax----------- │ 28 │ 12 │  2 │  0 │  9 │  1 │  4 │  67 │  30 │  45 │'
    cv = check.Canvas(check.template(0x7766))
    check.draw_row(cv, 19, 'Eendracht Aalst', mk('x', 0, 0, 12, 1, 3, 10, 123, 456)[1])
    assert cv.lines()[18] == ' │16│ Eendracht Aalst │ 26 │  0 │  0 │ 12 │  1 │  3 │ 10 │ 123 │ 456 │   5 │'


def test_a_league_screen_is_the_stored_screen_the_title_the_rows_and_the_prompt():
    lines = check.draw_league('PREMIER LEAGUE', league(), 'any key')
    assert len(lines) == 25 and lines[0] == '' and lines[1] == ' ' * 6 + 'PREMIER LEAGUE' and lines[2] == check.template(0x7766)[2]
    assert lines[3].startswith(' │ 1│ Club 0') and lines[18].startswith(' │16│ Club 15') and lines[19].startswith(' └──┴')
    assert lines[24] == ' ' * 32 + 'press any key'
    assert check.draw_league('DIVISION ONE', league(3), 'browse')[24] == check.template(0x6C6C)[24]
    short = check.draw_league('PREMIER LEAGUE', league(3), 'any key')
    assert short[3].startswith(' │ 1│ Club 0') and short[5].startswith(' │ 3│ Club 2') and short[6] == check.template(0x7766)[6]       # an empty row is the template's


def test_a_group_screen_has_its_rows_in_the_two_groups():
    rows = league(4)
    lines = check.draw_groups({'A': rows, 'B': rows[:2]}, 'any key')
    assert lines[7].startswith('    │ Club 0') and lines[10].startswith('    │ Club 3') and lines[16].startswith('    │ Club 0') and lines[17].startswith('    │ Club 1') and lines[18] == check.template(0x5666)[18]
    assert lines[24] == ' ' * 32 + 'press any key'
    assert check.draw_groups({'A': [], 'B': []}, None)[24] == ''
    assert check.draw_groups({'A': [], 'B': []}, None)[:24] == check.template(0x5666)[:24]


# ---------------------------------------------------------------- the parse

def test_a_row_is_parsed_back():
    line = ' │ 1│ Ajax----------- │ 28 │ 12 │  2 │  0 │  9 │  1 │  4 │  67 │  30 │  45 │'
    name, values = check.parse_row(line)
    assert name == 'Ajax' and values == {'P': 28, 'HW': 12, 'HD': 2, 'HL': 0, 'AW': 9, 'AD': 1, 'AL': 4, 'F': 67, 'A': 30, 'PTS': 45}
    assert check.parse_row(' │ 1│ Eendracht Aalst │ 28 │ 12 │  2 │  0 │  9 │  1 │  4 │ 167 │ 130 │ 145 │')[0] == 'Eendracht Aalst'
    assert check.parse_row(' │ 1│ Q.P.R---------- │ 28 │ 12 │  2 │  0 │  9 │  1 │  4 │  67 │  30 │  45 │')[0] == 'Q.P.R'


def test_a_line_that_is_not_a_row_is_refused():
    good = ' │ 1│ Ajax----------- │ 28 │ 12 │  2 │  0 │  9 │  1 │  4 │  67 │  30 │  45 │'
    assert check.parse_row(good) is not None
    for bad in ('', good.replace('Ajax', '    '), good.replace('│ 28 │', '│ x8 │'), good.replace('│ 28 │', '│    │'), good[:60], good.replace('│  45 │', '│  4 5│'),
                good.replace('│  67 │', '│ 6 7 │'), good[:70] + '    │'):
        assert check.parse_row(bad) is None, bad
    assert check.parse_rows(['', good, good, ' stray', good], 2, 5) == [check.parse_row(good)] * 2
    assert check.parse_rows([good] * 3, 1, 2) == [check.parse_row(good)] * 2 and check.parse_rows([''], 1, 4) == []


# ---------------------------------------------------------------- the rules of the rows

def test_the_goal_difference_is_a_signed_byte():
    assert [check.s8(x) for x in (0, 5, 127, 128, 255, 256, -1, -129, 300)] == [0, 5, 127, -128, -1, 0, -1, 127, 44]


def test_the_games_and_the_points_of_a_row():
    assert check.row_errors(mk('x', 12, 2, 0, 9, 1, 4, 67, 30)[1]) == []
    v = dict(mk('x', 12, 2, 0, 9, 1, 4, 67, 30)[1])
    assert check.row_errors({**v, 'P': 27}) == ['P'] and check.row_errors({**v, 'PTS': 44}) == ['PTS'] and check.row_errors({**v, 'P': 1, 'PTS': 1}) == ['P', 'PTS']
    assert check.row_errors({**v, 'PTS': 3 * (v['HW'] + v['AW']) + v['HD'] + v['AD']}) == ['PTS']        # a win is worth two points


def test_the_order_of_a_table():
    a, b, c = (mk('x', 12, 2, 0, 9, 1, 4, 67, 30)[1], mk('x', 12, 2, 0, 9, 1, 4, 60, 30)[1], mk('x', 12, 2, 0, 9, 1, 4, 60, 20)[1])
    assert check.order_key(a) == (45, 37, 67) and check.order_key(c) == (45, 40, 60)
    assert check.order_key(c) > check.order_key(b) and check.order_key(a) > check.order_key(b)
    wrap = {**a, 'F': 200, 'A': 0}
    assert check.order_key(wrap)[1] == -56 and check.order_key(wrap) < check.order_key(a)       # F41: only the low byte of the difference counts


def test_the_totals_of_a_complete_table():
    pair = [mk('a', 1, 0, 0, 0, 0, 0, 2, 1), mk('b', 0, 0, 0, 0, 0, 1, 1, 2)]
    assert check.totals_hold(pair)
    assert not check.totals_hold([pair[0], mk('b', 0, 0, 0, 0, 0, 1, 1, 3)])
    assert not check.totals_hold([pair[0], mk('b', 0, 0, 0, 0, 1, 0, 1, 2)])
    assert not check.totals_hold([pair[0], mk('b', 0, 0, 1, 0, 0, 0, 1, 2)])
    assert not check.totals_hold([pair[0], mk('b', 0, 1, 0, 0, 0, 0, 1, 2)])


# ---------------------------------------------------------------- explanation

def test_a_league_screen_is_explained_and_a_group_screen_too():
    lines = check.draw_league('PREMIER LEAGUE', league(), 'browse')
    family, title, prompt, rows = check.explain(screen(lines))
    assert (family, title, prompt) == ('league', 'PREMIER LEAGUE', 'browse') and rows == league()
    family, title, prompt, groups = check.explain(screen(check.draw_groups({'A': league(4), 'B': league(2)}, 'any key')))
    assert (family, title, prompt) == ('groups', None, 'any key') and groups == {'A': league(4), 'B': league(2)}
    family, _, prompt, groups = check.explain(screen(check.draw_groups({'A': league(4), 'B': []}, None)))
    assert family == 'groups' and prompt is None and groups['B'] == []


def test_a_screen_the_routines_do_not_draw_is_refused():
    good = check.draw_league('PREMIER LEAGUE', league(), 'any key')
    assert check.explain(screen(good)) is not None
    for mutate in (
        lambda ls: ls[:1] + [ls[1][1:]] + ls[2:],                                    # the title one cell to the left (it starts at the column 7)
        lambda ls: ls[:1] + [''] + ls[2:],                                           # no title
        lambda ls: ls[:2] + [ls[2].replace('HW', 'HX')] + ls[3:],                    # the header
        lambda ls: ls[:4] + [ls[4].replace('│ 2│', '│ 3│')] + ls[5:],                # a position number
        lambda ls: ls[:19] + ['stray'] + ls[20:],                                    # text under the table
        lambda ls: ls[:23] + ['stray'] + ls[24:],                                    # text above the prompt
        lambda ls: ls[:24] + [ls[24].replace('press', 'prexx')],                     # the prompt
        lambda ls: ls[:24] + [''],                                                   # no prompt
        lambda ls: ls + ['extra'],                                                   # a 26th line
        lambda ls: ls[:5] + [ls[5].replace('│ 20 │', '│  20│', 1)] + ls[6:],        # a separator moved
    ):
        bad = mutate(list(good))
        assert bad != good and check.explain(screen(bad)) is None, screen(bad)
    assert check.explain('') is None and check.explain('x\ny') is None


def test_a_name_is_data_and_a_row_may_be_missing():
    good = check.draw_league('PREMIER LEAGUE', league(), 'any key')
    renamed = list(good)
    renamed[3] = renamed[3].replace('Club 0---------', 'Wimbledon------')
    assert check.explain(screen(renamed))[3][0][0] == 'Wimbledon'
    short = check.explain(screen(check.draw_league('DIVISION ONE', league(5), 'any key')))
    assert short[1] == 'DIVISION ONE' and len(short[3]) == 5


def test_a_number_that_is_not_right_aligned_is_refused():
    good = check.draw_league('PREMIER LEAGUE', league(), 'any key')
    assert good[3][22:28] == '│ 21 │'
    bad = list(good)
    bad[3] = good[3][:23] + '21  ' + good[3][27:]            # left-aligned in the cell
    assert bad != good and check.explain(screen(bad)) is None
    bad[3] = good[3][:23] + '  21' + good[3][27:]            # one cell to the right
    assert bad != good and check.explain(screen(bad)) is None


def test_the_prompt_decides_the_family_of_the_league_screen():
    assert check.explain(screen(check.draw_league('X', league(), 'any key')))[2] == 'any key'
    assert check.explain(screen(check.draw_league('X', league(), 'browse')))[2] == 'browse'
    # a group screen carries no prompt row when its argument is 0; a league screen always has one
    no_prompt = check.draw_league('X', league(), 'any key')[:24]
    assert check.explain(screen(no_prompt)) is None


# ---------------------------------------------------------------- the corpus

def test_the_corpus_is_the_table_screens_of_the_step_records(tmp_path, monkeypatch):
    runs = tmp_path / 'runs' / 'x'
    runs.mkdir(parents=True)
    table = screen(check.draw_league('PREMIER LEAGUE', league(), 'any key'))
    (runs / 'step-0001.json').write_text(json.dumps({'text': table}))
    (runs / 'step-0002.json').write_text(json.dumps({'text': table}))                          # the same screen
    (runs / 'step-0003.json').write_text(json.dumps({'text': table.replace('Club 3', 'Club 7')}))
    (runs / 'step-0004.json').write_text(json.dumps({'text': 'HW but not a table'}))
    (runs / 'step-0005.json').write_text(json.dumps(['HW']))
    (runs / 'step-0006.json').write_text(json.dumps({'note': 'HW'}))
    (runs / 'other.json').write_text(json.dumps({'text': table}))
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    got = check.corpus_screens()
    assert [f for _, f in got] == ['runs/x/step-0001.json', 'runs/x/step-0003.json'] or [f for _, f in got] == ['runs/x/step-0003.json', 'runs/x/step-0001.json']


def test_every_committed_table_screen_is_drawn_by_the_routines():
    screens = check.corpus_screens()
    assert len(screens) == 40
    counts, bad = check.invariants(screens)
    assert bad == [] and counts['screens'] == 40 and counts['league screens'] == 34 and counts['groups screens'] == 6
    assert counts['tables'] == 46 and counts['tables obeying the rules'] == 46 and counts['complete tables'] == 46 and counts['rows'] == 34 * 16 + 12 * 4
    assert counts['prompt browse'] == 4 and counts['prompt any key'] == 36


def test_the_record_holds_the_counts():
    rec = json.loads(REC.read_text())
    counts, bad = check.invariants(check.corpus_screens())
    assert rec['task'] == 'T220' and rec['counts'] == counts and bad == []


def test_a_table_that_breaks_a_rule_is_reported():
    a, b = mk('a', 3, 0, 0, 0, 0, 0, 3, 0), mk('b', 0, 0, 0, 0, 0, 3, 0, 3)
    blank = [mk(f'c{k}', 0, 0, 0, 0, 0, 0, 0, 0) for k in range(14)]
    ok = check.draw_league('PREMIER LEAGUE', [a] + blank + [b], 'any key')
    counts, bad = check.invariants([(screen(ok), 'ok')])
    assert bad == [] and counts['tables obeying the rules'] == 1 and counts['complete tables'] == 1
    for name, rows in (
        ('P', [('a', {**a[1], 'P': 4})] + blank + [b]),
        ('PTS', [('a', {**a[1], 'PTS': 7})] + blank + [b]),
        ('order', [b] + blank + [a]),
        ('totals', [mk('a', 3, 0, 0, 0, 0, 0, 4, 0)] + blank + [b]),
    ):
        counts, bad = check.invariants([(screen(check.draw_league('PREMIER LEAGUE', rows, 'any key')), name)])
        assert bad == [name] and counts['tables obeying the rules'] == 0, name
    counts, bad = check.invariants([('not a table', 'x')])
    assert bad == ['x'] and counts == {}
    short = check.invariants([(screen(check.draw_league('DIVISION ONE', [a, b], 'any key')), 's')])
    assert short[1] == [] and short[0]['complete tables'] == 0 and short[0]['tables obeying the rules'] == 1       # a part of a table is checked for its rows and order, not its totals


def test_a_title_may_begin_with_a_space_it_is_data():
    lines = check.draw_league(' PREMIER LEAGUE', league(), 'any key')
    assert check.explain(screen(lines))[1] == ' PREMIER LEAGUE'


def test_the_corpus_reads_a_screen_of_seven_lines(tmp_path, monkeypatch):
    runs = tmp_path / 'runs' / 'x'
    runs.mkdir(parents=True)
    seven = '\n'.join(check.template(0x5666)[:7])
    assert 'P─┬─HW─┬─HD' in seven.split('\n')[6]
    (runs / 'step-0001.json').write_text(json.dumps({'text': seven}))
    (runs / 'step-0002.json').write_text(json.dumps({'text': '\n'.join(check.template(0x5666)[:6])}))        # the header's row is the seventh
    (runs / 'step-0003.json').write_text(json.dumps({'text': 'HW\n\n\n\n\n'}))        # six lines: no seventh line to read
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    assert [f for _, f in check.corpus_screens()] == ['runs/x/step-0001.json']
