"""T252 (F248): what writes SAVE1.1-0 after the new season's screens: the Auto save game setting queues the save key after a week advance (0006:1D17-1D38, 232A:0783, 24BC:0C81/0C17)."""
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
spec = importlib.util.spec_from_file_location("t252_check", ROOT / "runs/T252/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())
RUN = check.HERE / 'run-r0001'
CITED = {(f, a): t for f, a, t in check.CITED}


def line(name, addr):
    return CITED[(name, addr)]


def week_state(humans=1, manager=1, auto=1):
    rec = bytearray(0x100)
    rec[3], rec[4], rec[0xF4] = humans, manager, auto
    return rec


# ---------------------------------------------------------------- the listing

def test_the_listing_holds_every_cited_instruction():
    assert check.listing_errors() == []
    assert len(CITED) == len(check.CITED) == 182
    assert {f for f, _, _ in check.CITED} == {'seg_0006_03.asm', 'seg_232A_01.asm', 'seg_24BC_02.asm', 'seg_1B55_02.asm', 'seg_01EF_07.asm', 'seg_24BC_01.asm'}


def test_a_changed_instruction_or_the_menu_row_is_refused(monkeypatch):
    cited = list(check.CITED)
    for i in range(0, len(cited), 5):
        f, a, t = cited[i]
        monkeypatch.setattr(check, 'CITED', cited[:i] + [(f, a, t + ' ')] + cited[i + 1:])
        assert check.listing_errors() == [f'{f} {a}: {t} ']
    monkeypatch.setattr(check, 'CITED', cited)
    monkeypatch.setitem(check.DS, 0xE0, 2)
    assert check.listing_errors() == ['DS:00E0']


def test_the_key_instructions_of_the_chain():
    assert line('seg_0006_03.asm', '1D17') == 'call far 01EF:4D08' and line('seg_01EF_07.asm', '4D08') == 'enter 8, 0'                     # the week advance
    assert line('seg_01EF_07.asm', '4D1E') == 'mov byte ptr es:[di + 4], 1' and line('seg_01EF_07.asm', '4EFB') == 'mov byte ptr es:[di + 4], 1' and line('seg_01EF_07.asm', '4F80') == 'retf'
    assert line('seg_01EF_07.asm', '4E78') == 'cmp byte ptr es:[di], 0x3a' and line('seg_01EF_07.asm', '4EAA') == 'call 0x2cd1' and line('seg_01EF_07.asm', '4E8C') == 'call far 1B55:7991'
    assert line('seg_0006_03.asm', '1D20') == 'cmp byte ptr es:[di + 0xf4], 0' and line('seg_0006_03.asm', '1D26') == 'je 0x1d2f'     # the setting
    assert line('seg_0006_03.asm', '1D28') == 'push -0x31' and line('seg_0006_03.asm', '1D2A') == 'call far 232A:0783'              # 0xCF queued
    assert line('seg_0006_03.asm', '1D09') == 'cmp byte ptr es:[di + 3], 1' and line('seg_0006_03.asm', '1D10') == 'cmp byte ptr es:[di + 4], 2'
    assert line('seg_0006_03.asm', '1D34') == 'inc byte ptr es:[di + 4]'
    assert line('seg_0006_03.asm', '1C9E') == 'cmp byte ptr [0xde88], 0xcf' and line('seg_0006_03.asm', '1CA5') == 'call far 1B55:0DE2'
    assert line('seg_0006_03.asm', '1C8F') == 'cmp byte ptr [0xde88], 0xd2' and line('seg_0006_03.asm', '1C96') == 'call far 1B55:0E40'
    assert line('seg_232A_01.asm', '078C') == 'call far 24BC:0C81'
    assert line('seg_24BC_02.asm', '0C84') == 'cmp word ptr [0xde8e], 0xa' and line('seg_24BC_02.asm', '0C89') == 'jae 0xc9c'      # ten keys
    assert line('seg_24BC_02.asm', '0C8B') == 'inc word ptr [0xde8e]' and line('seg_24BC_02.asm', '0C98') == 'mov word ptr [di - 0x2172], ax'
    assert line('seg_24BC_02.asm', '0C1A') == 'cmp word ptr [0xde8e], 0' and line('seg_24BC_02.asm', '0C1F') == 'jbe 0xc3d'          # a queued key before the keyboard
    assert line('seg_24BC_02.asm', '0C31') == 'push 0x12' and line('seg_24BC_02.asm', '0C37') == 'dec word ptr [0xde8e]'


def test_the_constants():
    assert (check.HUMANS_AT, check.MANAGER_AT, check.AUTO_AT, check.FIRST_MANAGER) == (3, 4, 0xF4, 1)
    assert (check.ROW_PLAY, check.KEY_RETURN, check.KEY_SAVE, check.KEY_QUIT, check.QUEUE_MAX) == (1, 2, 0xCF, 0xD2, 10)
    assert check.RECORD_MIN == 0xF5 and (check.GAME, check.SEASONAL) == ('SAVE1.1-0', 'SAVE1.95')
    assert (check.CRAFTED_WEEK, check.NEW_WEEK, check.FIRST_SEASON, check.NEW_SEASON) == (0x39, 0, 1, 2)
    assert (check.FIRST_STEP, check.SEASONAL_STEP, check.LIST_STEP, check.VIEWER_STEP) == ('step000-y', 'step004-y', 'step027-Return', 'step029-Return')
    assert check.RUNS == ['auto0-1', 'auto0-2', 'auto1-1', 'auto1-2'] and check.SHOTS == ['01-history-list', '02-viewer']
    assert check.ADVANCE_STEPS == ['step005-space', 'step006-space', 'step007-space', 'step008-space', 'step009-space', 'step010-Escape', 'step011-Escape', 'step012-Escape', 'step013-']


# ---------------------------------------------------------------- the model

def test_one_human_advances_and_queues_the_save_key_with_the_setting_on():
    assert check.play_next_game(week_state(1, 1, 1)) == {'advance': True, 'manager': 1, 'queue': [0xCF]}
    assert check.play_next_game(week_state(1, 1, 0)) == {'advance': True, 'manager': 1, 'queue': []}
    assert check.play_next_game(week_state(1, 1, 0x7F))['queue'] == [0xCF]                 # any non-zero value


def test_two_humans_advance_after_the_second_manager_and_otherwise_pass_the_turn():
    assert check.play_next_game(week_state(2, 1, 1)) == {'advance': False, 'manager': 2, 'queue': []}
    assert check.play_next_game(week_state(2, 1, 0)) == {'advance': False, 'manager': 2, 'queue': []}
    assert check.play_next_game(week_state(2, 2, 1)) == {'advance': True, 'manager': 1, 'queue': [0xCF]}        # the advance sets the manager byte to 1 (4D1E, 4EFB)
    assert check.play_next_game(week_state(2, 2, 0)) == {'advance': True, 'manager': 1, 'queue': []}
    assert check.play_next_game(week_state(1, 2, 1))['manager'] == 1 and check.play_next_game(week_state(3, 2, 1))['manager'] == 1
    assert check.play_next_game(week_state(2, 255, 1))['manager'] == 0                   # the byte wraps (inc byte)
    assert check.play_next_game(week_state(3, 2, 1))['advance'] is True                  # the manager byte alone decides for another count


def test_the_save_key_joins_the_queue_that_exists_and_is_dropped_when_it_holds_ten():
    assert check.play_next_game(week_state(1, 1, 1), [7, 8])['queue'] == [7, 8, 0xCF]
    assert check.play_next_game(week_state(1, 1, 1), list(range(9)))['queue'] == list(range(9)) + [0xCF]
    assert check.play_next_game(week_state(1, 1, 1), list(range(10)))['queue'] == list(range(10))
    assert check.play_next_game(week_state(1, 1, 0), [7])['queue'] == [7]
    assert check.play_next_game(week_state(2, 1, 1), [7])['queue'] == [7]                 # no advance: the queue as it was
    assert check.play_next_game(week_state(1, 1, 1), (7,))['queue'] == [7, 0xCF]
    queue = [7]
    check.play_next_game(week_state(1, 1, 1), queue)
    assert queue == [7]                                                                  # the argument is not edited


def test_a_queued_key_ahead_of_the_save_key_is_read_first():
    assert check.next_command(week_state(1, 1, 1), [0xD2]) == 'quit' and check.next_command(week_state(1, 1, 1), [7]) is None
    assert check.next_command(week_state(1, 1, 1), [0xCF]) == 'save' and check.next_command(week_state(1, 1, 0), [0xCF]) == 'save'
    assert check.next_command(week_state(1, 1, 0), []) is None


def test_a_week_state_shorter_than_the_setting_is_refused():
    with pytest.raises(AssertionError):
        check.play_next_game(bytes(0xF4))
    check.play_next_game(bytes(0xF5))


def test_the_queue_takes_ten_keys_and_gives_them_in_order():
    q = []
    for k in range(12):
        q = check.queue_push(q, k)
    assert q == list(range(10))
    assert check.queue_push(list(range(9)), 99) == list(range(9)) + [99]
    first, rest = check.queue_read(q)
    assert first == 0 and rest == list(range(1, 10))
    assert check.queue_read([]) == (None, [])
    assert check.queue_read([0xCF]) == (0xCF, [])
    src = [1, 2]
    check.queue_push(src, 3)
    check.queue_read(src)
    assert src == [1, 2]                                                                 # the model does not edit its argument


def test_the_commands_of_the_keys():
    assert check.command(0xCF) == 'save' and check.command(0xD2) == 'quit' and check.command(2) is None and check.command(None) is None


def test_the_save_follows_the_advance_only_with_the_setting():
    assert check.saves_after_the_advance(week_state(1, 1, 1)) is True
    assert check.saves_after_the_advance(week_state(1, 1, 0)) is False
    assert check.saves_after_the_advance(week_state(2, 1, 1)) is False                   # no advance
    assert check.saves_after_the_advance(week_state(2, 2, 1)) is True
    assert check.next_command(week_state(1, 1, 1)) == 'save' and check.next_command(week_state(1, 1, 0)) is None


# ---------------------------------------------------------------- the runs

def test_the_expected_writes():
    on = check.expected_events(1, 1, 1)
    assert [e[0] for e in on] == ['SAVE1.1-0', 'SAVE1.95', 'SAVE1.1-0', 'SAVE1.1-0']
    assert on[0] == ('SAVE1.1-0', 'step000-y', 0x39, 1) and on[1] == ('SAVE1.95', 'step004-y', 0x39, 1)
    assert on[2] == ('SAVE1.1-0', check.ADVANCE_STEPS, 0, 2) and on[3] == ('SAVE1.1-0', 'step029-Return', 0, 2)
    off = check.expected_events(0, 1, 1)
    assert off == [on[0], on[1], on[3]]
    assert check.expected_events(1, 2, 1) == off


def test_the_record_is_accepted_and_holds_four_runs():
    assert check.record_errors(RECORD, RUN) == []
    assert RECORD['task'] == 'T252' and sorted(RECORD['runs']) == sorted(check.RUNS)
    for name, run in RECORD['runs'].items():
        assert (run['humans'], run['manager']) == (1, 1) and run['auto_save_byte'] == int(name[4])
        assert len(run['events']) == 3 + run['auto_save_byte'] and run['names'] == {'D731': 'SAVE1.1-0', 'D73E': 'C:\\SAVE1.1-0', 'D6EC': 'C:\\'}
    on = RECORD['runs']['auto1-1']['events']
    assert on[2]['step'] == 'step007-space' and on[2]['week'] == 0 and on[2]['season'] == 2
    off = RECORD['runs']['auto0-1']['events']
    assert [e['step'] for e in off] == ['step000-y', 'step004-y', 'step029-Return']


def test_the_committed_screens_are_the_recorded_ones():
    for shot in check.SHOTS:
        digests = {run['shots'][shot] for run in RECORD['runs'].values()}
        assert digests == {hashlib.sha256((RUN / f'{shot}.png').read_bytes()).hexdigest()}


def mutated(run=None, **changes):
    rec = copy.deepcopy(RECORD)
    if run:
        rec['runs'][run].update(changes)
    else:
        rec.update(changes)
    return rec


def errors_of(rec, directory=RUN):
    return check.record_errors(rec, directory)


def test_a_record_of_another_task_or_other_runs_is_refused():
    assert errors_of(mutated(task='T251')) == ['task']
    rec = mutated()
    del rec['runs']['auto0-2']
    assert errors_of(rec) == ['the runs']


def test_a_missing_or_extra_write_is_refused():
    on = RECORD['runs']['auto1-1']['events']
    assert any('writes, the model says' in e for e in errors_of(mutated('auto1-1', events=on[:2] + on[3:])))
    assert any('writes, the model says' in e for e in errors_of(mutated('auto0-1', events=RECORD['runs']['auto1-1']['events'])))   # a write the setting 0 does not allow
    assert any('writes, the model says' in e for e in errors_of(mutated('auto1-1', events=on + [on[-1]])))


def test_a_write_in_the_wrong_step_or_with_the_wrong_content_is_refused():
    on = copy.deepcopy(RECORD['runs']['auto1-1']['events'])
    for i, key, value in [(2, 'step', 'step014-Down'), (2, 'step', 'step004-y'), (3, 'step', 'step027-Return'), (1, 'step', 'step005-space')]:
        ev = copy.deepcopy(on); ev[i][key] = value
        assert any(f'write {i}:' in e and 'the step' in e for e in errors_of(mutated('auto1-1', events=ev))), (i, value)
    for i, key, value in [(2, 'week', 1), (2, 'season', 1), (2, 'auto', 0), (2, 'file', 'SAVE1.95'), (3, 'week', 57), (0, 'week', 0), (1, 'season', 2)]:
        ev = copy.deepcopy(on); ev[i][key] = value
        assert any(f'write {i}: file, week, season or setting' in e for e in errors_of(mutated('auto1-1', events=ev))), (i, key)


def test_the_crafted_game_is_the_first_write():
    on = copy.deepcopy(RECORD['runs']['auto1-1']['events'])
    on[0]['sha256'] = '0' * 64
    assert any('write 0: the crafted game' in e for e in errors_of(mutated('auto1-1', events=on)))
    on = copy.deepcopy(RECORD['runs']['auto1-1']['events'])
    on[0]['at'] = 1.1
    assert any('write 0: the crafted game' in e for e in errors_of(mutated('auto1-1', events=on)))
    on = copy.deepcopy(RECORD['runs']['auto1-1']['events'])
    on[0]['at'] = 1.0
    assert not any('write 0' in e for e in errors_of(mutated('auto1-1', events=on)))
    assert not any('write 1: the crafted game' in e for e in errors_of(RECORD))


def test_the_times_and_the_distinct_games_are_checked():
    on = copy.deepcopy(RECORD['runs']['auto1-1']['events'])
    on[3]['at'] = 5.0
    assert 'auto1-1: the times' in errors_of(mutated('auto1-1', events=on))
    on = copy.deepcopy(RECORD['runs']['auto1-1']['events'])
    on[3]['sha256'] = on[2]['sha256']
    assert 'auto1-1: two writes of the game are the same game' in errors_of(mutated('auto1-1', events=on))
    assert 'auto1-1: the times' not in errors_of(RECORD)


def test_the_setting_and_the_name_of_a_run_must_agree():
    assert 'auto1-1: the setting' in errors_of(mutated('auto1-1', auto_save_byte=0))
    assert 'auto0-2: the setting' in errors_of(mutated('auto0-2', auto_save_byte=1))
    assert 'auto1-1: the setting' in errors_of(mutated('auto1-1', auto_save_byte=2))


def test_the_two_runs_of_a_setting_must_agree():
    on = copy.deepcopy(RECORD['runs']['auto1-2']['events'])
    on[2]['sha256'] = '1' * 64
    assert 'auto1: the two runs differ' in errors_of(mutated('auto1-2', events=on))
    assert 'auto0: the two runs differ' in errors_of(mutated('auto0-2', names={'D731': 'X'}))
    assert 'auto1: the two runs differ' in errors_of(mutated('auto1-2', crafted_save_sha256='2' * 64))
    on = copy.deepcopy(RECORD['runs']['auto1-2']['events'])
    for e in on:
        e['at'] += 0.1
    assert not any('two runs differ' in e for e in errors_of(mutated('auto1-2', events=on)))        # the clock is not compared
    shots = dict(RECORD['runs']['auto0-2']['shots'], **{'02-viewer': '3' * 64})
    errs = errors_of(mutated('auto0-2', shots=shots))
    assert 'auto0: the two runs differ' in errs and 'the screens differ between the settings' in errs


def test_every_step_of_the_advance_is_accepted_and_no_other():
    for step in check.ADVANCE_STEPS:
        ev = copy.deepcopy(RECORD['runs']['auto1-1']['events'])
        ev[2]['step'] = step
        assert not any('write 2' in e for e in errors_of(mutated('auto1-1', events=ev))), step
        ev[2]['step'] = step + 'X'
        assert any('write 2' in e for e in errors_of(mutated('auto1-1', events=ev))), step


def test_the_order_of_the_keys_of_a_shots_record_does_not_matter():
    shots = dict(reversed(list(RECORD['runs']['auto1-1']['shots'].items())))
    assert errors_of(mutated('auto1-1', shots=shots)) == []
    rec = mutated()
    for run in rec['runs'].values():
        run['shots'] = dict(reversed(list(run['shots'].items())))
    assert errors_of(rec) == []


def test_the_screens_must_be_the_same_for_both_settings():
    shots = dict(RECORD['runs']['auto1-1']['shots'], **{'01-history-list': '4' * 64})
    errs = errors_of(mutated('auto1-1', shots=shots))
    assert 'the screens differ between the settings' in errs


def test_the_crafted_games_must_differ_between_the_settings():
    assert 'the crafted games' in errors_of(mutated('auto0-1', crafted_save_sha256=RECORD['runs']['auto1-1']['crafted_save_sha256']))
    rec = mutated()
    for name in ('auto0-1', 'auto0-2'):
        rec['runs'][name]['crafted_save_sha256'] = RECORD['runs']['auto1-1']['crafted_save_sha256']
        rec['runs'][name]['events'][0]['sha256'] = RECORD['runs']['auto1-1']['crafted_save_sha256']
    assert 'the crafted games' in errors_of(rec)


def test_a_changed_screen_is_refused(tmp_path):
    shutil.copytree(RUN, tmp_path / 'run')
    d = tmp_path / 'run'
    assert errors_of(RECORD, d) == []
    (d / '02-viewer.png').write_bytes(b'x')
    assert errors_of(RECORD, d) == ['02-viewer.png: digest']
    (d / '02-viewer.png').unlink()
    assert errors_of(RECORD, d) == ['02-viewer.png: digest']


# ---------------------------------------------------------------- the record is made from four runs

def fake_run(tmp_path, name, run, png=b'png'):
    d = tmp_path / name
    d.mkdir()
    (d / 'files.json').write_text(json.dumps({'auto_save_byte': run['auto_save_byte'], 'humans': run['humans'], 'manager': run['manager'], 'crafted_save_sha256': run['crafted_save_sha256'],
                                             'before': run['names'], 'events': run['events'], 'files': {t: {} for t in run['steps']}}))
    for shot in check.SHOTS:
        (d / f'{shot}.png').write_bytes(png)
    return d


def test_make_record_reads_four_named_directories(tmp_path):
    dirs = [fake_run(tmp_path, name, RECORD['runs'][name]) for name in check.RUNS]
    rec = check.make_record(dirs)
    assert rec['task'] == 'T252' and sorted(rec['runs']) == sorted(check.RUNS)
    run = rec['runs']['auto1-1']
    assert run['events'] == RECORD['runs']['auto1-1']['events'] and run['steps'] == RECORD['runs']['auto1-1']['steps'] and run['names'] == RECORD['runs']['auto1-1']['names']
    assert run['shots'] == {s: hashlib.sha256(b'png').hexdigest() for s in check.SHOTS}
    with pytest.raises(SystemExit, match='the runs are auto0-1, auto0-2, auto1-1, auto1-2'):
        check.make_record(dirs[:3] + [fake_run(tmp_path, 'other', RECORD['runs']['auto1-2'])])


def test_the_committed_record_is_made_from_the_runs_it_holds(tmp_path):
    dirs = []
    for name in check.RUNS:
        d = fake_run(tmp_path, name, RECORD['runs'][name])
        for shot in check.SHOTS:
            shutil.copy(RUN / f'{shot}.png', d / f'{shot}.png')
        dirs.append(d)
    assert check.make_record(dirs) == RECORD


def test_the_record_is_not_overwritten(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['check.py', '--record', 'a', 'b', 'c', 'd'])
    with pytest.raises(SystemExit, match='records are immutable'):
        check.main()


def test_the_checker_runs(monkeypatch, capsys):
    monkeypatch.setattr(sys, 'argv', ['check.py', '--check'])
    assert check.main() == 0
    out = capsys.readouterr().out
    assert 'listing ok: 182 cited' in out and 'run ok' in out and 'four runs' in out


def test_the_checker_fails_when_the_record_is_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, 'argv', ['check.py', '--check'])
    monkeypatch.setattr(check, 'RECORD', tmp_path / 'absent.json')
    with pytest.raises(SystemExit, match='T252 FAILED: absent.json is missing'):
        check.main()


def test_the_checker_fails_on_a_changed_listing_or_a_wrong_record(monkeypatch, tmp_path):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(sys, 'argv', ['check.py', '--check'])
    monkeypatch.setattr(check, 'CITED', [(f, a, t + 'x')] + check.CITED[1:])
    with pytest.raises(SystemExit, match='listing'):
        check.main()
    monkeypatch.setattr(check, 'CITED', [(f, a, t)] + check.CITED[1:])
    bad = tmp_path / 'r.json'
    bad.write_text(json.dumps(mutated(task='T1')))
    monkeypatch.setattr(check, 'RECORD', bad)
    with pytest.raises(SystemExit, match='FAILED'):
        check.main()
