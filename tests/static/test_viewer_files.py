"""T246 (F242): why the seasonal history viewer returns to the current game: DS:D731 lies inside the 82-byte path record DS:D6EC that 1B55:7A5D and 7991 put back."""
import copy
import hashlib
import importlib.util
import json
import struct
import sys
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t246_check", ROOT / "runs/T246/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())
CONTROL, EDITED = RECORD['runs']['run-r0001'], RECORD['runs']['run-r0002']
EDITED_PNG = (check.HERE / 'run-r0002' / check.SHOTS[3]).read_bytes()
CONTROL_PNG = (ROOT / 'runs/T245/run-r0001' / check.SHOTS[3]).read_bytes()
LISTING = {}


def cited(name, addr):
    return dict((a, t) for f, a, t in check.CITED if f == name)[addr]


# ---------------------------------------------------------------- the listing

def test_the_listing_holds_every_cited_instruction():
    assert check.listing_errors() == [] and len(check.CITED) == 297
    assert check.layout_errors() == []


def test_a_changed_cited_instruction_is_refused(monkeypatch):
    cited_all = list(check.CITED)
    for i in (0, 100, len(cited_all) - 1):
        f, a, t = cited_all[i]
        monkeypatch.setattr(check, 'CITED', cited_all[:i] + [(f, a, t + ' ')] + cited_all[i + 1:])
        assert check.listing_errors() == [f'{f} {a}: {t} ']
    monkeypatch.setattr(check, 'CITED', cited_all + [('seg_1B55_12.asm', '7A5E', 'nop')])
    assert len(check.listing_errors()) == 1


def test_the_splitter_stores_the_directory_at_the_start_and_the_name_at_0x45():
    c = lambda a: cited('seg_24BC_03.asm', a)
    assert c('14FC') == 'lds si, ptr [bp + 0xa]'                     # the path to split is the first argument
    assert [c(a) for a in ('1748', '174B', '174C', '174D', '174F')] == ['les di, ptr [bp + 6]', 'push es', 'push di', 'push 0x44', 'call far 26C9:0B6D']
    assert [c(a) for a in ('175B', '175E', '175F', '1760', '1762')] == ['les di, ptr [bp + 6]', 'push es', 'push di', 'push 0x44', 'call far 26C9:0B6D']
    assert [c(a) for a in ('18E3', '18E6', '18EA', '18EB', '18EC', '18EE', '18F4')] == [
        'les di, ptr [bp + 6]', 'add di, 0x45', 'push es', 'push di', 'push 0xc', 'call far 26C9:0B6D', 'retf 8']
    assert (check.NAME_AT, check.DIR_MAX, check.NAME_MAX) == (0x45, 0x44, 12)


def test_the_move_copies_from_the_first_argument_to_the_second():
    c = lambda a: cited('seg_26C9_02.asm', a)
    assert c('0A16') == 'lds si, ptr ss:[bx + 0xa]' and c('0A1A') == 'les di, ptr ss:[bx + 6]' and c('0A1E') == 'mov cx, word ptr ss:[bx + 4]'
    assert c('0A23') == 'rep movsb byte ptr es:[di], byte ptr [si]'
    assert c('0B72') == 'lds si, ptr ss:[bx + 0xa]' and c('0B76') == 'les di, ptr ss:[bx + 6]' and c('0B7A') == 'mov cx, word ptr ss:[bx + 4]'
    assert c('0B7E') == 'lodsb al, byte ptr [si]' and c('0B7F') == 'cmp al, cl' and c('0B85') == 'stosb byte ptr es:[di], al'


def test_the_load_keeps_and_puts_back_the_whole_record():
    c = lambda a: cited('seg_1B55_12.asm', a)
    # kept: the record is the source (first), a local the destination, 0x52 bytes
    assert [c(a) for a in ('7A93', '7A96', '7A97', '7A98', '7A9B', '7A9C', '7A9D', '7A9F')] == [
        'mov di, 0xd6ec', 'push ds', 'push di', 'lea di, [bp - 0x60]', 'push ss', 'push di', 'push 0x52', 'call far 26C9:0A12']
    # put back: the local is the source, the record the destination, the same size
    assert [c(a) for a in ('7AF2', '7AF5', '7AF6', '7AF7', '7AFA', '7AFB', '7AFC', '7AFE')] == [
        'lea di, [bp - 0x60]', 'push ss', 'push di', 'mov di, 0xd6ec', 'push ds', 'push di', 'push 0x52', 'call far 26C9:0A12']
    # the name goes to DS:D731 (up to 12) between the two
    assert [c(a) for a in ('7AA4', '7AA9', '7AAE', '7AB0')] == ['lea di, [bp - 0xe]', 'mov di, 0xd731', 'push 0xc', 'call far 26C9:0B6D']
    # the path string DS:D73E is kept and put back as a string of at most 0x50
    assert c('7A81') == 'mov di, 0xd73e' and c('7A8C') == 'push 0x50' and c('7B09') == 'mov di, 0xd73e' and c('7B0E') == 'push 0x50'
    assert c('7B15') == 'leave' and c('7B16') == 'retf 4'          # nothing after the two puts back touches DS:D731
    assert not [a for f, a, t in check.CITED if f == 'seg_1B55_12.asm' and '7AFE' < a <= '7B16' and ('0xd731' in t or '0xd6ec' in t)]


def test_the_seasonal_save_keeps_and_puts_back_the_whole_record_too():
    c = lambda a: cited('seg_1B55_12.asm', a)
    assert [c(a) for a in ('79B6', '79BB', '79C0', '79C2')] == ['mov di, 0xd6ec', 'lea di, [bp - 0x52]', 'push 0x52', 'call far 26C9:0A12']
    assert [c(a) for a in ('7A30', '7A35', '7A3A', '7A3C')] == ['lea di, [bp - 0x52]', 'mov di, 0xd6ec', 'push 0x52', 'call far 26C9:0A12']
    assert c('79FA') == 'mov di, 0xd731' and c('79FF') == 'push 0xc'
    assert not [a for f, a, t in check.CITED if f == 'seg_1B55_12.asm' and '7A3C' < a <= '7A5C' and ('0xd731' in t or '0xd6ec' in t)]


def test_the_viewer_frame_calls_the_current_game_save_and_the_load_of_d731():
    c = lambda a: cited('seg_0006_02.asm', a)
    assert c('1529') == 'call far 1B55:0DE2' and c('153E') == 'call far 1B55:7A5D'
    assert c('169F') == 'mov di, 0xd731' and c('16A4') == 'call far 1B55:7A5D' and c('16AE') == 'mov byte ptr [0x8606], 0'
    assert cited('seg_1B55_02.asm', '0DEB') == 'call 0xc3a' and cited('seg_1B55_02.asm', '0DE6') == 'push 0' and cited('seg_1B55_02.asm', '0DE8') == 'push 0'
    assert cited('seg_1B55_01.asm', '0339') == 'call far 24BC:14EE' and cited('seg_1B55_01.asm', '0334') == 'mov di, 0xd6ec'


# ---------------------------------------------------------------- the model

def test_the_addresses_make_one_record():
    assert (check.PATH_RECORD, check.NAME_STRING, check.FILE_STRING) == (0xD6EC, 0xD731, 0xD73E)
    assert (check.NAME_AT, check.FILE_AT, check.RECORD_BYTES) == (0x45, 0x52, 0x52)
    assert check.NAME_AT + 1 + check.NAME_MAX == check.RECORD_BYTES and check.DIR_MAX + 1 == check.NAME_AT
    assert check.FILE_AT + check.FILE_MAX + 1 == check.IMAGE_BYTES == 0x52 + 0x51


@pytest.mark.parametrize('attr,value,errors', [
    ('NAME_STRING', 0xD732, ['addresses', 'record layout']), ('PATH_RECORD', 0xD6ED, ['addresses', 'record layout']), ('FILE_STRING', 0xD73F, ['addresses']),
    ('NAME_MAX', 11, ['record layout']), ('DIR_MAX', 0x45, ['record layout']), ('RECORD_BYTES', 0x53, ['record layout'])])
def test_a_changed_address_or_size_breaks_the_layout(monkeypatch, attr, value, errors):
    monkeypatch.setattr(check, attr, value)
    if attr in ('NAME_STRING', 'PATH_RECORD', 'FILE_STRING'):
        monkeypatch.setattr(check, 'NAME_AT', check.NAME_STRING - check.PATH_RECORD)
        monkeypatch.setattr(check, 'FILE_AT', check.FILE_STRING - check.PATH_RECORD)
    assert check.layout_errors() == errors


def test_strings_are_stored_cut_to_their_limit_and_leave_the_bytes_after_them():
    mem = bytearray(b'\xAA' * 40)
    check.put(mem, 2, 'ABCDEFG', 5)
    assert bytes(mem[:10]) == b'\xAA\xAA\x05ABCDE\xAA\xAA' and check.get(mem, 2, 5) == 'ABCDE'
    assert check.get(mem, 2, 3) == 'ABC' and check.get(mem, 2, 9) == 'ABCDE'
    check.put(mem, 2, '', 5)
    assert check.get(mem, 2, 5) == '' and mem[3] == ord('A')


def test_the_splitter_stores_the_directory_and_the_name_in_the_record():
    mem = bytearray(check.IMAGE_BYTES)
    check.splitter(mem, 'C:\\ONE\\SAVE1.1-0')
    assert check.get(mem, 0, 0x44) == 'C:\\ONE\\' and check.get(mem, 0x45, 12) == 'SAVE1.1-0' and mem[0x45] == 9
    check.splitter(mem, 'SAVE1.1-0')
    assert check.get(mem, 0, 0x44) == '' and check.get(mem, 0x45, 12) == 'SAVE1.1-0'
    check.splitter(mem, 'D:\\' + 'X' * 70 + '\\' + 'N' * 20)
    assert len(check.get(mem, 0, 0x44)) == 0x44 and check.get(mem, 0x45, 12) == 'N' * 12
    assert check.joined(mem) == (check.get(mem, 0, 0x44) + 'N' * 12)[:0x50] and len(check.joined(mem)) == 0x50


def test_the_game_image_holds_the_name_inside_the_record_and_the_path_after_it():
    mem = check.game('C:\\ONE\\SAVE1.1-0')
    assert bytes(mem[0x45:0x45 + 10]) == bytes([9]) + b'SAVE1.1-0' and check.get(mem, 0x52, 0x50) == 'C:\\ONE\\SAVE1.1-0'
    assert len(mem) == check.IMAGE_BYTES


@pytest.mark.parametrize('path', ['C:\\SAVE1.1-0', 'C:\\ONE\\SAVE1.1-0', 'D:\\GAMES\\ONE-NIL\\MANUAL.1-0', 'SAVE1.1-0'])
def test_the_load_by_name_opens_the_named_file_and_leaves_the_record_as_it_was(path):
    mem = check.game(path)
    before = bytes(mem)
    opened = check.load_by_name(mem, 'SAVE1.95')
    directory = path[:path.rfind('\\') + 1]
    assert opened == directory + 'SAVE1.95'
    assert check.get(mem, check.NAME_AT, 12) == path[len(directory):] and bytes(mem[:0x52]) == before[:0x52]
    assert check.get(mem, check.FILE_AT, 0x50) == path


def test_the_load_by_name_cuts_the_name_to_twelve_and_the_path_to_0x50():
    mem = check.game('C:\\X.1-0')
    assert check.load_by_name(mem, 'ABCDEFGHIJKLMNOP') == 'C:\\ABCDEFGHIJKL'
    mem = bytearray(check.IMAGE_BYTES)
    check.put(mem, 0, 'P' * 0x44, 0x44)
    check.put(mem, 0x45, 'SAVE1.1-0', 12)
    assert len(check.load_by_name(mem, 'ABCDEFGHIJKL')) == 0x50 and check.load_by_name(mem, 'ABCDEFGHIJK') == 'P' * 0x44 + 'ABCDEFGHIJK'


def test_the_load_by_name_puts_back_garbage_beyond_the_strings_too():
    mem = check.game('C:\\SAVE1.1-0')
    mem[0x45 + 12] = 0x7E                      # the last byte of the name string, past its length
    mem[3 + 20] = 0x55                         # a byte of the directory string past its length
    before = bytes(mem[:0x52])
    check.load_by_name(mem, 'ABCDEFGHIJKL')
    assert bytes(mem[:0x52]) == before


def test_the_seasonal_save_writes_the_f240_name_and_keeps_the_game_as_it_was():
    mem = check.game('C:\\ONE\\SAVE1.1-0')
    before = bytes(mem)
    assert check.seasonal_save(mem, 1995) == 'C:\\ONE\\SAVE1.95' and bytes(mem) == before
    assert check.seasonal_save(mem, 1999) == 'C:\\ONE\\SAVE1.99' and check.seasonal_save(mem, 2000) == 'C:\\ONE\\SAVE1.00' and bytes(mem) == before
    mem = check.game('C:\\ONE\\MANUAL.1-0')
    assert check.seasonal_save(mem, 1996) == 'C:\\ONE\\MANUAL.96'


def test_the_seasonal_save_agrees_with_the_model_of_t243():
    for path, season in (('C:\\ONE\\SAVE1.1-0', 1), ('C:\\ONE\\SAVE1.1-0', 7), ('D:\\X\\MANUAL.1-0', 2), ('C:\\ABCDEFG.1-0', 3)):
        mem = check.game(path)
        directory = path[:path.rfind('\\') + 1]
        state = {'week': 0x3A, 'season': season, 'part': path[len(directory):], 'path': directory, 'file': path}
        written, week, after = check.T243.seasonal_save(state, 1995)
        year = check.T243.season_year(1995, season)
        assert check.seasonal_save(mem, year) == written
        assert after['part'] == state['part'] == check.get(mem, check.NAME_AT, 12) and after['file'] == path


@pytest.mark.parametrize('path', ['C:\\SAVE1.1-0', 'C:\\ONE\\SAVE1.1-0', 'D:\\GAMES\\MANUAL.1-0'])
def test_the_viewer_ends_with_the_current_game_loaded(path):
    mem = check.game(path)
    before = bytes(mem)
    saved, seasonal, final = check.viewer(mem, 'SAVE1.95')
    directory = path[:path.rfind('\\') + 1]
    assert saved == path and seasonal == directory + 'SAVE1.95' and final == path
    assert final == saved != seasonal and bytes(mem) == before


def test_the_viewer_loads_the_name_of_the_record_not_the_one_it_was_given():
    mem = check.game('C:\\SAVE1.1-0')
    for name in ('SAVE1.96', 'SAVE1.97', 'OTHER.95'):
        assert check.viewer(mem, name)[2] == 'C:\\SAVE1.1-0'


# ---------------------------------------------------------------- the runs of the original

def test_the_committed_record_holds():
    assert check.record_errors(RECORD) == []
    assert RECORD['task'] == 'T246' and sorted(RECORD['runs']) == ['run-r0001', 'run-r0002']
    assert check.CRAFTED_SHA == RECORD['crafted_save_sha256'] == json.loads((ROOT / 'runs/T245/viewer-r0001.json').read_text())['crafted_save']['sha256']
    assert check.SIZE == 194426 and check.WEEK_AT == 144042 and check.SEASON_AT == 144043


def test_the_runs_show_the_files_the_reading_says():
    for run in (CONTROL, EDITED):
        steps = run['steps']
        tags = [s['tag'] for s in steps]
        assert tags[0] == 'step000-y' and tags.index('list') < tags.index('viewer') < tags.index('after-escape-2')
        n = check.first_step(steps, 'SAVE1.95')
        assert tags[n] == 'step004-y' and steps[n]['files']['SAVE1.95']['week'] == 0x39
        assert check.rewrites(steps, 'SAVE1.95') == []
        game = check.rewrites(steps, 'SAVE1.1-0')
        assert game[0] == 'step010-Escape' and game[1] == 'step030-Return' and tags[tags.index('list') + 1] == 'step030-Return'
    assert check.rewrites(CONTROL['steps'], 'SAVE1.1-0') == ['step010-Escape', 'step030-Return']
    assert check.rewrites(EDITED['steps'], 'SAVE1.1-0') == ['step010-Escape', 'step030-Return', 'edited']
    assert CONTROL['names'] == EDITED['names'] == {'D731': 'SAVE1.1-0', 'D73E': 'C:\\SAVE1.1-0', 'D6EC': 'C:\\'}


def test_the_edit_changes_the_season_byte_alone_and_the_game_shows_it():
    steps = EDITED['steps']
    tags = [s['tag'] for s in steps]
    k = tags.index('edited')
    was, now = steps[k - 1]['files']['SAVE1.1-0'], steps[k]['files']['SAVE1.1-0']
    assert (was['season'], now['season'], was['week'], now['week'], was['bytes'], now['bytes']) == (2, 3, 0, 0, 194426, 194426) and was['sha256'] != now['sha256']
    assert EDITED['edit_season_byte'] == 3 and CONTROL['edit_season_byte'] is None
    assert check.differing_cells(CONTROL_PNG, EDITED_PNG) == {(8, 13), (8, 16)} == check.LABEL_CELLS
    assert hashlib.sha256(EDITED_PNG).hexdigest() == EDITED['shots'][check.SHOTS[3]] != CONTROL['shots'][check.SHOTS[3]]
    assert CONTROL['shots'] == check.T245_SHOTS and [EDITED['shots'][s] for s in check.SHOTS[:3]] == [check.T245_SHOTS[s] for s in check.SHOTS[:3]]


def mutated(path, value, run='run-r0001'):
    rec = copy.deepcopy(RECORD)
    node = rec['runs'][run]
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return rec


def errors_of(rec, run):
    return check.run_errors(rec['runs'][run], EDITED_PNG if run == 'run-r0002' else None, CONTROL_PNG if run == 'run-r0002' else None)


def step(rec, run, tag):
    return next(s for s in rec['runs'][run]['steps'] if s['tag'] == tag)


def test_a_first_step_that_is_not_the_crafted_save_is_refused():
    for field, value in (('sha256', '0' * 64), ('bytes', 1), ('week', 0), ('season', 2)):
        rec = copy.deepcopy(RECORD)
        step(rec, 'run-r0001', 'step000-y')['files']['SAVE1.1-0'][field] = value
        assert errors_of(rec, 'run-r0001') == ['the first step is not the crafted save']
    rec = copy.deepcopy(RECORD)
    del step(rec, 'run-r0001', 'step000-y')['files']['SAVE1.1-0']
    assert errors_of(rec, 'run-r0001') == ['the first step is not the crafted save']


def test_the_seasonal_file_must_appear_late_be_the_week_back_and_stay():
    rec = copy.deepcopy(RECORD)
    for st in rec['runs']['run-r0001']['steps']:
        st['files'].pop('SAVE1.95', None)
    assert errors_of(rec, 'run-r0001') == ['the seasonal file does not appear after the start']
    rec = copy.deepcopy(RECORD)
    step(rec, 'run-r0001', 'step000-y')['files']['SAVE1.95'] = dict(step(rec, 'run-r0001', 'step004-y')['files']['SAVE1.95'])
    assert errors_of(rec, 'run-r0001') == ['the seasonal file does not appear after the start']
    for field, value in (('bytes', 1), ('week', 0x3A), ('season', 2)):
        rec = copy.deepcopy(RECORD)
        step(rec, 'run-r0001', 'step004-y')['files']['SAVE1.95'][field] = value
        assert errors_of(rec, 'run-r0001') == ['the seasonal file is not the game a week back (F240)']
    rec = copy.deepcopy(RECORD)
    step(rec, 'run-r0001', 'viewer')['files']['SAVE1.95']['ctime_ns'] += 1
    assert 'the seasonal file is written again' in errors_of(rec, 'run-r0001')


def set_ctimes(rec, run, first, last, value):
    """The game file's change time of the steps from `first` to `last` (tags, both included) set to one value."""
    steps = rec['runs'][run]['steps']
    tags = [s['tag'] for s in steps]
    for st in steps[tags.index(first):tags.index(last) + 1]:
        st['files']['SAVE1.1-0']['ctime_ns'] = value


def test_the_game_file_must_be_written_once_before_the_list_and_once_at_the_viewers_opening():
    bad = 'the game file is not written once before the list and once when the viewer opens'
    listed = step(RECORD, 'run-r0001', 'list')['files']['SAVE1.1-0']['ctime_ns']
    rec = copy.deepcopy(RECORD)
    set_ctimes(rec, 'run-r0001', 'step030-Return', 'after-escape-2', listed)
    assert errors_of(rec, 'run-r0001') == [bad]                 # the viewer does not save the current game
    rec = copy.deepcopy(RECORD)
    step(rec, 'run-r0001', 'after-escape-1')['files']['SAVE1.1-0']['ctime_ns'] += 5
    assert errors_of(rec, 'run-r0001') == [bad]                 # a third write
    rec = copy.deepcopy(RECORD)
    set_ctimes(rec, 'run-r0001', 'step010-Escape', 'list', step(rec, 'run-r0001', 'step009-space')['files']['SAVE1.1-0']['ctime_ns'])
    assert errors_of(rec, 'run-r0001') == [bad]                 # no write before the list: only the opening's remains
    rec = copy.deepcopy(RECORD)
    set_ctimes(rec, 'run-r0001', 'step010-Escape', 'step028-Return', step(rec, 'run-r0001', 'step009-space')['files']['SAVE1.1-0']['ctime_ns'])
    assert errors_of(rec, 'run-r0001') == [bad]                 # the first write comes at the step that opens the list, not before it
    rec = copy.deepcopy(RECORD)
    set_ctimes(rec, 'run-r0001', 'step030-Return', 'viewer', listed)
    set_ctimes(rec, 'run-r0001', 'step032-Escape', 'after-escape-2', step(rec, 'run-r0001', 'viewer')['files']['SAVE1.1-0']['ctime_ns'] + 1)
    assert errors_of(rec, 'run-r0001') == [bad]                 # the second write comes a step late (the Escape that leaves the viewer)


def test_the_game_written_at_the_opening_must_be_the_game_on_disk_of_the_new_season():
    rec = copy.deepcopy(RECORD)
    step(rec, 'run-r0001', 'step030-Return')['files']['SAVE1.1-0']['sha256'] = '1' * 64
    assert errors_of(rec, 'run-r0001') == ['the current game written when the viewer opens is not the game that was on disk (week 0, season 2)']
    for field, value in (('week', 1), ('season', 3)):
        rec = copy.deepcopy(RECORD)
        for st in rec['runs']['run-r0001']['steps']:
            if st['tag'] in ('list', 'step030-Return'):
                st['files']['SAVE1.1-0'][field] = value
        assert errors_of(rec, 'run-r0001') == ['the current game written when the viewer opens is not the game that was on disk (week 0, season 2)']


def test_the_names_before_the_list_must_be_the_games_not_the_seasonal_files():
    for key, value in (('D731', 'SAVE1.95'), ('D73E', 'C:\\SAVE1.95'), ('D6EC', 'C:\\ONE\\')):
        rec = mutated(['names', key], value)
        assert errors_of(rec, 'run-r0001') == ['the names before the list are not the game\'s']


def test_the_control_must_be_the_run_of_t245_and_must_not_be_edited():
    rec = mutated(['shots', check.SHOTS[1]], '0' * 64)
    assert errors_of(rec, 'run-r0001') == ['the control run differs from the one of T245']
    rec = copy.deepcopy(RECORD)
    rec['runs']['run-r0001']['steps'].append({'tag': 'edited', 'files': {}})
    assert errors_of(rec, 'run-r0001') == ['the control run differs from the one of T245']


def test_the_edit_must_come_right_after_the_viewer_opened_and_change_the_season_alone():
    rec = copy.deepcopy(RECORD)
    steps = rec['runs']['run-r0002']['steps']
    steps.insert(len(steps) - 1, steps.pop([s['tag'] for s in steps].index('edited')))
    assert errors_of(rec, 'run-r0002')[-1] == 'the edit is not right after the viewer opened'
    rec = copy.deepcopy(RECORD)
    rec['runs']['run-r0002']['steps'] = [s for s in rec['runs']['run-r0002']['steps'] if s['tag'] != 'edited']
    assert errors_of(rec, 'run-r0002')[-1] == 'the edit is not right after the viewer opened'
    for field, value in (('week', 5), ('season', 4), ('bytes', 1), ('sha256', step(rec, 'run-r0002', 'viewer')['files']['SAVE1.1-0']['sha256'])):
        rec = copy.deepcopy(RECORD)
        step(rec, 'run-r0002', 'edited')['files']['SAVE1.1-0'][field] = value
        assert errors_of(rec, 'run-r0002') == ['the edit is not the season byte alone']
    rec = copy.deepcopy(RECORD)
    step(rec, 'run-r0002', 'after-escape-2')['files']['SAVE1.1-0']['ctime_ns'] += 5
    assert errors_of(rec, 'run-r0002')[-1] == 'the game wrote its file after the edit'


def test_the_edited_screens_must_follow_the_control_until_the_last_and_differ_in_the_label_only(tmp_path):
    rec = mutated(['shots', check.SHOTS[0]], '0' * 64, 'run-r0002')
    assert errors_of(rec, 'run-r0002') == ['the screens before the last are not the control\'s, or the last one is']
    rec = mutated(['shots', check.SHOTS[3]], check.T245_SHOTS[check.SHOTS[3]], 'run-r0002')
    assert 'the screens before the last are not the control\'s, or the last one is' in errors_of(rec, 'run-r0002')
    rec = copy.deepcopy(RECORD)
    other = (ROOT / 'runs/T245/run-r0001' / check.SHOTS[1]).read_bytes()          # another image of the run
    got = check.run_errors(rec['runs']['run-r0002'], other, CONTROL_PNG)
    assert got == ['the committed last screenshot is not the record\'s']
    rec['runs']['run-r0002']['shots'][check.SHOTS[3]] = hashlib.sha256(other).hexdigest()
    assert check.run_errors(rec['runs']['run-r0002'], other, CONTROL_PNG) == ['the last screen differs from the control\'s in more than the season label\'s two digits']


def test_the_record_must_list_the_control_and_the_edited_run():
    rec = copy.deepcopy(RECORD)
    del rec['runs']['run-r0002']
    assert check.record_errors(rec) == ['the runs listed are not the control and the edited run']
    rec = copy.deepcopy(RECORD)
    rec['crafted_save_sha256'] = '0' * 64
    assert check.record_errors(rec) == ['crafted save']
    rec = copy.deepcopy(RECORD)
    rec['runs']['run-r0002']['edit_season_byte'] = 4
    assert 'the runs are not the control and the one edited to season 3' in check.record_errors(rec)
    rec = copy.deepcopy(RECORD)
    rec['runs']['run-r0001']['edit_season_byte'] = 3
    assert 'the runs are not the control and the one edited to season 3' in check.record_errors(rec)


# ---------------------------------------------------------------- the PNG reader

def encode(rows, kinds):
    """An 8-bit RGB PNG of 720 x 400 with the row filter kinds[y % len(kinds)] applied to each row."""
    raw, prev = b'', bytearray(720 * 3)
    for y, row in enumerate(rows):
        f, out = kinds[y % len(kinds)], bytearray()
        for x in range(len(row)):
            a, b, c = row[x - 3] if x >= 3 else 0, prev[x], prev[x - 3] if x >= 3 else 0
            pred = (0, a, b, (a + b) >> 1, None)[f]
            if f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pred = a if pa <= pb and pa <= pc else b if pb <= pc else c
            out.append((row[x] - pred) & 255)
        raw += bytes([f]) + bytes(out)
        prev = row
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 720, 400, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')


def image(seed=7):
    return [bytearray(((x * 7 + y * 13 + seed * (x % 5) + (x // 3) * y) & 255) for x in range(720 * 3)) for y in range(400)]


@pytest.mark.parametrize('kinds', [(0,), (1,), (2,), (3,), (4,), (0, 1, 2, 3, 4)])
def test_the_png_reader_undoes_every_row_filter(kinds):
    rows = image()
    assert check.pixels(encode(rows, kinds)) == rows


def test_the_png_reader_refuses_another_size_or_depth():
    png = bytearray(encode(image(), (0,)))
    png[16:20] = struct.pack('>I', 721)
    assert check.pixels(bytes(png)) is None
    png = bytearray(encode(image(), (0,)))
    png[24] = 16
    assert check.pixels(bytes(png)) is None
    png = bytearray(encode(image(), (0,)))
    png[25] = 6
    assert check.pixels(bytes(png)) is None


def test_the_differing_cells_are_the_text_cells_of_the_changed_pixels():
    a = image()
    assert check.differing_cells(encode(a, (0,)), encode(a, (4,))) == set()
    b = [bytearray(r) for r in a]
    for (y, x) in ((0, 0), (15, 8), (16, 9), (399, 719), (128, 117), (143, 125)):
        b[y][3 * x + 1] ^= 1
    assert check.differing_cells(encode(a, (0,)), encode(b, (0,))) == {(0, 0), (1, 1), (24, 79), (8, 13)}
    b = [bytearray(r) for r in a]
    b[200][3 * 300] ^= 0x80
    b[200][3 * 300 + 2] ^= 0x80
    assert check.differing_cells(encode(a, (0,)), encode(b, (0,))) == {(200 // 16, 300 // 9)}


def test_the_record_is_made_from_two_runs_of_the_script(tmp_path):
    runs = []
    for name, edit in (('a', None), ('b', 3)):
        d = tmp_path / name
        d.mkdir()
        for s in check.SHOTS:
            (d / s).write_bytes(s.encode() + name.encode())
        files = {'before': {'D731': 'X'}, 'edit_season_byte': edit, 'crafted_save_sha256': check.CRAFTED_SHA,
                 'files': {'t1': {'SAVE1.1-0': {'sha256': 'ab', 'bytes': 3, 'ctime_ns': 9, 'mtime_ns': 8, 'week_byte': 1, 'season_byte': 2, 'year_word': 1995}}}}
        (d / 'files.json').write_text(json.dumps(files))
        runs.append(d)
    rec = check.make_record(*runs)
    assert rec['emulator'] == RECORD['emulator'] == 'DOSBox-X 2024.03.01 under Xvfb, runtime/driver/driver.py; produced by runs/T246/run.py'
    assert rec['task'] == 'T246' and rec['crafted_save_sha256'] == check.CRAFTED_SHA and sorted(rec['runs']) == ['run-r0001', 'run-r0002']
    one = rec['runs']['run-r0001']
    assert one['edit_season_byte'] is None and rec['runs']['run-r0002']['edit_season_byte'] == 3 and one['names'] == {'D731': 'X'}
    assert one['steps'] == [{'tag': 't1', 'files': {'SAVE1.1-0': {'sha256': 'ab', 'bytes': 3, 'ctime_ns': 9, 'week': 1, 'season': 2}}}]
    assert one['shots'][check.SHOTS[0]] == hashlib.sha256(check.SHOTS[0].encode() + b'a').hexdigest()
