"""T247 (F243): the seasonal history viewer on a seasonal file that does not exist: the red bar of the DOS layer, then F241's notice, and what the notice's key decides."""
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t247_check", ROOT / "runs/T247/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())
RUN = check.HERE / 'run-r0001'


def cited(name, addr):
    return dict((a, t) for f, a, t in check.CITED if f == name)[addr]


def has(name, addr):
    return any(f == name and a == addr for f, a, t in check.CITED)


# ---------------------------------------------------------------- the listing

def test_the_listing_holds_every_cited_instruction_data_line_and_byte():
    assert check.listing_errors() == []
    assert (len(check.CITED), len(check.DATA_LINES), len(check.DATA_BYTES)) == (620, 19, 3)


def test_a_changed_instruction_data_line_or_byte_is_refused(monkeypatch):
    cited_all, data_all = list(check.CITED), list(check.DATA_LINES)
    for i in (0, 300, len(cited_all) - 1):
        f, a, t = cited_all[i]
        monkeypatch.setattr(check, 'CITED', cited_all[:i] + [(f, a, t + ' ')] + cited_all[i + 1:])
        assert check.listing_errors() == [f'{f} {a}: {t} ']
    monkeypatch.setattr(check, 'CITED', cited_all)
    for i in (0, 16, len(data_all) - 1):
        f, a, t = data_all[i]
        monkeypatch.setattr(check, 'DATA_LINES', data_all[:i] + [(f, a, t + ' ')] + data_all[i + 1:])
        assert check.listing_errors() == [f'{f} {a}: {t} ']
    monkeypatch.setattr(check, 'DATA_LINES', data_all)
    for at in check.DATA_BYTES:
        monkeypatch.setattr(check, 'DATA_BYTES', {**check.DATA_BYTES, at: 7})
        assert check.listing_errors() == [f'DS:{at:X}']
        monkeypatch.setattr(check, 'DATA_BYTES', {**check.DATA_BYTES, at: check.DS[at]})


def test_the_open_goes_through_the_wrapper_with_the_read_write_mode():
    assert cited('seg_232A_02.asm', '1275') == 'call far 24BC:1341' and cited('seg_232A_02.asm', '1281') == 'retf 4'
    c = lambda a: cited('seg_24BC_03.asm', a)
    assert c('1366') == 'push 0x3d02' and c('1369') == 'call 0x10a4' and c('136C') == 'cmp word ptr [0xdf02], 0' and c('137D') == 'retf 4'
    assert [c(a) for a in ('1371', '1373', '1375')] == ['mov al, 0', 'jne 0x1376', 'inc ax']      # 1 when the error word is 0
    assert check.OPEN_READ_WRITE == 0x3D02


def test_the_open_reports_the_error_unless_the_drive_is_not_ready():
    c = lambda a: cited('seg_24BC_02.asm', a)
    assert c('10C4') == 'cmp byte ptr [0xa3f1], 0' and c('10CB') == 'lea di, [bp - 0x266]' and c('10E6') == 'call 0x637'          # the row `seeking <name>`
    assert c('10D1') == 'mov di, 0x1077'
    assert c('1131') == 'cmp byte ptr [0xa3f1], 0' and c('113A') == 'cmp word ptr [0xdf02], 0x98' and c('1140') == 'je 0x114f'
    assert [c(a) for a in ('1142', '1145', '1147', '114B', '114C')] == ['mov di, 0xdf08', 'push ds', 'push word ptr [0xdf02]', 'push cs', 'call 0xe82']
    assert c('114F') == 'cmp word ptr [0xdf02], 0x98' and c('1155') == 'jne 0x1164' and c('115D') == 'call 0x784' and c('1162') == 'jne 0x1108'     # the retry of the drive question
    assert check.DRIVE_NOT_READY == 0x98


def test_the_result_of_the_dos_call_is_the_error_word_or_the_handle():
    c = lambda a: cited('seg_24BC_02.asm', a)
    assert c('1029') == 'mov ax, word ptr es:[di + 0x12]' and c('102D') == 'and ax, 1' and c('1030') == 'cmp ax, 1'
    assert c('1037') == 'mov word ptr [0xdf04], ax' and c('103D') == 'mov word ptr [0xdf02], ax'              # carry set: the handle word is 0, the error word is the code
    assert c('1044') == 'mov word ptr [0xdf02], ax' and c('104D') == 'mov word ptr [0xdf04], ax'              # carry clear: the error word is 0, the handle word is AX


def test_the_flag_that_shows_errors_is_set_at_the_start():
    assert check.DATA_BYTES == {0xA3F1: 1, 0xA334: 3, 0xA336: 1}
    assert cited('seg_24BC_02.asm', '0EA2') == 'cmp byte ptr [0xa3f1], 0' and cited('seg_24BC_02.asm', '0EA7') == 'jne 0xeac' and cited('seg_24BC_02.asm', '0EA9') == 'jmp 0xfd2'


# ---------------------------------------------------------------- the table of codes

TABLE_CODES = [(3, '0EE2', '0EE7'), (5, '0EF3', '0EF8'), (8, '0F04', '0F09'), (0x25, '0F15', '0F1A'), (0x64, '0F26', '0F2B'), (0x65, '0F37', '0F3C'), (0x96, '0F48', '0F4D'),
               (0x98, '0F58', '0F5D'), (0x99, '0F68', '0F6D'), (0x9C, '0F78', '0F7D'), (0xA0, '0F88', '0F8D'), (0xA1, '0F98', '0F9D')]


@pytest.mark.parametrize('code,compare,load', TABLE_CODES)
def test_each_code_of_the_table_is_the_string_the_listing_loads(code, compare, load):
    c = lambda a: cited('seg_24BC_02.asm', a)
    assert c(compare) == (f'cmp ax, {code:#x}' if code > 9 else f'cmp ax, {code}')
    address = int(c(load).split('0x')[1], 16)
    lines = {a: t for f, a, t in check.DATA_LINES if f == 'seg_24BC_02.asm'}
    text = lines[f'{address:04X}'][len("pstr '"):-1]
    assert check.CODE_MESSAGES[code] == text and has('seg_24BC_02.asm', load)
    assert c(f'{int(load, 16) + 6:04X}') == 'call 0x66f'          # the string goes to the bar routine


def test_the_table_lists_exactly_these_codes_and_the_two_that_say_nothing():
    assert sorted(check.CODE_MESSAGES) == sorted(code for code, _, _ in TABLE_CODES)
    c = lambda a: cited('seg_24BC_02.asm', a)
    assert [c(a) for a in ('0EAC', '0EAF', '0EB2', '0EB4', '0EB7', '0EB9')] == ['mov ax, word ptr [bp + 6]', 'cmp ax, 0', 'je 0xeb9', 'cmp ax, 1', 'jne 0xebc', 'jmp 0xfd2']
    assert [c(a) for a in ('0EBC', '0EBF')] == ['cmp ax, 2', 'jne 0xee2'] and c('0EDC') == 'call 0x66f'
    assert [c(a) for a in ('0ED1', '0ED6', '0EDB')] == ['mov di, 0xd87', 'call far 26C9:0BD2', 'push cs']       # the name, then ` not found`
    assert [c(a) for a in ('0FAE', '0FC6', '0FC9', '0FCF')] == ['mov di, 0xe77', 'call 0x802', 'call far 26C9:0BD2', 'call 0x66f']      # `Dos error ` and the number


def test_the_error_text_of_a_code():
    assert check.error_text('SAVE1.95', 2) == 'SAVE1.95 not found'
    assert check.error_text('A' * 0x60, 2) == 'A' * 0x50 + ' not found'
    for code, text in check.CODE_MESSAGES.items():
        assert check.error_text('X', code) == text
    assert check.error_text('X', 4) == 'Dos error 4' and check.error_text('X', 0x2A) == 'Dos error 42' and check.error_text('X', 0x97) == 'Dos error 151'
    assert check.error_text('X', 0) is None and check.error_text('X', 1) is None
    assert check.error_text('X', 2, flag=0) is None and check.error_text('X', 3, flag=0) is None


def test_the_bar_row_is_the_prefix_and_the_text_centred_with_the_smaller_share_on_the_left():
    row = check.bar_row('SAVE1.95 not found')
    assert row == ' ' * 27 + 'ERROR: SAVE1.95 not found' and len(row) == 52
    assert check.bar_row('a') == ' ' * 36 + 'ERROR: a'                  # 8 characters: (80 - 8) // 2 = 36 on the left
    assert len(check.bar_row('abc')) - len('ERROR: abc') == (80 - len('ERROR: abc')) // 2
    assert check.bar_row('X' * 100) == ' ' * 0 + ('ERROR: ' + 'X' * 100)[:0x50]
    assert (check.ERROR_PREFIX, check.NOT_FOUND, check.BAR_LIMIT) == ('ERROR: ', ' not found', 0x50)


# ---------------------------------------------------------------- the bar and the key wait

def test_the_bar_saves_the_row_draws_it_waits_for_a_key_and_puts_the_row_back():
    c = lambda a: cited('seg_24BC_01.asm', a)
    assert [c(a) for a in ('068F', '0690')] == ['push cs', 'call 0x568'] and c('0693') == 'push 0x4f'
    assert [c(a) for a in ('069B', '069E', '069F', '06A0')] == ['mov di, 0x667', 'push cs', 'push di', 'call far 26C9:0B53'] and c('06AA') == 'call far 26C9:0BD2'
    assert [c(a) for a in ('06AF', '06B3', '06B7')] == ['call 0x5c8', 'call 0xc17', 'call 0x598'] and c('06BB') == 'retf 4'
    assert c('0657') == 'mov al, byte ptr [0xa334]' and c('0660') == 'call 0x5c8'                          # the notice's row (0637) is drawn with the attribute DS:A334
    assert c('0770') == 'push cs' and c('0771') == 'call 0xc17' and c('0775') == 'call 0x598' and c('076D') == 'call 0x637'


def test_the_row_is_saved_and_put_back_only_when_the_flags_allow():
    c = lambda a: cited('seg_24BC_01.asm', a)
    assert c('056B') == 'cmp byte ptr [0xa336], 0' and c('0572') == 'cmp word ptr [0xf872], 0x19' and c('0593') == 'call 0x1c2' and c('068F') == 'push cs'
    assert c('059B') == 'cmp byte ptr [0xa336], 0' and c('05A2') == 'cmp word ptr [0xf872], 0x19' and c('05C3') == 'call 0x1c2'
    assert c('0587') == 'add di, 0xfffe' if has('seg_24BC_01.asm', '0587') else c('0584') == 'add di, 0xfffe'
    assert c('058F') == 'push 0xa0' if has('seg_24BC_01.asm', '058F') else c('058F') == 'push 0xa0'


def test_the_key_wait_leaves_the_key_in_the_code_word():
    c = lambda a: cited('seg_24BC_02.asm', a)
    assert c('0C1A') == 'cmp word ptr [0xde8e], 0' and c('0C21') == 'mov ax, word ptr [0xde90]' and c('0C24') == 'mov word ptr [0xde88], ax'      # a queued key
    assert c('0C3E') == 'call 0xc58' and c('0C41') == 'or al, al' and c('0C43') == 'je 0xc3d'                                                       # else wait for one
    assert c('0C45') == 'mov ax, word ptr [0xde8c]' and c('0C48') == 'mov word ptr [0xde88], ax' and c('0C50') == 'mov ax, word ptr [0xde88]' and c('0C53') == 'mov word ptr [0xde8a], ax'
    assert c('0C57') == 'retf'


# ---------------------------------------------------------------- the viewer's side

def test_the_viewers_open_test_prints_the_notice_and_returns_at_once():
    c = lambda a: cited('seg_0006_02.asm', a)
    assert c('1507') == 'call far 232A:1250' and c('150C') == 'or al, al' and c('1510') == 'jne 0x1513' and c('1512') == 'inc ax'           # the flag: 1 when the open failed
    assert c('1514') == 'mov di, 0x14b7' and c('1519') == 'call far 232A:0098' and c('151E') == 'or al, al' and c('1520') == 'je 0x1525' and c('1522') == 'jmp 0x16b3'
    assert not has('seg_0006_02.asm', '1690') and not has('seg_0006_02.asm', '1695')      # the exit path that clears DS:DE88 is not the one taken
    assert cited('seg_232A_01.asm', '00BE') == 'cmp byte ptr [bp + 0xa], 0' and cited('seg_232A_01.asm', '00C9') == 'call far 24BC:0702'
    assert cited('seg_232A_01.asm', '00CE') == 'mov al, byte ptr [bp - 1]' and cited('seg_232A_01.asm', '00D2') == 'retf 6'


def test_the_lists_loop_tests_the_last_key_after_the_viewer_returns():
    c = lambda a: cited('seg_0006_03.asm', a)
    assert c('1B34') == 'cmp byte ptr [0xde88], 1' and c('1B39') == 'je 0x1b3e' and c('1B3B') == 'jmp 0x1ab2'
    assert check.ESCAPE == 1


def test_a_failed_open_shows_the_bar_then_the_notice_and_the_notice_key_decides():
    events, goes_on = check.failed_view('SAVE1.95', 'space')
    assert events == [('seeking', 'SAVE1.95'), ('bar', ' ' * 27 + 'ERROR: SAVE1.95 not found'), 'key',
                      ('notice', ' ' * 12 + 'Cannot find seasonal info for this year... : hit any key'), 'key'] and goes_on is True
    assert check.failed_view('SAVE1.95', 'Escape') == (events, False)
    for key in ('Return', 'Down', 'x'):
        assert check.failed_view('SAVE1.95', key)[1] is True
    assert check.ESCAPE_KEY == 'Escape'


def test_the_open_events_of_a_success_a_drive_that_is_not_ready_and_a_missing_file():
    assert check.open_events('SAVE1.95', 0) == ([('seeking', 'SAVE1.95')], True)
    assert check.open_events('SAVE1.95', 2) == ([('seeking', 'SAVE1.95'), ('bar', ' ' * 27 + 'ERROR: SAVE1.95 not found'), 'key'], False)
    assert check.open_events('SAVE1.95', 0x98) == ([('seeking', 'SAVE1.95')], False)
    assert check.open_events('SAVE1.95', 5) == ([('seeking', 'SAVE1.95'), ('bar', ' ' * 27 + 'ERROR: File access denied'), 'key'], False)
    assert check.open_events('SAVE1.95', 2, flag=0) == ([], False) and check.open_events('SAVE1.95', 0, flag=0) == ([], True)


# ---------------------------------------------------------------- the run

def errors_of(rec):
    return check.record_errors(rec, RUN)


def test_the_committed_record_holds():
    assert errors_of(RECORD) == [] and check.record_errors(RECORD) == [] and RECORD['task'] == 'T247'
    assert RECORD['emulator'] == 'DOSBox-X 2024.03.01 under Xvfb, runtime/driver/driver.py; produced by runs/T247/run.py'
    assert RECORD['keys'] == ['Return', 'Return', 'Escape', 'space', 'Return', 'space', 'Escape'] == [k for _, k in check.STEPS]
    assert RECORD['crafted_save_sha256'] == check.T246.CRAFTED_SHA


def test_the_screens_of_the_run_are_the_bar_and_the_notice_over_the_list():
    rows = RECORD['rows']
    assert rows['error']['last'] == rows['error-2']['last'] == '                           ERROR: SAVE1.95 not found'
    assert rows['notice']['last'] == rows['notice-2']['last'] == '            Cannot find seasonal info for this year... : hit any key'
    for tag in ('list', 'error', 'notice', 'list-again', 'error-2', 'notice-2'):
        assert rows[tag]['first'].strip() == 'SEASONAL LEAGUE AND CUP HISTORY               YEAR : 1994/95' and rows[tag]['menu'] is False
    assert rows['menu']['menu'] is True and not rows['menu']['first'].strip().startswith('SEASONAL')
    assert rows['list']['last'] == rows['list-again']['last'] and rows['list']['last'].lstrip().startswith('↑-next year')


def test_the_shots_and_the_files():
    shots = RECORD['shots']
    assert shots[check.SHOTS[0]] == shots[check.SHOTS[3]] and shots[check.SHOTS[1]] == shots[check.SHOTS[4]] and shots[check.SHOTS[2]] == shots[check.SHOTS[5]]
    assert len({shots[s] for s in check.SHOTS}) == 4          # the list, the bar, the notice and the menu
    t245 = json.loads((ROOT / 'runs/T245/viewer-r0001.json').read_text())['shots']
    assert shots[check.SHOTS[0]] == t245['01-history-list.png']['sha256'] and shots[check.SHOTS[6]] == t245['04-after-escape-2.png']['sha256']
    assert all(sorted(st['files']) == ['SAVE1.1-0'] for st in RECORD['steps'])
    assert check.T246.rewrites(RECORD['steps'], 'SAVE1.1-0') == ['step010-Escape']
    assert RECORD['names'] == RECORD['names_after'] == {'D731': 'SAVE1.1-0', 'D73E': 'C:\\SAVE1.1-0', 'D6EC': 'C:\\'}


def test_the_committed_screenshots_are_the_bar_and_the_notice():
    assert check.PNGS == {'02-error-bar.png': ((170, 0, 0), (239, 239, 239)), '03-notice.png': ((0, 40, 0), (0, 170, 170))}
    for name, colours in check.PNGS.items():
        data = (RUN / name).read_bytes()
        assert check.row_colours(data) == colours and hashlib.sha256(data).hexdigest() == RECORD['shots'][name]
    assert check.row_colours((RUN / '02-error-bar.png').read_bytes()) != check.row_colours((RUN / '03-notice.png').read_bytes())


def mutated(path, value):
    rec = copy.deepcopy(RECORD)
    node = rec
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return rec


def test_a_wrong_route_or_screenshots_list_is_refused():
    assert errors_of(mutated(['keys'], ['Return'])) == ['the steps are not the route']
    rec = copy.deepcopy(RECORD)
    del rec['rows']['menu']
    assert errors_of(rec) == ['the steps are not the route']
    rec = copy.deepcopy(RECORD)
    del rec['shots']['07-after-escape.png']
    assert 'the screenshots are not the run\'s' in errors_of(rec)


def test_a_first_step_that_is_not_the_crafted_save_is_refused():
    for field, value in (('sha256', '0' * 64), ('bytes', 1), ('week', 0), ('season', 2)):
        rec = copy.deepcopy(RECORD)
        rec['steps'][0]['files']['SAVE1.1-0'][field] = value
        assert errors_of(rec) == ['the first step is not the crafted save']


def test_names_that_are_not_the_games_are_refused():
    assert errors_of(mutated(['names', 'D731'], 'SAVE1.95')) == ['the names are not the game\'s before and after']
    assert errors_of(mutated(['names_after', 'D6EC'], 'C:\\ONE\\')) == ['the names are not the game\'s before and after']


@pytest.mark.parametrize('tag', ['error', 'error-2'])
def test_a_bar_row_or_a_screen_without_the_list_title_is_refused(tag):
    assert errors_of(mutated(['rows', tag, 'last'], 'ERROR: SAVE1.95 not found')) == [f'{tag}: not the red bar over the list']
    assert errors_of(mutated(['rows', tag, 'first'], 'something else')) == [f'{tag}: not the red bar over the list']


@pytest.mark.parametrize('tag', ['notice', 'notice-2'])
def test_a_notice_row_or_a_screen_without_the_list_title_is_refused(tag):
    assert errors_of(mutated(['rows', tag, 'last'], 'Cannot find seasonal info for this year... : hit any key')) == [f'{tag}: not the notice over the list']
    assert errors_of(mutated(['rows', tag, 'first'], 'something else')) == [f'{tag}: not the notice over the list']


def test_a_list_that_does_not_come_back_is_refused():
    bad = 'the list does not come back after a key that is not Escape'
    assert errors_of(mutated(['rows', 'list-again', 'first'], 'x')) == [bad]
    assert errors_of(mutated(['rows', 'list-again', 'last'], 'y')) == [bad]
    assert errors_of(mutated(['rows', 'list', 'first'], 'x')) == [bad]
    assert errors_of(mutated(['rows', 'list', 'last'], 'y')) == [bad]
    assert bad in errors_of(mutated(['shots', check.SHOTS[3]], '0' * 64))


def test_a_second_try_that_differs_or_screens_that_coincide_are_refused():
    bad = 'a second try does not show the same bar and notice'
    assert bad in errors_of(mutated(['shots', check.SHOTS[4]], '0' * 64))
    assert bad in errors_of(mutated(['shots', check.SHOTS[5]], '0' * 64))
    assert bad in errors_of(mutated(['shots', check.SHOTS[1]], RECORD['shots'][check.SHOTS[2]]))
    rec = copy.deepcopy(RECORD)
    rec['shots'][check.SHOTS[2]] = rec['shots'][check.SHOTS[0]]
    rec['shots'][check.SHOTS[5]] = rec['shots'][check.SHOTS[0]]
    assert bad in errors_of(rec)


def test_a_menu_that_does_not_come_after_escape_is_refused():
    bad = 'Escape at the notice does not end the list'
    assert errors_of(mutated(['rows', 'menu', 'menu'], False)) == [bad]
    assert errors_of(mutated(['rows', 'menu', 'first'], '  SEASONAL LEAGUE AND CUP HISTORY')) == [bad]
    assert errors_of(mutated(['rows', 'notice-2', 'menu'], True)) == [bad]


def test_files_that_are_not_the_games_alone_written_once_are_refused():
    rec = copy.deepcopy(RECORD)
    rec['steps'][-1]['files']['SAVE1.95'] = dict(rec['steps'][-1]['files']['SAVE1.1-0'])
    assert errors_of(rec) == ['another file appeared in the game directory']
    rec = copy.deepcopy(RECORD)
    rec['steps'][-1]['files']['SAVE1.1-0']['ctime_ns'] += 1
    assert errors_of(rec) == ['the game file is not written once, by the new season, before the list']
    rec = copy.deepcopy(RECORD)
    for st in rec['steps']:
        if st['tag'] == 'step010-Escape':
            st['files']['SAVE1.1-0']['ctime_ns'] = rec['steps'][0]['files']['SAVE1.1-0']['ctime_ns']
    assert errors_of(rec) == ['the game file is not written once, by the new season, before the list']


def test_a_screenshot_that_is_not_the_recorded_one_or_not_in_the_colours_is_refused(tmp_path):
    for name in check.PNGS:
        (tmp_path / name).write_bytes((RUN / name).read_bytes())
    assert check.record_errors(RECORD, tmp_path) == []
    (tmp_path / '02-error-bar.png').write_bytes((RUN / '03-notice.png').read_bytes())
    assert check.record_errors(RECORD, tmp_path) == ['02-error-bar.png: digest']
    rec = copy.deepcopy(RECORD)
    rec['shots']['02-error-bar.png'] = hashlib.sha256((RUN / '03-notice.png').read_bytes()).hexdigest()
    assert check.record_errors(rec, tmp_path)[-1:] == ['02-error-bar.png: the 25th row is not in the colours of the attribute']


def test_the_record_is_made_from_a_run_of_the_script(tmp_path):
    for name in check.SHOTS:
        (tmp_path / name).write_bytes(name.encode())
    lines = [f'row {i}' for i in range(25)]
    raw = {'crafted_save_sha256': 'ab', 'before': {'D731': 'X'}, 'after': {'D731': 'Y'},
           'screens': {tag: (lines + ['PLAY NEXT GAME'] if tag == 'menu' else lines) for tag, _ in check.STEPS},
           'files': {'t1': {'SAVE1.1-0': {'sha256': 'ab', 'bytes': 3, 'ctime_ns': 9, 'mtime_ns': 8, 'week_byte': 1, 'season_byte': 2, 'year_word': 1995}}}}
    (tmp_path / 'files.json').write_text(json.dumps(raw))
    rec = check.make_record(tmp_path)
    assert rec['task'] == 'T247' and rec['keys'] == [k for _, k in check.STEPS] and rec['names'] == {'D731': 'X'} and rec['names_after'] == {'D731': 'Y'}
    assert rec['rows']['menu'] == {'first': 'row 0', 'last': 'row 24', 'menu': True} and rec['rows']['list']['menu'] is False
    assert rec['steps'] == [{'tag': 't1', 'files': {'SAVE1.1-0': {'sha256': 'ab', 'bytes': 3, 'ctime_ns': 9, 'week': 1, 'season': 2}}}]
    assert rec['shots'][check.SHOTS[0]] == hashlib.sha256(check.SHOTS[0].encode()).hexdigest()
    assert rec['crafted_save_sha256'] == 'ab' and rec['emulator'] == RECORD['emulator']


def test_the_two_main_colours_are_the_two_most_common_the_more_common_first():
    import collections
    assert check.main_colours(collections.Counter({(3, 3, 3): 1, (1, 1, 1): 5, (2, 2, 2): 3})) == ((1, 1, 1), (2, 2, 2))
    assert check.main_colours(collections.Counter({(1, 1, 1): 1})) == ((1, 1, 1),)


def test_a_model_that_does_not_end_the_list_on_escape_is_refused(monkeypatch):
    real = check.failed_view
    monkeypatch.setattr(check, 'failed_view', lambda name, key: (real(name, key)[0], True))
    assert errors_of(RECORD) == ['the model']
