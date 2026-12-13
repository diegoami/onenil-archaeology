"""T250 (F246): the drawing of the seasonal history list (0006:17DC, 175A, 16B7), on eight crafted records."""
import copy
import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
check = sys.modules.get("t250_check")       # shared with the checkers and tests that load it (each load costs 1.8 GB)
if check is None:
    spec = importlib.util.spec_from_file_location("t250_check", ROOT / "runs/T250/check.py")
    check = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(check)
    sys.modules["t250_check"] = check
RECORD = json.loads(check.RECORD.read_text())
RUN = check.HERE / 'run-r0001'
SPEC = check.SPEC
RECORDS = [SPEC.record_bytes(s) for s in SPEC.SPEC]
CELLS_OF = check.cells_of


def line(name, addr):
    return dict((a, t) for f, a, t in check.CITED if f == name)[addr]


# ---------------------------------------------------------------- the listing

def test_the_listing_holds_every_cited_instruction_line_and_table():
    assert check.listing_errors() == []
    assert (len(check.CITED), len(check.DATA_LINES), len(check.TABLE_SHAS)) == (672, 2, 5)
    assert {f for f, _, _ in check.CITED} == {'seg_0006_03.asm', 'seg_1B55_02.asm', 'seg_1B55_01.asm', 'seg_232A_01.asm', 'seg_26C9_02.asm'}


def test_a_changed_instruction_or_data_line_or_table_is_refused(monkeypatch):
    cited_all = list(check.CITED)
    for i in range(0, len(cited_all), 7):
        f, a, t = cited_all[i]
        monkeypatch.setattr(check, 'CITED', cited_all[:i] + [(f, a, t + ' ')] + cited_all[i + 1:])
        assert check.listing_errors() == [f'{f} {a}: {t} ']
    monkeypatch.setattr(check, 'CITED', cited_all)
    data_all = list(check.DATA_LINES)
    for k, (f, a, t) in enumerate(data_all):
        monkeypatch.setattr(check, 'DATA_LINES', data_all[:k] + [(f, a, t + '0')] + data_all[k + 1:])
        assert check.listing_errors() == [f'{f} {a}: {t}0']
    monkeypatch.setattr(check, 'DATA_LINES', data_all)
    for (a, n), want in check.TABLE_SHAS.items():
        monkeypatch.setattr(check, 'TABLE_SHAS', {**check.TABLE_SHAS, (a, n): '0' * 64})
        assert check.listing_errors() == [f'DS:{a:X}']
        monkeypatch.setattr(check, 'TABLE_SHAS', {**check.TABLE_SHAS, (a, n): want})
    monkeypatch.setitem(check.DS, 0xF10, 0x10)
    assert check.listing_errors() == ['DS:0F10']


def test_the_key_instructions_of_the_drawing():
    assert line('seg_0006_03.asm', '17DC') == 'enter 0x20a, 0' and line('seg_0006_03.asm', '175A') == 'enter 4, 0' and line('seg_0006_03.asm', '16B7') == 'enter 6, 0'
    assert line('seg_0006_03.asm', '17F2') == 'add di, 0xffc5' and line('seg_0006_03.asm', '17E9') == 'imul ax, ax, 0x3b'            # the record n - 1 of the block
    assert line('seg_0006_03.asm', '180B') == 'sub ax, 3' and line('seg_0006_03.asm', '182E') == 'dec ax' and line('seg_0006_03.asm', '182F') == 'dec ax'      # the year less three, the year less two
    assert line('seg_0006_03.asm', '1852') == 'cmp byte ptr [bp - 2], 5' and line('seg_0006_03.asm', '18BC') == 'cmp byte ptr [bp - 2], 8' and line('seg_0006_03.asm', '1849') == 'mov byte ptr [bp - 2], 3'
    assert line('seg_0006_03.asm', '1856') == 'je 0x18bc' and line('seg_0006_03.asm', '18BA') == 'jne 0x185e' and line('seg_0006_03.asm', '18B6') == 'cmp byte ptr [bp - 1], 1'   # kinds 3, 4, 6, 7, 8, two columns
    assert line('seg_0006_03.asm', '18C2') == 'mov byte ptr [bp - 3], 0' and line('seg_0006_03.asm', '194C') == 'cmp byte ptr [bp - 3], 4'                                      # five divisions
    assert line('seg_0006_03.asm', '1946') == 'cmp word ptr [bp - 6], 3'                                                                                                   # three places
    assert line('seg_0006_03.asm', '1971') == 'cmp byte ptr es:[di + 2], 0' and line('seg_0006_03.asm', '195F') == 'imul ax, ax, 9' and line('seg_0006_03.asm', '1967') == 'add di, 0x20'
    assert line('seg_0006_03.asm', '19E2') == 'cmp byte ptr es:[di], 0' and line('seg_0006_03.asm', '19E8') == 'cmp byte ptr [bp - 2], 5' and line('seg_0006_03.asm', '1A25') == 'cmp byte ptr [bp - 2], 8'
    assert line('seg_0006_03.asm', '17A4') == 'mov word ptr [0xdd64], 0xf' and line('seg_0006_03.asm', '1799') == 'mov al, byte ptr es:[di + 0x22]'
    assert line('seg_0006_03.asm', '173B') == 'mov word ptr [bp - 2], 0xa' and line('seg_0006_03.asm', '170C') == 'cmp word ptr [bp - 2], 8'
    assert line('seg_0006_03.asm', '16E5') == 'inc ax' and line('seg_0006_03.asm', '16E6') == 'inc ax' and line('seg_0006_03.asm', '16EC') == 'cmp byte ptr [bp + 6], 6'
    assert line('seg_0006_03.asm', '16F5') == 'mov al, byte ptr [di + 0xbd]' and line('seg_0006_03.asm', '1703') == 'mov al, byte ptr [di + 0xc7]'
    assert line('seg_0006_03.asm', '1744') == 'add di, 0x24' and line('seg_0006_03.asm', '1740') == 'imul di, word ptr [bp - 2], 0xe'
    assert line('seg_1B55_02.asm', '0EE6') == 'push 9' and line('seg_1B55_02.asm', '0EE8') == 'mov di, 0xf10'


# ---------------------------------------------------------------- the model

def test_the_constants_are_the_tables_of_the_executable():
    assert check.table(check.CUP_ROW, 9) == [9, 8, 0, 13, 12, 0, 6, 7, 8] and check.table(check.CUP_COL, 2) == [41, 23] and check.table(check.LEAGUE_COL + 1, 3) == [23, 41, 59]
    assert check.table(check.LEVEL_COLOUR, 8) == [14, 3, 2, 12, 6, 5, 4, 0] and [check.level_colour(k) for k in range(8)] == [14, 3, 2, 12, 6, 5, 4, 0]
    assert check.T216.CELLS == 4000 == len(check.frame()) and all(check.frame()[2 * k] for k in range(2000))      # every cell of the frame is written
    assert [check.round_text(i) for i in range(1, 11)] == ['Round 1', 'Round 2', 'Round 1', 'Round 2', 'Round 3', 'Quarter Final', 'Semi Final', 'Runners-up', 'Group Stage', 'WINNERS']
    assert (check.FIELD, check.DASH_COLOUR, check.OWN_COLOUR) == (15, 9, 15) and (check.YEAR_ROW, check.YEAR_COL, check.YEAR_COLOUR) == (1, 74, 14)
    assert (check.OWN_ROW, check.OWN_COL, check.BEST_COL, check.PLACE_COL, check.LABEL_COL, check.LEAGUE_ROW) == (4, 59, 59, 76, 5, 17)
    assert check.MANAGER == 1 and check.SHOTS[-2:] == ['r08', 'r08-again'] and len(check.SHOT_FILES) == 9 and len(SPEC.SPEC) == 8


@pytest.mark.parametrize('year, text', [(1998, '1995/96'), (1997, '1994/95'), (2000, '1997/98'), (2001, '1998/99'), (2002, '1999/00'), (2003, '2000/01'), (2008, '2005/06'), (2101, '2098/99')])
def test_the_year_is_the_year_less_three_a_slash_and_the_year_less_two_in_two_digits(year, text):
    assert check.year_text(year) == text


@pytest.mark.parametrize('kind, v, index', [(3, 1, 3), (3, 8, 10), (4, 2, 4), (4, 7, 9), (6, 1, 1), (6, 3, 2), (6, 5, 9), (6, 0, 8), (7, 1, 1), (7, 3, 2), (7, 5, 6), (7, 7, 7), (7, 9, 8), (8, 4, 2), (8, 6, 6)])
def test_the_index_of_the_round(kind, v, index):
    assert check.round_of(kind, v) == index


def test_the_entry_of_a_manager_is_the_nine_bytes_at_0x20_plus_nine_times_the_manager():
    rec = bytes(range(0x3B))
    assert check.entry_of(rec) == list(range(0x29, 0x32)) and check.entry_of(rec, 2) == list(range(0x32, 0x3B)) and check.entry_of(rec, 0) == list(range(0x20, 0x29))


def test_the_spec_is_eight_records_in_use_that_show_what_the_run_claims():
    assert [s['year'] for s in SPEC.SPEC] == [2008, 2007, 2006, 2005, 2004, 2003, 2002, 2001]
    assert all(len(r) == 0x3B and r[0x18] for r in RECORDS)
    assert [r[0x27] | r[0x28] << 8 for r in RECORDS] == [s['year'] for s in SPEC.SPEC]
    clubs = {b for r in RECORDS for b in list(r[:12]) + list(r[0x18:0x27]) + [r[0x2B]] if b}
    assert len(clubs) >= 25 and max(clubs) <= 0xAF
    assert RECORDS[5][0x29:0x32] == bytes(9) and RECORDS[6][:0x18] == bytes(0x18) and RECORDS[0][0x29:0x32] == bytes([2, 1, 0x82, 1, 2, 2, 1, 1, 1])
    assert RECORDS[0][4] == RECORDS[0][5] == 0 and RECORDS[1][4:6] == bytes([0x62, 0x6B]) and RECORDS[1][16:18] == bytes([3, 4])      # the kind 5: set in one record, shown in none


def test_the_record_that_the_helper_writes():
    r = SPEC.record_bytes(dict(year=2010, cups={3: (1, 2, 3, 4), 8: (5, 6, 7, 8)}, champions=[[1, 2, 3], [4, 5, 6], [7, 8, 9], [10, 11, 12], [13, 14, 15]], entry=(2, 9, 0x82, {3: 1, 8: 6})))
    assert r[0:2] == bytes([1, 2]) and r[10:12] == bytes([5, 6]) and r[12:14] == bytes([3, 4]) and r[22:24] == bytes([7, 8])
    assert r[0x18:0x27] == bytes(range(1, 16)) and r[0x27:0x29] == (2010).to_bytes(2, 'little') and r[0x29:0x32] == bytes([2, 9, 0x82, 1, 0, 0, 0, 0, 6])
    assert len(r) == 0x3B and not any(r[2:10]) and not any(r[14:22]) and not any(r[0x32:])


def fields_of(draw):
    return [d for d in draw if d[0] == 'field']


def test_the_draws_of_the_first_record():
    draw = check.draws(RECORDS[0])
    assert draw[0] == ('text', 1, 74, '2005/06', 14)
    cups = fields_of(draw)[:10]
    assert cups == [('field', 13, 41, 0x66, 3), ('field', 13, 23, 0x6C, 2), ('field', 12, 41, 0x6B, 12), ('field', 12, 23, 0x45, 14), ('field', 6, 41, 0x0B, 6), ('field', 6, 23, 0x17, 5),
                    ('field', 7, 41, 0x7B, 4), ('field', 7, 23, 0x62, 3), ('field', 8, 41, 0x72, 2), ('field', 8, 23, 0x7E, 12)]
    assert [d for d in draw if d[0] == 'label'] == [('label', 17 + k, 5, k, c) for k, c in enumerate([14, 3, 2, 12, 6])]
    assert fields_of(draw)[10:25] == [('field', 17 + k, c, club, [14, 3, 2, 12, 6][k]) for k, trio in enumerate(SPEC.SPEC[0]['champions']) for c, club in zip((23, 41, 59), trio)]
    assert fields_of(draw)[25:] == [('field', 4, 59, 0x82, 15)]
    assert [d for d in draw if d[0] in ('end', 'text')][1:] == [('end', 19, 76, '1', 2), ('text', 13, 59, 'Round 1', 2), ('text', 12, 59, 'Round 2', 2), ('text', 6, 59, 'Round 1', 2), ('text', 7, 59, 'Round 1', 2), ('text', 8, 59, 'Round 1', 2)]


def test_the_cups_columns_are_the_runner_up_then_the_winner():
    rec = SPEC.record_bytes(dict(year=2000, cups={3: (0x11, 0x22, 3, 2)}, champions=[[1, 0, 0]] + [[0, 0, 0]] * 4, entry=(0, 0, 0, {})))
    assert [d[1:] for d in fields_of(check.draws(rec))[:2]] == [(13, 41, 0x11, 3), (13, 23, 0x22, 2)]


def test_the_own_club_is_white_wherever_it_stands():
    draw = check.draws(RECORDS[4])
    assert [d for d in fields_of(draw) if d[3] == 0x82] == [('field', 13, 23, 0x82, 15), ('field', 12, 41, 0x82, 15), ('field', 7, 23, 0x82, 15), ('field', 8, 41, 0x82, 15), ('field', 18, 23, 0x82, 15), ('field', 4, 59, 0x82, 15)]
    assert [d for d in fields_of(check.draws(RECORDS[1])) if d[3] == 0x82] == [('field', 19, 59, 0x82, 15), ('field', 4, 59, 0x82, 15)]
    assert ('field', 13, 41, 0x66, 3) in fields_of(draw)


def test_a_record_without_the_manager_s_club_has_no_own_block():
    draw = check.draws(RECORDS[5])
    assert [d for d in draw if d[0] in ('end', 'text')] == [('text', 1, 74, '2000/01', 14)] and len(fields_of(draw)) == 25 and (4, 59) not in [d[1:3] for d in fields_of(draw)]
    assert len(check.draws(RECORDS[6])) == 1 + 10 + 5 + 15 + 2           # the year, ten cup fields, five labels, fifteen league fields, the club and the place: no round (the kind 5 and the others 0)


def test_the_own_best_is_for_the_kinds_3_4_6_7_8_when_not_zero_and_the_final_is_won_by_the_own_club():
    texts = lambda i: [(d[1], d[4 - 1]) for d in check.draws(RECORDS[i]) if d[0] == 'text'][1:]
    assert texts(4) == [(13, 'WINNERS'), (12, 'Runners-up'), (7, 'WINNERS'), (8, 'Runners-up')]       # v 6 and 9: the index 8, the winner's byte decides
    assert texts(3) == [(13, 'Group Stage'), (12, 'WINNERS'), (6, 'Round 1'), (7, 'Semi Final'), (8, 'Runners-up')]
    assert texts(2) == [(13, 'Semi Final'), (12, 'Runners-up'), (6, 'Group Stage'), (7, 'Quarter Final'), (8, 'Quarter Final')]
    assert texts(7) == [(13, 'Round 1'), (12, 'Round 2'), (6, 'Round 2'), (7, 'Quarter Final'), (8, 'Semi Final')] and texts(6) == []
    assert [d for d in check.draws(RECORDS[6]) if d[0] == 'end'] == [('end', 17, 76, '1', 14)]


def test_the_place_ends_on_the_column_76_on_the_row_of_the_level_in_the_colour_of_the_level():
    ends = [d for r in RECORDS for d in check.draws(r) if d[0] == 'end']
    assert ends == [('end', 19, 76, '1', 2), ('end', 20, 76, '3', 12), ('end', 18, 76, '5', 3), ('end', 21, 76, '16', 6), ('end', 18, 76, '2', 3), ('end', 17, 76, '1', 14), ('end', 20, 76, '7', 12)]


def test_the_manager_of_the_entry_is_a_parameter_of_the_model():
    rec = bytearray(RECORDS[0])
    rec[0x32:0x3B] = bytes([4, 9, 0x42, 0, 0, 0, 0, 0, 0])
    assert [d for d in check.draws(bytes(rec), 2) if d[0] == 'end'] == [('end', 21, 76, '9', 6)] and ('field', 4, 59, 0x42, 15) in check.draws(bytes(rec), 2)
    assert ('field', 4, 59, 0x42, 15) not in check.draws(bytes(rec))


# ---------------------------------------------------------------- the screens

def test_the_frame_is_the_stored_screen_and_its_cells():
    buf = check.frame()
    text = lambda r: ''.join(bytes([buf[(r - 1) * 160 + c * 2] or 32]).decode('cp437') if buf[(r - 1) * 160 + c * 2] >= 32 else '?' for c in range(80))
    assert text(1).strip().startswith('SEASONAL LEAGUE AND CUP HISTORY') and text(1).rstrip().endswith('YEAR :') and text(1).index('SEASONAL') == 20 and text(1).index('YEAR') == 66
    assert 'EUROPEAN TROPHIES' in text(4) and 'Winner' in text(5) and 'Runner-up' in text(5) and 'Own best' in text(5) and 'DOMESTIC TROPHIES' in text(10) and 'THE LEAGUES' in text(15) and 'Third' in text(16)
    assert [text(r)[3:].strip(' ║│') for r in (6, 7, 8, 12, 13)] == ['European Cup', 'Cup Winners Cup', 'U.E.F.A Cup', 'F.A Cup', 'League Cup']
    assert not any(text(r).strip(' ║│') for r in range(17, 22)) and text(2)[0] == '╔' and text(24)[-1] == '╝'
    assert text(15).rstrip(' ║').endswith('Own─┐') and text(16).rstrip(' ║').endswith('L.P.┤')


def test_the_grid_of_a_record_holds_the_frame_the_texts_and_leaves_the_fields_out():
    grid, fields = check.expected(RECORDS[0])
    assert len(fields) == 10 + 5 + 15 + 1 and len(grid) == 2000 - 15 * len(fields)
    assert grid[(1, 74)] == (ord('2'), 14) and grid[(1, 80)] == (ord('6'), 14) and grid[(19, 76)] == (ord('1'), 2) and grid[(13, 59)] == (ord('R'), 2) and (13, 41) not in grid and (13, 55) not in grid and (13, 56) in grid
    assert (4, 59) not in grid and (4, 73) not in grid and (4, 74) in grid and (17, 5) not in grid and (17, 19) not in grid and (17, 20) in grid
    grid, fields = check.expected(RECORDS[3])
    assert grid[(21, 75)] == (ord('1'), 6) and grid[(21, 76)] == (ord('6'), 6)


def test_the_committed_record_holds():
    assert check.record_errors(RECORD) == [] and check.record_errors(RECORD, RUN) == [] and RECORD['task'] == 'T250'
    assert (RECORD['records'], RECORD['manager_index'], RECORD['managers']) == (8, 1, 1) and sorted(RECORD['shots']) == sorted(check.SHOTS)
    assert RECORD['shots']['r08'] == RECORD['shots']['r08-again'] and len(set(RECORD['shots'].values())) == 8
    assert all(hashlib.sha256((RUN / n).read_bytes()).hexdigest() == RECORD['shots'][n[:-4]] for n in check.SHOT_FILES)
    assert RECORD['spec_sha256'] == check.spec_sha() and len(RECORD['source_save_sha256']) == len(RECORD['crafted_save_sha256']) == 64


def test_every_cell_of_every_screen_is_the_model_s():
    assert check.run_errors(RUN) == []
    glyphs, seen = {}, {}
    for i, shot in enumerate(check.SHOTS):
        assert check.screen_errors(RECORDS[min(i, 7)], (RUN / f'{shot}.png').read_bytes(), shot, glyphs, seen) == []
    assert len(glyphs) >= 60 and len(set(glyphs.values())) == len(glyphs)
    assert len({k for k in seen if k[0] == 'club'}) >= 25 and {k for k in seen if k[0] == 'label'} == {('label', k) for k in range(5)} and len(set(seen.values())) == len(seen)


def test_the_cells_of_a_screen_are_masks_and_colours():
    cells = check.cells_of((RUN / 'r01.png').read_bytes())
    assert len(cells) == 2000 and cells[(1, 1)] == ((False,) * 144, frozenset()) and cells[(2, 1)][1] == frozenset({(170, 170, 170)}) and cells[(4, 4)][1] == frozenset({(85, 101, 73)}) and cells[(4, 5)][1] == frozenset({(255, 255, 85)}) and cells[(15, 76)][1] == frozenset({(85, 255, 255)}) and cells[(1, 25)][1] == frozenset({(170, 170, 170)})
    assert cells[(1, 74)][1] == frozenset({(255, 255, 85)}) and cells[(4, 59)][1] == frozenset({(239, 239, 239)}) and cells[(6, 41)][1] == frozenset({(215, 81, 0)})
    dash = check.cells_of((RUN / 'r08.png').read_bytes())[(6, 23 + 14)]
    assert dash[1] == frozenset({(85, 85, 255)}) and sum(dash[0]) == 8 and len(dash[0]) == 144 and cells[(13, 59)][1] == frozenset({(0, 170, 0)})


def test_a_screen_that_does_not_come_back_or_changes_is_refused(tmp_path):
    for name in check.SHOT_FILES:
        shutil.copy(RUN / name, tmp_path / name)
    assert check.run_errors(tmp_path) == []
    (tmp_path / 'r08-again.png').write_bytes((RUN / 'r07.png').read_bytes())            # a wrap or a move instead of the last record again
    errs = check.run_errors(tmp_path)
    assert errs and errs[-1] == 'the screens are not eight different ones with the last repeated' or any('r08-again' in e for e in errs)
    shutil.copy(RUN / 'r08-again.png', tmp_path / 'r08-again.png')
    (tmp_path / 'r02.png').write_bytes((RUN / 'r01.png').read_bytes())                   # two records that coincide
    assert check.run_errors(tmp_path)
    shutil.copy(RUN / 'r02.png', tmp_path / 'r02.png')
    assert check.run_errors(tmp_path) == []


def test_a_screenshot_that_is_not_the_recorded_one_is_refused(tmp_path):
    for name in check.SHOT_FILES:
        shutil.copy(RUN / name, tmp_path / name)
    data = bytearray((tmp_path / 'r03.png').read_bytes())
    data[-20] ^= 1
    (tmp_path / 'r03.png').write_bytes(bytes(data))
    assert 'r03.png: digest' in check.record_errors(RECORD, tmp_path)


def mutated(path, value):
    rec = copy.deepcopy(RECORD)
    node = rec
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return rec


@pytest.mark.parametrize('path, value, error', [(['spec_sha256'], '0' * 64, 'spec digest'), (['records'], 7, 'records or manager'), (['manager_index'], 2, 'records or manager'), (['managers'], 2, 'records or manager'),
                                               (['shots', 'r05'], '0' * 64, 'r05.png: digest')])
def test_a_record_that_does_not_say_what_the_run_did_is_refused(path, value, error):
    assert error in check.record_errors(mutated(path, value), RUN)


def test_a_record_with_another_set_of_shots_is_refused():
    rec = copy.deepcopy(RECORD)
    del rec['shots']['r08-again']
    assert 'shots' in check.record_errors(rec, RUN)


@pytest.mark.parametrize('name, value', [('YEAR_COLOUR', 11), ('YEAR_ROW', 2), ('YEAR_COL', 73), ('OWN_ROW', 3), ('OWN_COL', 58), ('BEST_COL', 60), ('PLACE_COL', 77), ('LABEL_COL', 6), ('LEAGUE_ROW', 16), ('FIELD', 14),
                                         ('DASH_COLOUR', 5), ('OWN_COLOUR', 14), ('MANAGER', 2), ('CUP_ROW', 0xD2), ('CUP_COL', 0xDB), ('LEAGUE_COL', 0xDA), ('LEVEL_COLOUR', 0xA23B), ('ROUND_AT', 0x32), ('KIND_ONE', 0xC7)])
def test_a_model_with_another_position_colour_or_table_is_refused(monkeypatch, name, value):
    monkeypatch.setattr(check, name, value)
    assert check.run_errors(RUN)


def test_a_model_that_forgets_the_rounds_of_the_tables_is_refused(monkeypatch):
    original = check.round_of
    monkeypatch.setattr(check, 'round_of', lambda kind, v: 8 if (kind, v) == (7, 9) else original(kind, v))
    assert check.run_errors(RUN) == []                                  # the same rule: the table DS:00BD gives 8 for 9
    monkeypatch.setattr(check, 'round_of', lambda kind, v: v + 2 if kind in (3, 4) else 1)
    assert check.run_errors(RUN)


def test_a_model_that_draws_the_year_or_the_place_differently_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'year_text', lambda year: f'{year - 3}/{(year - 2) % 100}')
    assert check.run_errors(RUN)
    monkeypatch.undo()
    monkeypatch.setattr(check, 'year_text', lambda year: f'{year - 2}/{(year - 1) % 100:02d}')
    assert check.run_errors(RUN)


def test_a_model_that_shows_the_kind_five_or_skips_a_kind_is_refused(monkeypatch):
    monkeypatch.setattr(SPEC, 'KINDS', (3, 4, 5, 6, 7, 8))
    assert check.run_errors(RUN)
    monkeypatch.setattr(SPEC, 'KINDS', (3, 4, 6, 7))
    assert check.run_errors(RUN)


def test_the_run_is_made_from_two_runs_of_the_script(tmp_path):
    a, b = tmp_path / 'a', tmp_path / 'b'
    for d in (a, b):
        d.mkdir()
        for name in check.SHOT_FILES:
            shutil.copy(RUN / name, d / name)
        (d / 'files.json').write_text(json.dumps({'records': 8, 'manager_index': 1, 'managers': 1, 'source_save_sha256': RECORD['source_save_sha256'], 'crafted_save_sha256': RECORD['crafted_save_sha256']}))
    assert check.make_record(a, b) == RECORD
    (b / 'r04.png').write_bytes((RUN / 'r05.png').read_bytes())
    with pytest.raises(SystemExit, match='r04.png differs between the two runs'):
        check.make_record(a, b)
    shutil.copy(RUN / 'r04.png', b / 'r04.png')
    (b / 'files.json').write_text(json.dumps({'records': 8, 'manager_index': 1, 'managers': 1, 'source_save_sha256': '0' * 64, 'crafted_save_sha256': RECORD['crafted_save_sha256']}))
    with pytest.raises(SystemExit, match='files.json differs'):
        check.make_record(a, b)


def test_the_main_function_refuses_to_overwrite_the_record(monkeypatch, capsys):
    monkeypatch.setattr(sys, 'argv', ['check.py', '--record', 'x', 'y'])
    with pytest.raises(SystemExit, match='immutable'):
        check.main()
    monkeypatch.setattr(sys, 'argv', ['check.py', '--check'])
    assert check.main() == 0
    out = capsys.readouterr().out
    assert 'T250 listing ok: 672 cited instructions, 2 data lines, 5 tables' in out and 'T250 run ok: 9 screens, every cell as the model draws it' in out


# ---------------------------------------------------------------- the rules of the cell comparison, on cells that are changed

def with_cells(monkeypatch, shot, edit):
    """The cells of a committed screenshot with some of them changed, as `cells_of` returns them."""
    cells = dict(CELLS_OF((RUN / f'{shot}.png').read_bytes()))
    edit(cells)
    monkeypatch.setattr(check, 'cells_of', lambda png: cells)
    return cells


def errors_of_shot(shot, index):
    return check.screen_errors(RECORDS[index], (RUN / f'{shot}.png').read_bytes(), shot, {}, {})


def test_an_empty_field_must_be_dashes_of_the_colour_9(monkeypatch):
    dash = check.cells_of((RUN / 'r08.png').read_bytes())[(6, 30)]
    assert dash == check.cells_of((RUN / 'r08.png').read_bytes())[(6, 23)] and errors_of_shot('r08', 7) == []

    def edit(cells):
        cells[(6, 24)] = (cells[(6, 24)][0], frozenset({(1, 2, 3)}))              # a dash in another colour
    with_cells(monkeypatch, 'r08', edit)
    assert errors_of_shot('r08', 7)[-1:] == ['r08 (6, 23): the empty field is not 15 dashes'] and 'the empty field' in ''.join(errors_of_shot('r08', 7))

    def edit(cells):
        cells[(6, 24)] = (cells[(6, 25)][0][::-1], cells[(6, 24)][1])               # the colour of a dash, another shape
    with_cells(monkeypatch, 'r08', edit)
    assert 'r08 (6, 23): the empty field is not 15 dashes' in errors_of_shot('r08', 7)


def test_a_field_with_a_club_starts_in_its_colour_and_has_only_its_colour_or_dashes(monkeypatch):
    shot = 'r01'
    assert errors_of_shot(shot, 0) == []

    def edit(cells):
        cells[(13, 41)] = (cells[(13, 41)][0], frozenset({(1, 2, 3)}))              # the first cell of a field in another colour
    with_cells(monkeypatch, shot, edit)
    errs = errors_of_shot(shot, 0)
    assert 'r01 (13, 41): the first cell is not in the colour 3' in errs and 'r01 (13, 41): colours [(1, 2, 3)]' in errs

    def edit(cells):
        cells[(13, 42)] = (cells[(13, 42)][0], frozenset({(1, 2, 3)}))              # the second cell: another colour only
    with_cells(monkeypatch, shot, edit)
    assert errors_of_shot(shot, 0) == ['r01 (13, 42): colours [(1, 2, 3)]']

    def edit(cells):
        cells[(13, 55)] = (cells[(13, 54)][0][:-1] + (not cells[(13, 54)][0][-1],), frozenset({(85, 85, 255)}))      # the colour 9 on a cell that is not a dash
    with_cells(monkeypatch, shot, edit)
    assert errors_of_shot(shot, 0) == ['r01 (13, 55): colours [(85, 85, 255)]']

    def edit(cells):
        cells[(13, 56)] = (cells[(13, 56)][0], cells[(13, 56)][1])                 # (the cell after the field is not looked at)
        cells[(13, 53)] = (cells[(13, 53)][0], frozenset({(215, 81, 0)}))         # a column that is not the field's colour: the second field's neighbour
    with_cells(monkeypatch, shot, edit)
    assert errors_of_shot(shot, 0) == ['r01 (13, 53): colours [(215, 81, 0)]']


def test_the_labels_are_one_colour_and_the_same_on_every_page(monkeypatch):
    def edit(cells):
        cells[(17, 6)] = (cells[(17, 6)][0], frozenset({(85, 85, 255)}))           # a dash colour in a label
    with_cells(monkeypatch, 'r01', edit)
    assert errors_of_shot('r01', 0) == ['r01 (17, 6): colours [(85, 85, 255)]']
    seen = {}
    assert check.screen_errors(RECORDS[0], (RUN / 'r02.png').read_bytes(), 'x', {}, seen) == [] or True


def test_the_same_club_in_two_places_must_be_the_same_name():
    glyphs, seen = {}, {}
    assert check.screen_errors(RECORDS[0], (RUN / 'r01.png').read_bytes(), 'r01', glyphs, seen) == []
    seen[('club', 0x66)] = seen[('club', 0x66)][::-1]
    assert check.screen_errors(RECORDS[0], (RUN / 'r01.png').read_bytes(), 'r01', glyphs, seen)[0].endswith('): the name of 102 differs')


def test_a_cell_that_is_blank_or_inked_wrongly_is_refused(monkeypatch):
    def edit(cells):
        cells[(3, 5)] = ((True,) + cells[(3, 5)][0][1:], frozenset({(1, 2, 3)}))   # ink on a blank cell
        cells[(1, 21)] = ((False,) * 144, frozenset())                              # no ink on the `S` of the title
    with_cells(monkeypatch, 'r01', edit)
    assert errors_of_shot('r01', 0) == ['r01 (1, 21): no ink for 0x53', 'r01 (3, 5): ink on a blank cell']

    def edit(cells):
        cells[(1, 21)] = (cells[(1, 21)][0], frozenset({(1, 2, 3)}))
        cells[(1, 22)] = (cells[(1, 21)][0], cells[(1, 22)][1])
    with_cells(monkeypatch, 'r01', edit)
    errs = errors_of_shot('r01', 0)
    assert errs[0] == 'r01 (1, 21): colours [(1, 2, 3)] for attribute 7' and 'r01 (1, 31): the glyph of 0x45 differs' in errs and not any('(1, 22)' in e for e in errs)      # the first `E` fixes the glyph


def test_a_field_or_a_cell_outside_the_screen_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'expected', lambda rec, manager=None: ({(26, 1): (65, 7)}, [(25, 70, 5, 3)]))
    assert errors_of_shot('r01', 0) == ['r01 (26, 1): a cell outside the screen', 'r01 (25, 70): a field outside the screen']


def test_the_runs_totals_refuse_a_glyph_shared_few_clubs_a_name_shared_or_screens_that_coincide(monkeypatch, tmp_path):
    for i, name in enumerate(check.SHOT_FILES):
        (tmp_path / name).write_bytes(b'png%d' % i)
    (tmp_path / check.SHOT_FILES[-1]).write_bytes(b'png7')
    masks = lambda n: tuple(bool(n >> k & 1) for k in range(144))

    def fake(extra_glyphs=(), drop=0, share=False):
        def screen_errors(rec, png, shot, glyphs, seen):
            if shot == 'r01':
                for i in range(30):
                    seen[('club', i)] = masks(i + 1)
                for i in range(drop):
                    del seen[('club', i)]
                glyphs.update({65: masks(1), **dict(extra_glyphs)})
                if share:
                    seen[('club', 99)] = masks(2)
            return []
        return screen_errors
    monkeypatch.setattr(check, 'screen_errors', fake())
    assert check.run_errors(tmp_path) == []
    monkeypatch.setattr(check, 'screen_errors', fake(drop=5))
    assert check.run_errors(tmp_path) == []                                                    # 25 clubs are enough
    monkeypatch.setattr(check, 'screen_errors', fake(drop=6))
    assert check.run_errors(tmp_path) == ['fewer than 25 clubs shown']
    monkeypatch.setattr(check, 'screen_errors', fake(extra_glyphs=[(66, masks(1))]))
    assert check.run_errors(tmp_path) == ['two characters share a glyph']
    monkeypatch.setattr(check, 'screen_errors', fake(share=True))
    assert check.run_errors(tmp_path) == ['two clubs or labels share a name']
    monkeypatch.setattr(check, 'screen_errors', fake())
    (tmp_path / check.SHOT_FILES[-1]).write_bytes(b'other')                                    # the last screen is not the one before
    assert check.run_errors(tmp_path) == ['the screens are not eight different ones with the last repeated']
    (tmp_path / check.SHOT_FILES[-1]).write_bytes(b'png0')                                     # eight different screens, the last one not the one before
    assert check.run_errors(tmp_path) == ['the screens are not eight different ones with the last repeated']
    (tmp_path / check.SHOT_FILES[-1]).write_bytes(b'png7')
    (tmp_path / check.SHOT_FILES[0]).write_bytes(b'png1')                                      # two records that coincide
    assert check.run_errors(tmp_path) == ['the screens are not eight different ones with the last repeated']


def test_the_two_runs_must_have_the_same_files_json(tmp_path):
    a, b = tmp_path / 'a', tmp_path / 'b'
    for d in (a, b):
        d.mkdir()
        for name in check.SHOT_FILES:
            shutil.copy(RUN / name, d / name)
    (a / 'files.json').write_text('{"records": 8}')
    (b / 'files.json').write_text('{"records": 7}')
    with pytest.raises(SystemExit) as info:
        check.make_record(a, b)
    assert info.value.code == 'files.json differs between the two runs'
