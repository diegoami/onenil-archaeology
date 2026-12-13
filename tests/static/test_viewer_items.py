"""T248 (F244): the six items of the seasonal history viewer are the game's own screens on the seasonal game; the viewer flag DS:8606 makes the club browser read-only and the squads full."""
import collections
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t248_check", ROOT / "runs/T248/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())
RUN = check.HERE / 'run-r0001'


def cited(name, addr):
    return dict((a, t) for f, a, t in check.CITED if f == name)[addr]


# ---------------------------------------------------------------- the listing

def test_the_listing_holds_every_cited_instruction_byte_and_word():
    assert check.listing_errors() == []
    assert (len(check.CITED), len(check.DATA_BYTES), len(check.OVERLAY_WORDS)) == (276, 1, 2)


def test_a_changed_instruction_byte_or_word_is_refused(monkeypatch):
    cited_all = list(check.CITED)
    for i in (0, 100, len(cited_all) - 1):
        f, a, t = cited_all[i]
        monkeypatch.setattr(check, 'CITED', cited_all[:i] + [(f, a, t + ' ')] + cited_all[i + 1:])
        assert check.listing_errors() == [f'{f} {a}: {t} ']
    monkeypatch.setattr(check, 'CITED', cited_all)
    monkeypatch.setattr(check, 'DATA_BYTES', {0x8606: 1})
    assert check.listing_errors() == ['DS:8606']
    monkeypatch.setattr(check, 'DATA_BYTES', {0x8606: 0})
    monkeypatch.setattr(check, 'OVERLAY_WORDS', (b'division', b'apply for jobs'))
    assert check.listing_errors() == ['DS:63A8: apply for jobs']
    monkeypatch.setattr(check, 'OVERLAY_SPAN', 0x20)
    assert check.listing_errors() == ['DS:63A8: apply for jobs']          # the second word lies beyond 0x20 bytes
    monkeypatch.setattr(check, 'OVERLAY_WORDS', (b'division', b'apply for job'))
    assert check.listing_errors() == ['DS:63A8: apply for job']


def test_the_viewer_sets_and_clears_the_flag_and_dispatches_the_items():
    assert cited('seg_0006_02.asm', '154E') == 'mov byte ptr [0x8606], 1' and cited('seg_0006_02.asm', '16AE') == 'mov byte ptr [0x8606], 0'
    c = lambda a: cited('seg_0006_02.asm', a)
    assert c('160A') == 'mov di, 0x28' and c('160F') == 'push 7' and c('1611') == 'call far 232A:0F8B'
    assert c('1616') == 'cmp byte ptr [0xde88], 1' and c('1623') == 'cmp byte ptr [0xde88], 0xd' and c('1631') == 'cmp byte ptr [0xde88], 2'
    calls = {1: ('1641', 'call far 01EF:4743'), 2: ('164C', 'call far 01EF:48DB'), 4: ('1663', 'call far 01EF:1D7A')}
    for item, (at, text) in calls.items():
        assert c(at) == text
    assert c('163F') == 'push 1' and c('1657') == 'push 2' and c('165A') == 'call 0x7a1' and c('1677') == 'push 5' and c('167A') == 'call 0x7a1' and c('166E') == 'call 0xf7b'
    assert [c(a) for a in ('163B', '1648', '1653', '165F', '166A', '1673', '167F')] == [f'cmp al, {n}' for n in range(1, 8)]
    assert check.BROWSER_MODE == {3: 2, 6: 5} and check.T244.ITEM_CALLS[3] == '0006:07A1(2)' and check.T244.ITEM_CALLS[6] == '0006:07A1(5)'


def test_the_browser_tests_the_flag_the_mode_the_position_and_the_manager_s_club():
    c = lambda a: cited('seg_0006_01.asm', a)
    assert [c(a) for a in ('080B', '080E', '0810', '0813')] == ['mov al, byte ptr [bp - 0xd]', 'xor ah, ah', 'add ax, word ptr [bp - 8]', 'dec ax']
    assert c('0816') == 'mov al, byte ptr [di - 0x282b]' and c('081C') == 'mov word ptr [bp - 0xa], ax'                       # the club: DS:D7D5 + position
    assert c('081F') == 'cmp byte ptr [0x8606], 0' and c('0824') == 'jne 0x846' and c('0826') == 'cmp byte ptr [bp + 6], 5' and c('082A') == 'jne 0x846'
    assert c('0835') == 'cmp ax, 0x51' and c('0838') == 'jae 0x846' and c('083D') == 'call far 1B55:0E7A' and c('0842') == 'or al, al' and c('0844') == 'je 0x84a'
    assert c('0846') == 'mov al, 0' and c('084A') == 'mov al, 1' and c('084C') == 'mov byte ptr [bp - 5], al'
    e = lambda a: cited('seg_1B55_02.asm', a)
    assert e('0E7E') == 'mov al, byte ptr [0xdcba]' and e('0E88') == 'mov al, byte ptr [0xdcbb]' and e('0E83') == 'cmp ax, word ptr [bp + 6]' and e('0E8D') == 'cmp ax, word ptr [bp + 6]'
    assert check.JOB_MODE == 5 and check.JOB_LIMIT == 0x51 and check.FIXTURE_MODE == 2


def test_the_legend_is_decoded_only_when_the_job_is_offered():
    c = lambda a: cited('seg_0006_01.asm', a)
    assert c('0895') == 'cmp byte ptr [bp + 6], 0' and c('0899') == 'jne 0x8a1' and c('089C') == 'call 0x645'
    assert c('08A1') == 'cmp byte ptr [bp - 5], 0' and c('08A5') == 'je 0x8b6' and c('08A7') == 'mov di, 0x63a8' and c('08B1') == 'call far 232A:052F'
    assert check.OVERLAY == 0x63A8


def test_the_keys_return_and_space_of_the_browser():
    c = lambda a: cited('seg_0006_01.asm', a)
    assert c('09CD') == 'cmp al, 2' and c('09D1') == 'cmp byte ptr [bp + 6], 0' and c('09DF') == 'call 0x149'
    assert c('09E4') == 'cmp byte ptr [bp + 6], 3' and c('09EA') == 'mov byte ptr [bp - 1], 1'
    assert c('09F0') == 'cmp byte ptr [bp + 6], 2' and c('09F9') == 'call far 1B55:4119'
    assert c('0A00') == 'cmp byte ptr [bp - 5], 0' and c('0A04') == 'je 0xa14' and c('0A09') == 'call 0x1d0' and c('0A0C') == 'or al, al' and c('0A0E') == 'je 0xa14' and c('0A10') == 'mov byte ptr [bp - 1], 1'
    assert c('0A30') == 'cmp al, 0x20' and c('0A34') == 'cmp byte ptr [bp + 6], 0' and c('0A4C') == 'call far 0AB9:AD43' and c('0A56') == 'call far 01EF:0F98'
    assert c('0A7F') == 'cmp byte ptr [bp - 1], 0' and c('0A85') == 'jmp 0x803'                       # the browser goes on unless its leave byte is set
    assert (check.RETURN, check.SPACE) == (2, 0x20) and (check.MODE_CHOOSE, check.MODE_SELECT, check.MODE_WATCH) == (0, 3, 2)


def test_the_job_application_is_a_question_and_the_manager_taking_the_club():
    c = lambda a: cited('seg_0006_01.asm', a)
    assert c('01D0') == 'enter 0x208, 0' and c('0240') == 'call far 232A:0098' and c('0270') == 'call far 232A:06E5' and c('02B8') == 'call far 01EF:38C0' and c('02BD') == 'mov byte ptr [bp - 1], 1'


def test_the_squad_screen_takes_its_mode_from_the_flag_and_the_manager_s_club():
    c = lambda a: cited('seg_01EF_02.asm', a)
    assert c('0FB0') == 'cmp byte ptr [0x8606], 0' and c('0FB5') == 'jne 0xfe1' and c('0FC3') == 'mov al, byte ptr [di - 0x2347]' and c('0FC9') == 'cmp ax, word ptr [bp + 6]' and c('0FCC') == 'je 0xfe1'
    assert c('0FDA') == 'cmp byte ptr [di - 0x2347], 0' and c('0FDF') == 'jne 0xfe7' and c('0FE1') == 'mov byte ptr [bp - 2], 0' and c('0FE7') == 'mov byte ptr [bp - 2], 2'
    assert c('0FF0') == 'mov al, byte ptr [bp - 2]' and c('0FF4') == 'call far 0AB9:AD43'


# ---------------------------------------------------------------- the model

@pytest.mark.parametrize('viewer,mode,index,club,expected', [
    (False, 5, 10, 30, True), (True, 5, 10, 30, False), (False, 4, 10, 30, False), (False, 6, 10, 30, False), (False, 0, 10, 30, False),
    (False, 5, 0x50, 30, True), (False, 5, 0x51, 30, False), (False, 5, 0x52, 30, False), (False, 5, 0, 30, True),
    (False, 5, 10, 7, False), (False, 5, 10, 9, False), (True, 5, 0x51, 7, False)])
def test_the_job_is_offered_to_a_club_of_the_first_positions_that_is_no_manager_s_outside_the_viewer(viewer, mode, index, club, expected):
    assert check.job_offered(viewer, mode, index, club, (7, 9)) is expected


def test_a_manager_s_club_and_the_position_of_a_cursor():
    assert check.is_manager_club(7, (7, 9)) and check.is_manager_club(9, (7, 9)) and not check.is_manager_club(8, (7, 9)) and not check.is_manager_club(7, (0, 0))
    assert check.position(1, 1) == 1 and check.position(16, 1) == 16 and check.position(1, 17) == 17 and check.position(3, 33) == 35
    assert check.position(1, 1) - 1 < check.JOB_LIMIT and check.position(0x50, 1) - 1 == 0x4F


def test_what_the_key_return_does_in_each_mode():
    assert [check.return_action(m, False) for m in range(7)] == ['choose', None, 'watch', 'select', None, None, None]
    assert [check.return_action(m, True) for m in range(7)] == ['choose', 'apply', 'watch', 'select', 'apply', 'apply', 'apply']


def test_the_legend_of_the_browser():
    assert check.legend_drawn(False, 0) == 'own' and check.legend_drawn(True, 0) == 'own'
    assert check.legend_drawn(True, 5) == 'job' and check.legend_drawn(False, 5) is None and check.legend_drawn(False, 2) is None


@pytest.mark.parametrize('viewer,club,own,expected', [
    (True, 30, 7, 0), (True, 7, 7, 0), (True, 30, 0, 0), (False, 30, 7, 2), (False, 7, 7, 0), (False, 30, 0, 0), (False, 0, 7, 2)])
def test_the_mode_of_the_squad_screen(viewer, club, own, expected):
    assert check.squad_mode(viewer, club, own) == expected


# ---------------------------------------------------------------- the decoded table

def test_the_reading_is_a_table_that_obeys_the_identities():
    assert check.table_errors(check.READING) == [] and len(check.READING) == 16 and all(len(r) == 10 for r in check.READING)
    assert [list(r) for r in check.READING] == RECORD['table'] == RECORD['table_repeat']


@pytest.mark.parametrize('row,column,value,error', [
    (3, 0, 28, 'P is not the sum of the results'), (3, 9, 37, 'PTS is not two points a win and one a draw'),
    (5, 9, 40, 'the order is not by points')])
def test_a_table_that_breaks_an_identity_is_refused(row, column, value, error):
    table = [list(r) for r in check.READING]
    table[row][column] = value
    assert error in check.table_errors(table)


def test_a_table_whose_goals_or_results_do_not_balance_is_refused():
    for column in (1, 2, 3, 4, 5, 6, 7, 8):
        table = [list(r) for r in check.READING]
        table[0][column] += 1
        assert 'the goals or the results do not balance' in check.table_errors(table)
    table = [list(r) for r in check.READING]
    assert check.table_errors(table[:15]) == ['the table is not 16 rows of 10 numbers'] == check.table_errors([r[:9] for r in table])
    assert check.table_errors(table + [table[0]]) == ['the table is not 16 rows of 10 numbers']


# ---------------------------------------------------------------- the run

def errors_of(rec):
    return check.record_errors(rec, RUN)


def mutated(path, value):
    rec = copy.deepcopy(RECORD)
    node = rec
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    if path[0] == 'shots':
        rec['repeat'][path[1]] = value              # the second run must agree, or the screenshots are refused first
    return rec


def test_the_committed_record_holds():
    assert errors_of(RECORD) == [] and check.record_errors(RECORD) == [] and RECORD['task'] == 'T248'
    assert RECORD['emulator'] == 'DOSBox-X 2024.03.01 under Xvfb, runtime/driver/driver.py; produced by runs/T248/run.py'
    assert RECORD['keys'] == check.ROUTE and len(check.ROUTE) == 2 + 6 * 3 + 5 + 2
    assert RECORD['shots'] == RECORD['repeat'] and len(RECORD['shots']) == 21 == len(check.SHOT_FILES) == len(check.SHOTS)


def test_the_screens_of_the_run():
    s = {k[:-4]: v for k, v in RECORD['shots'].items()}
    assert s['item1-back'] == s['02-viewer'] and s['end-1'] == s['01-history-list']
    assert len({s[f'item{i}'] for i in check.ITEMS}) == 6 and len({s[f'item{i}-back'] for i in check.ITEMS}) == 6
    assert s['item6-return'] == s['item6'] and s['item6-return-2'] == s['item6-down'] != s['item6'] and s['item6-space-esc'] == s['item6-down'] != s['item6-space']


def test_the_files_of_the_run():
    seasonal, current = RECORD['files']['SAVE1.95'], RECORD['files']['SAVE1.1-0']
    assert (seasonal['week'], seasonal['season'], seasonal['bytes']) == (0x39, 1, 194426) == (check.SEASON_WEEK, check.SEASON_BYTE, check.T246.SIZE)
    assert (current['week'], current['season']) == (0, 2) and current['sha256'] != seasonal['sha256']
    assert RECORD['source_week_byte'] == 0x35 and RECORD['crafted_save_sha256'] != RECORD['source_save_sha256']
    assert RECORD['names'] == {'D731': 'SAVE1.1-0', 'D73E': 'C:\\SAVE1.1-0', 'D6EC': 'C:\\'}


def test_the_highlight_cells_of_the_menu():
    assert check.MENU_ROW == {1: 6, 2: 8, 3: 10, 4: 12, 5: 14, 6: 16} and list(check.HIGHLIGHT_COLUMNS) == list(range(58, 78))
    viewer = (RUN / '02-viewer.png').read_bytes()
    assert check.cells_in(viewer, viewer) == {}
    cells = check.cells_in(viewer, (RUN / 'item4-back.png').read_bytes())
    assert sorted(cells) == [6, 12] and all(c == set(range(58, 78)) for c in cells.values())
    assert check.cells_in(viewer, (RUN / 'item6.png').read_bytes()) != cells


def test_a_wrong_set_of_screenshots_or_a_run_that_differs_is_refused():
    rec = copy.deepcopy(RECORD)
    del rec['shots']['end-2.png']
    assert errors_of(rec) == ['the screenshots are not the two runs\'']
    assert errors_of(mutated(['repeat', 'item3.png'], '0' * 64)) == ['the screenshots are not the two runs\'']
    rec = copy.deepcopy(RECORD)
    rec['repeat']['x.png'] = rec['shots']['x.png'] = '0' * 64
    assert errors_of(rec) == ['the screenshots are not the two runs\'']


def test_a_wrong_route_or_a_second_table_is_refused():
    bad = 'the keys are not the route, or the second run decoded another table'
    assert errors_of(mutated(['keys'], RECORD['keys'][:-1])) == [bad]
    other = copy.deepcopy(RECORD['table'])
    other[0][0] += 1
    assert bad in errors_of(mutated(['table_repeat'], other))


def test_screens_that_coincide_or_come_back_wrong_are_refused():
    s = RECORD['shots']
    nine = 'the six items, the list, the menu and the end are not nine different screens'
    assert errors_of(mutated(['shots', 'item2.png'], s['item1.png']))[0] == nine
    assert nine in errors_of(mutated(['shots', 'item2.png'], s['02-viewer.png']))
    assert nine in errors_of(mutated(['shots', 'end-2.png'], s['01-history-list.png']))
    back = 'the menu does not come back with the item highlighted'
    assert back in errors_of(mutated(['shots', 'item1-back.png'], s['item2-back.png']))
    assert back in errors_of(mutated(['shots', 'item2-back.png'], s['item3-back.png']))
    ends = 'Escape does not end the viewer into the list, then the list into the menu'
    assert ends in errors_of(mutated(['shots', 'end-1.png'], s['item1.png']))
    assert ends in errors_of(mutated(['shots', 'end-2.png'], s['02-viewer.png']))
    assert ends in errors_of(mutated(['shots', 'end-2.png'], s['end-1.png']))


def test_a_browser_that_answers_return_or_a_space_that_does_not_come_back_is_refused():
    s = RECORD['shots']
    inert = 'Return is not inert in the browser of the clubs'
    assert inert in errors_of(mutated(['shots', 'item6-return.png'], s['item6-down.png']))
    assert inert in errors_of(mutated(['shots', 'item6-return-2.png'], s['item6.png']))
    assert inert in errors_of(mutated(['shots', 'item6-down.png'], s['item6.png']))
    squad = 'the space bar does not show a squad screen that Escape leaves'
    assert squad in errors_of(mutated(['shots', 'item6-space.png'], s['item6-down.png']))
    assert squad in errors_of(mutated(['shots', 'item6-space.png'], s['item6.png']))
    assert squad in errors_of(mutated(['shots', 'item6-space-esc.png'], s['item6-space.png']))


def test_a_table_other_than_the_reading_the_names_and_the_files_are_checked():
    table = copy.deepcopy(RECORD['table'])
    table[1][7] += 1
    table[1][8] += 1
    rec = mutated(['table'], table)
    rec['table_repeat'] = table
    assert 'the decoded table is not the one the screen shows' in errors_of(rec)
    assert errors_of(mutated(['names', 'D731'], 'SAVE1.95')) == ['the names are not the game\'s']
    for field, value in (('week', 0), ('season', 2), ('bytes', 1)):
        assert errors_of(mutated(['files', 'SAVE1.95', field], value)) == ['the seasonal file is not the game a week back']
    cur = 'the current game is not the new season\'s, other than the seasonal file'
    assert errors_of(mutated(['files', 'SAVE1.1-0', 'week'], 1)) == [cur] and errors_of(mutated(['files', 'SAVE1.1-0', 'season'], 3)) == [cur]
    assert errors_of(mutated(['files', 'SAVE1.1-0', 'sha256'], RECORD['files']['SAVE1.95']['sha256'])) == [cur]
    rec = copy.deepcopy(RECORD)
    del rec['files']['SAVE1.1-0']
    assert errors_of(rec) == [cur]
    rec = copy.deepcopy(RECORD)
    del rec['files']['SAVE1.95']
    assert 'the seasonal file is not the game a week back' in errors_of(rec)
    save = 'the save was not crafted'
    assert errors_of(mutated(['source_week_byte'], 0x39)) == [save]
    assert errors_of(mutated(['source_save_sha256'], RECORD['crafted_save_sha256'])) == [save]


def test_a_screenshot_that_is_not_the_recorded_one_or_has_the_wrong_highlight_is_refused(tmp_path):
    for name in check.SHOT_FILES:
        (tmp_path / name).write_bytes((RUN / name).read_bytes())
    assert check.record_errors(RECORD, tmp_path) == []
    (tmp_path / 'item2.png').write_bytes((RUN / 'item3.png').read_bytes())
    assert check.record_errors(RECORD, tmp_path) == ['item2: digest']
    (tmp_path / 'item2.png').write_bytes((RUN / 'item2.png').read_bytes())
    (tmp_path / 'item3-back.png').write_bytes((RUN / 'item2-back.png').read_bytes())
    rec = copy.deepcopy(RECORD)
    rec['shots']['item3-back.png'] = rec['repeat']['item3-back.png'] = hashlib.sha256((RUN / 'item2-back.png').read_bytes()).hexdigest()
    assert 'item3-back: the highlight is not on the item\'s row' in check.record_errors(rec, tmp_path)


def test_the_record_is_made_from_two_runs_of_the_script(tmp_path):
    runs = []
    for k in (1, 2):
        d = tmp_path / f'r{k}'
        d.mkdir()
        for name in check.SHOT_FILES:
            (d / name).write_bytes(f'{name}{k % 1}'.encode())
        raw = {'source_save_sha256': 'aa', 'crafted_save_sha256': 'bb', 'source_week_byte': 7, 'table': [[k]], 'before': {'D731': 'X'},
               'files': {'t1': {'SAVE1.1-0': {'sha256': 'c', 'bytes': 3, 'ctime_ns': 9, 'mtime_ns': 8, 'week_byte': 1, 'season_byte': 2, 'year_word': 1995}},
                         't2': {'SAVE1.95': {'sha256': 'd', 'bytes': 4, 'ctime_ns': 9, 'mtime_ns': 8, 'week_byte': 5, 'season_byte': 6, 'year_word': 1995}}}}
        (d / 'files.json').write_text(json.dumps(raw))
        runs.append(d)
    rec = check.make_record(*runs)
    assert rec['task'] == 'T248' and rec['keys'] == check.ROUTE and rec['names'] == {'D731': 'X'} and rec['table'] == [[1]] and rec['table_repeat'] == [[2]]
    assert rec['files'] == {'SAVE1.95': {'sha256': 'd', 'bytes': 4, 'week': 5, 'season': 6}}
    assert rec['crafted_save_sha256'] == 'bb' and rec['source_save_sha256'] == 'aa' and rec['source_week_byte'] == 7 and rec['emulator'] == RECORD['emulator']
    assert rec['shots']['item1.png'] == hashlib.sha256(b'item1.png0').hexdigest() == rec['repeat']['item1.png'] and len(rec['shots']) == 21
