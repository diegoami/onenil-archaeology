"""T244 (F241): the seasonal history screen and the viewer of a past season: the cited listing, the data lines, the table, the constants, the availability, the notice, the cursor, the name from the record's year, the viewer's frame and its menu, and the committed sessions."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t244_check", ROOT / "runs/T244/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T244/screen-r0001.json'
COUNTS = {'history screen': 2, 'menu after Escape': 1, 'menu after the key': 1, 'name is the seasonal file': 1, 'no history message': 1, 'opened': 3, 'year of the first record': 2}
CITED = {(f, a): t for f, a, t in check.CITED}
SESSIONS = check.T242.all_sessions()
BY_FOLDER = dict(SESSIONS)
RECORD = json.loads(check.T243.RECORD_FILES.read_text())
R1, R2, R4 = 'runs/T53/session-r0001', 'runs/T61/session-r0002', 'runs/T61/session-r0004'


def cited(name, addr):
    return CITED[(name, addr)]


def listing(addr, seg='seg_0006_03.asm'):
    return cited(seg, addr)


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_and_data_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 831 and len(check.DATA_LINES) == 8


def test_a_changed_cited_text_is_refused(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    assert check.listing_errors() == [f'{f} {a}: {t} x']
    monkeypatch.setattr(check, 'CITED', [(f, '0000', t)])
    assert len(check.listing_errors()) == 1


def test_a_changed_data_line_is_refused(monkeypatch):
    f, a, t = check.DATA_LINES[0]
    monkeypatch.setattr(check, 'CITED', [])
    monkeypatch.setattr(check, 'DATA_LINES', [(f, a, t + 'x')])
    assert check.listing_errors() == [f'{f} {a}: {t}x']
    monkeypatch.setattr(check, 'DATA_LINES', [(f, '0001', t)])
    assert len(check.listing_errors()) == 1


def test_the_data_lines_are_the_strings_the_model_uses():
    texts = {(f, a): t for f, a, t in check.DATA_LINES}
    assert texts[('seg_0006_03.asm', '1A2F')] == f"pstr '{check.NO_HISTORY}'"
    assert texts[('seg_0006_02.asm', '14B7')] == f"pstr '{check.NO_FILE}'"
    assert texts[('seg_24BC_01.asm', '06F2')] == f"pstr '{check.NOTICE_SEP}'" and texts[('seg_24BC_01.asm', '06F6')] == f"pstr '{check.NOTICE_KEY}'"
    assert texts[('seg_0006_03.asm', '1A65')] == 'db 01 2E ; ..' and texts[('seg_1B55_12.asm', '7958')] == 'db 01 2E ; ..'
    assert texts[('seg_1B55_12.asm', '798F')] == 'db 01 2E ; ..' and texts[('seg_1B55_01.asm', '00BF')] == 'db 01 30 ; .0'


def test_the_table_is_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == [] and list(check.TABLE_SHAS) == [(0xA33F, 172)]
    base = dict(check.DS)
    for off in (0, 85, 86, 171):
        patched = dict(base)
        patched[0xA33F + off] ^= 1
        monkeypatch.setattr(check, 'DS', patched)
        assert check.table_errors() == ['DS:A33F']


# ---------------------------------------------------------------- the constants

def test_the_constants():
    assert (check.SCREEN_ROWS, check.SCREEN_COLS, check.ROW) == (25, 80, 24)
    assert (check.RECORDS, check.RECORD_SIZE, check.PRESENT_AT, check.YEAR_AT, check.YEAR_LESS, check.NAME_LIMIT) == (30, 59, 0x18, 0x27, 2, 12)
    assert (check.ESCAPE, check.RETURN, check.INSERT, check.VIEW_ITEMS) == (1, 2, 13, 7)
    assert (check.UP, check.DOWN, check.LEFT, check.RIGHT, check.HOME, check.END, check.PAGE_UP, check.PAGE_DOWN) == (5, 6, 7, 8, 9, 10, 11, 12)
    assert check.TITLE == 'SEASONAL LEAGUE AND CUP HISTORY' and check.EXTENSION == '.1-0'
    assert check.YEAR_LABEL.search('YEAR : 1994/95').groups() == ('1994', '95')
    assert check.YEAR_LABEL.search('YEAR : 1994/9') is None and check.YEAR_LABEL.search('YEAR : 994/95') is None


def test_the_constants_are_the_listing():
    assert listing('1A8D') == 'cmp word ptr [bp - 4], 0x1e' and listing('1A79') == 'imul ax, word ptr [bp - 4], 0x3b'
    assert listing('1A83') == 'cmp byte ptr es:[di - 0x23], 0' and listing('1B0E') == 'mov ax, word ptr es:[di - 0x14]'
    assert listing('1A6F') == 'mov word ptr [bp - 4], 1' and listing('1B12') == listing('1B13') == 'dec ax'
    assert listing('1B34') == 'cmp byte ptr [0xde88], 1' and listing('1AE3') == 'jne 0x1b24' and listing('1ADE') == 'cmp byte ptr [0xde88], 2'
    assert listing('1B1F') == 'call 0x14e2' and listing('1B2F') == 'call far 232A:0E60' and listing('1AC2') == 'call 0x17dc'
    assert listing('1A93') == 'cmp byte ptr [bp - 2], 0' and listing('1AAE') == 'mov byte ptr [bp - 1], 1'
    assert cited('seg_0006_02.asm', '14F4') == 'cmp al, 0xc' and cited('seg_0006_02.asm', '14F8') == 'mov al, 0xc'
    assert cited('seg_1B55_12.asm', '7A6F') == 'cmp al, 0xc' and cited('seg_1B55_12.asm', '7AAE') == 'push 0xc'
    ops = {a: cited('seg_232A_02.asm', a) for a in ('0E66', '0E6B', '0E7E', '0E83', '0E9A', '0E9F', '0EAD', '0EB2')}
    assert list(ops.values()) == ['cmp ax, 5', 'cmp ax, 7', 'cmp ax, 6', 'cmp ax, 8', 'cmp ax, 9', 'cmp ax, 0xb', 'cmp ax, 0xa', 'cmp ax, 0xc']
    assert cited('seg_232A_02.asm', '0E79') == 'dec byte ptr es:[di]' and cited('seg_232A_02.asm', '0E95') == 'inc byte ptr es:[di]'
    assert cited('seg_232A_02.asm', '0EA7') == 'mov byte ptr es:[di], 1' and cited('seg_232A_02.asm', '0E77') == 'jbe 0xe7c'


# ---------------------------------------------------------------- the availability

def records(*present):
    out = []
    for i in range(check.RECORDS):
        r = bytearray(check.RECORD_SIZE)
        if i in present:
            r[check.PRESENT_AT] = 1
        out.append(bytes(r))
    return out


def test_the_records_in_use_are_those_with_the_champion_byte():
    assert check.records_in_use(records()) == 0
    assert check.records_in_use(records(0)) == 1 and check.records_in_use(records(0, 1, 29)) == 3
    assert check.records_in_use(records(*range(30))) == 30
    other = records()
    other[0] = bytes([1]) * check.RECORD_SIZE
    assert check.records_in_use(other) == 1
    off = [bytearray(check.RECORD_SIZE) for _ in range(30)]
    off[0][check.PRESENT_AT - 1] = 1
    off[1][check.PRESENT_AT + 1] = 1
    assert check.records_in_use([bytes(r) for r in off]) == 0


def test_the_screen_ends_with_the_notice_when_no_record_is_in_use():
    assert check.entry(records()) == ('notice', 'No history available until a full season is completed')
    assert check.entry(records(0)) == ('list', 1) and check.entry(records(0, 1, 2)) == ('list', 3)


def test_the_notice_row_is_centred_text_with_its_tail():
    row = check.notice_row(check.NO_HISTORY)
    assert row == '      No history available until a full season is completed : hit any key' and len(row) == 73
    assert check.notice_row('a') == ' ' * 32 + 'a : hit any key'
    assert check.notice_row('ab') == ' ' * 32 + 'ab : hit any key'
    assert check.notice_row('abc') == ' ' * 31 + 'abc : hit any key'
    assert check.notice_row('x' * 66) == ' ' * 0 + 'x' * 66 + ' : hit any key'


def test_the_notice_screen_keeps_24_rows():
    before = [f'row {i}' for i in range(25)]
    got = check.notice_screen(before)
    assert got[:24] == before[:24] and got[24] == check.notice_row(check.NO_HISTORY) and len(got) == 25


# ---------------------------------------------------------------- the cursor and the keys

@pytest.mark.parametrize('key,pos,count,want', [
    (5, 3, 5, 2), (7, 3, 5, 2), (5, 1, 5, 1), (7, 1, 5, 1), (5, 2, 5, 1),
    (6, 3, 5, 4), (8, 3, 5, 4), (6, 5, 5, 5), (8, 5, 5, 5), (6, 4, 5, 5), (6, 1, 1, 1),
    (9, 4, 5, 1), (11, 4, 5, 1), (9, 1, 5, 1), (10, 2, 5, 5), (12, 2, 5, 5), (10, 5, 5, 5),
    (0, 3, 5, 3), (4, 3, 5, 3), (13, 3, 5, 3), (13, 1, 5, 1), (32, 3, 5, 3), (1, 3, 5, 3), (2, 3, 5, 3), (13, 5, 5, 5)])
def test_the_cursor(key, pos, count, want):
    assert check.cursor(key, pos, count) == want


def test_the_screen_loop():
    events, pos = check.screen_events(3, [6, 6, 6, 2, 1])
    assert events == [('open', 3)] and pos == 3
    events, pos = check.screen_events(3, [2, 6, 2, 10, 2, 9, 2, 1, 2])
    assert events == [('open', 1), ('open', 2), ('open', 3), ('open', 1)] and pos == 1
    assert check.screen_events(3, [1, 2]) == ([], 1)
    assert check.screen_events(3, []) == ([], 1)
    assert check.screen_events(5, [8, 8, 7]) == ([], 2)


def test_the_year_of_a_record_is_the_word():
    r = bytearray(59)
    r[0x27], r[0x28] = 0xCD, 0x07
    assert check.record_year(bytes(r)) == 1997
    r[0x26] = r[0x29] = 0xFF
    assert check.record_year(bytes(r)) == 1997


# ---------------------------------------------------------------- the name

def record_with(year, pos=1, n=30):
    recs = [bytearray(59) for _ in range(n)]
    recs[pos - 1][0x27], recs[pos - 1][0x28] = year & 0xFF, year >> 8
    return [bytes(r) for r in recs]


def test_the_name_is_the_game_name_and_the_year_less_two():
    assert check.viewer_name('SAVE1.1-0', record_with(1997), 1) == 'SAVE1.95'
    assert check.viewer_name('SAVE1.1-0', record_with(1998, pos=2), 2) == 'SAVE1.96'
    assert check.viewer_name('MANUAL.1-0', record_with(2002), 1) == 'MANUAL.00'
    assert check.viewer_name('SAVE1.1-0', record_with(1), 1) == 'SAVE1.35'
    assert check.viewer_name('ABCDEFGHIJK.1-0', record_with(1997), 1) == 'ABCDEFGHIJK.'


def test_the_history_name_is_the_name_the_save_gives():
    for season in range(1, 80):
        written = check.T243.seasonal_name('SAVE1.1-0', check.T243.season_year(1995, season))
        assert check.viewer_name('SAVE1.1-0', record_with((season + 1) + 1995), 1) == written, season


def test_the_name_of_the_record_chosen_is_used():
    recs = record_with(1997, pos=1)
    recs[1] = record_with(1998, pos=1)[0]
    assert check.viewer_name('SAVE1.1-0', recs, 1) == 'SAVE1.95' and check.viewer_name('SAVE1.1-0', recs, 2) == 'SAVE1.96'


# ---------------------------------------------------------------- the viewer

def test_the_viewer_without_the_file_shows_the_notice_only():
    assert check.viewer_events(False, [(2, 1)]) == [('notice', 'Cannot find seasonal info for this year...')]


def test_the_viewer_frame():
    frame = ['save', 'load seasonal', 'view on']
    tail = ['keys cleared', 'close', 'load D731', 'close', 'view off']
    assert check.viewer_events(True, []) == frame + tail
    assert check.viewer_events(True, [(1, 3)]) == frame + tail
    assert check.viewer_events(True, [(2, 7), (2, 1)]) == frame + tail
    assert check.viewer_events(True, [(13, 5), (2, 1), (2, 2), (1, 1), (2, 3)]) == frame + ['info', '01EF:4743(1)', '01EF:48DB'] + tail


@pytest.mark.parametrize('item,call', [(1, '01EF:4743(1)'), (2, '01EF:48DB'), (3, '0006:07A1(2)'), (4, '01EF:1D7A'), (5, '0006:0F7B'), (6, '0006:07A1(5)'), (7, 'exit'), (8, None), (0, None)])
def test_the_menu_dispatch(item, call):
    assert check.dispatch(2, item) == call


def test_the_other_keys_of_the_menu():
    assert check.dispatch(1, 3) == 'exit' and check.dispatch(1, 7) == 'exit'
    assert check.dispatch(13, 3) == 'info' and check.dispatch(13, 7) == 'info'
    for key in (0, 3, 5, 6, 12, 14, 32):
        assert check.dispatch(key, 3) is None


def test_the_menu_calls_are_the_listing():
    c = lambda a: cited('seg_0006_02.asm', a)
    assert [c(a) for a in ('163B', '1648', '1653', '165F', '166A', '1673', '167F')] == [f'cmp al, {n}' for n in range(1, 8)]
    assert c('1641') == 'call far 01EF:4743' and c('163F') == 'push 1' and c('164C') == 'call far 01EF:48DB'
    assert c('1657') == 'push 2' and c('165A') == 'call 0x7a1' and c('1677') == 'push 5' and c('1663') == 'call far 01EF:1D7A'
    assert c('166E') == 'call 0xf7b' and c('162A') == 'call far 1B55:3108' and c('1623') == 'cmp byte ptr [0xde88], 0xd'
    assert c('1616') == 'cmp byte ptr [0xde88], 1' and c('161D') == 'mov byte ptr [bp - 0x10], 1' and c('1683') == 'mov byte ptr [bp - 0x10], 1'
    assert c('1631') == 'cmp byte ptr [0xde88], 2' and c('1638') == 'mov al, byte ptr [0x28]' and c('160A') == 'mov di, 0x28' and c('1611') == 'call far 232A:0F8B'


def test_the_frame_is_the_listing():
    c = lambda a: cited('seg_0006_02.asm', a)
    assert c('1507') == 'call far 232A:1250' and c('1519') == 'call far 232A:0098' and c('1514') == 'mov di, 0x14b7' and c('1522') == 'jmp 0x16b3'
    assert c('1529') == 'call far 1B55:0DE2' and c('153E') == 'call far 1B55:7A5D' and c('154E') == 'mov byte ptr [0x8606], 1'
    assert c('1690') == 'mov byte ptr [0xde88], 0' and c('1695') == 'mov byte ptr [0xde8a], 0' and c('169A') == 'call far 24BC:1054'
    assert c('169F') == 'mov di, 0xd731' and c('16A4') == 'call far 1B55:7A5D' and c('16A9') == 'call far 24BC:1054' and c('16AE') == 'mov byte ptr [0x8606], 0'
    assert c('154A') == 'mov byte ptr es:[di + 4], al' and c('152E') == 'les di, ptr [0xd7d2]'


def test_the_second_load_names_the_current_game_not_the_file_the_first_one_set():
    assert check.loads('SAVE1.95', 'SAVE1.1-0') == ['SAVE1.95', 'SAVE1.1-0']
    assert check.loads('ABCDEFGHIJKLM', 'SAVE1.1-0') == ['ABCDEFGHIJKL', 'SAVE1.1-0']
    assert check.loads('', 'ABCDEFGHIJKLM') == ['', 'ABCDEFGHIJKL']


def test_the_load_restores_the_82_bytes_of_the_record_that_hold_the_name():
    c = lambda a: cited('seg_1B55_12.asm', a)
    assert c('7AAE') == 'push 0xc' and c('7AF2') == 'lea di, [bp - 0x60]' and c('7AFC') == 'push 0x52' and c('7B0E') == 'push 0x50'
    assert c('7A8C') == 'push 0x50' and c('7A9D') == 'push 0x52' and c('7ADB') == 'push 1' and c('7ADD') == 'push 0'
    assert c('7A93') == 'mov di, 0xd6ec' and c('7AF7') == 'mov di, 0xd6ec' and c('7AA9') == 'mov di, 0xd731'      # the record DS:D6EC is moved to and from the local, 82 bytes: F242 reads DS:D731 inside it


# ---------------------------------------------------------------- the committed sessions

def test_the_committed_sessions_agree_with_the_rules():
    counts, bad = check.invariants(SESSIONS, RECORD)
    assert bad == [] and counts == COUNTS


def test_the_record_is_the_counts():
    assert json.loads(REC.read_text()) == {'task': 'T244', 'counts': COUNTS}


def test_the_returns_on_seasonal_history():
    assert check.opens(SESSIONS) == [(R1, 23), (R2, 79), (R4, 24)]


def one(folder, upto=None):
    steps = copy.deepcopy(BY_FOLDER[folder])
    return [(folder, steps[:upto] if upto else steps)]


def test_a_changed_notice_is_refused():
    sessions = one(R1)
    sessions[0][1][23][1]['text'] = sessions[0][1][23][1]['text'].replace('hit any key', 'hit any kex')
    counts, bad = check.invariants(sessions, RECORD)
    assert bad == [(sessions[0][1][23][0], 'screen')] and 'no history message' not in counts


def test_a_menu_that_does_not_come_back_is_refused():
    sessions = one(R1)
    sessions[0][1][24][1]['text'] = sessions[0][1][24][1]['text'].replace('SAVE1', 'SAVEX')
    counts, bad = check.invariants(sessions, RECORD)
    assert bad == [(sessions[0][1][24][0], 'menu after the key')] and counts['no history message'] == 1
    sessions = one(R4)
    sessions[0][1][25][1]['text'] = sessions[0][1][25][1]['text'].replace('SAVE1', 'SAVEX')
    assert check.invariants(sessions, RECORD)[1] == [(sessions[0][1][25][0], 'menu after Escape')]


def test_a_return_with_another_key_after_the_screen_is_not_the_escape_check():
    sessions = one(R4)
    sessions[0][1][25][1]['keys'] = ['space']
    sessions[0][1][25][1]['text'] = sessions[0][1][25][1]['text'].replace('SAVE1', 'SAVEX')
    counts, bad = check.invariants(sessions, RECORD)
    assert bad == [] and 'menu after Escape' not in counts


def test_a_screen_without_the_title_is_refused():
    sessions = one(R4)
    sessions[0][1][24][1]['text'] = sessions[0][1][24][1]['text'].replace('SEASONAL LEAGUE AND CUP HISTORY', 'SEASONAL LEAGUE AND CUP HISTORX')
    assert check.invariants(sessions, RECORD)[1] == [(sessions[0][1][24][0], 'screen')]
    sessions = one(R4)
    sessions[0][1][24][1]['text'] = sessions[0][1][24][1]['text'].replace('YEAR : 1994/95', 'YEAR :  1994/95')
    assert check.invariants(sessions, RECORD)[1] == [(sessions[0][1][24][0], 'screen')]


def test_a_year_that_is_not_the_first_records_is_refused():
    for old, new in (('YEAR : 1994/95', 'YEAR : 1995/96'), ('YEAR : 1994/95', 'YEAR : 1994/96'), ('YEAR : 1994/95', 'YEAR : 1993/94')):
        sessions = one(R4)
        sessions[0][1][24][1]['text'] = sessions[0][1][24][1]['text'].replace(old, new)
        counts, bad = check.invariants(sessions, RECORD)
        assert len(bad) == 1 and bad[0][:2] == (R4 + '/step-0024.json', 'year') and 'year of the first record' not in counts
    sessions = one(R4)
    sessions[0][1][24][1]['text'] = sessions[0][1][24][1]['text'].replace('YEAR : 1994/95', 'YEAR : 1995/96')
    assert check.invariants(sessions, RECORD)[1] == [(R4 + '/step-0024.json', 'year', ('1995', '96'), (1995, '96'))]


def test_a_history_screen_before_no_main_menu_is_refused():
    sessions = one(R4)
    for _, st in sessions[0][1][:24]:
        st['text'] = st['text'].replace('SEASON  ', 'SEASOX  ')
    assert check.invariants(sessions, RECORD)[1] == [(sessions[0][1][24][0], 'screen')]


def test_the_file_the_name_gives_must_be_in_the_record():
    files = copy.deepcopy(RECORD['files'])
    files['SAVE1.96'] = files.pop('SAVE1.95')
    counts, bad = check.invariants(one(R4), dict(RECORD, files=files))
    assert bad == [(R4 + '/step-0024.json', 'file', 'SAVE1.95', ['SAVE1.1-0', 'SAVE1.96'])] and 'name is the seasonal file' not in counts
    counts, bad = check.invariants(one(R2), dict(RECORD, files=files))
    assert bad == [] and 'name is the seasonal file' not in counts and counts['history screen'] == 1


def test_the_screen_before_is_the_step_before_the_return():
    sessions = one(R1)
    sessions[0][1][22][1]['text'] = sessions[0][1][22][1]['text'].replace('SAVE1', 'SAVEX')
    counts, bad = check.invariants(sessions, RECORD)
    assert bad == [(sessions[0][1][23][0], 'screen')]
    sessions = one(R1)
    sessions[0][1][21][1]['text'] = sessions[0][1][21][1]['text'].replace('SAVE1', 'SAVEX')
    assert check.invariants(sessions, RECORD)[1] == []


def test_a_key_after_the_last_step_is_found_and_a_missing_one_is_not_needed():
    counts, bad = check.invariants(one(R4, 26), RECORD)
    assert bad == [] and counts['menu after Escape'] == 1
    counts, bad = check.invariants(one(R4, 25), RECORD)
    assert bad == [] and 'menu after Escape' not in counts and counts['history screen'] == 1
    counts, bad = check.invariants(one(R1, 25), RECORD)
    assert bad == [] and counts['menu after the key'] == 1


def test_only_a_lone_return_opens_the_screen():
    sessions = one(R4)
    sessions[0][1][24][1]['keys'] = ['Return', 'Return']
    assert check.opens(sessions) == []
    sessions[0][1][24][1]['keys'] = ['Down', 'Return']
    assert check.opens(sessions) == []
