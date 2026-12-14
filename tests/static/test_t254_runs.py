"""T254 (review #559, #561, #562): the writable-mount control of T253 and the autosave's blocks with a stable read."""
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
spec = importlib.util.spec_from_file_location("t254_check", ROOT / "runs/T254/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
CONTROL = json.loads(check.CONTROL.read_text())
BLOCKS = json.loads(check.BLOCKS.read_text())
DIR = check.HERE / 'control-r0001'


def mutated(rec, run, **changes):
    out = copy.deepcopy(rec)
    out['runs'][run].update(changes)
    return out


def test_the_constants():
    assert check.RUNS == ['auto0-1', 'auto0-2', 'auto1-1', 'auto1-2'] and check.CONTROL_RUNS == ['control1', 'control2'] and check.CONTROL_SHOTS == ['00-launch', '01-after-y']
    assert len(check.BLOCK_NAMES) == 28 and check.SMALL_BLOCK == 64 and (check.RECORD_SIZE, check.OWN_CLUB) == (62, 130)
    assert check.SETTING_BLOCK == '[DS:D7D2]' and len(check.CHANGED) == 12


def test_the_block_names_are_those_of_the_saved_games_layout():
    spec = importlib.util.spec_from_file_location('savefmt', ROOT / 'tools/data/save.py')
    save = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(save)
    assert [name for name, _size in save.BLOCKS] == check.BLOCK_NAMES
    assert save.BLOCKS[check.BLOCK_NAMES.index('[DS:D7C2]')][1] == 176 * check.RECORD_SIZE
    assert save.BLOCKS[check.BLOCK_NAMES.index(check.SETTING_BLOCK)][1] == 0xF7


# ---------------------------------------------------------------- the control

def test_the_control_is_accepted():
    assert check.control_errors(CONTROL, DIR) == []
    for name in check.CONTROL_RUNS:
        steps = CONTROL['runs'][name]['steps']
        assert steps[0]['bottom'] == check.T253.question_row('Do you want to load a saved game') and not any(s['error_rows'] for s in steps)
        assert not steps[1]['bottom'].startswith('ERROR')


def test_the_control_is_refused_when_a_bar_shows_or_a_step_changes():
    for run in check.CONTROL_RUNS:
        steps = copy.deepcopy(CONTROL['runs'][run]['steps'])
        steps[0]['bottom'] = 'ERROR: File access denied'
        assert f'{run}: the launch screen is not the opening question' in check.control_errors(mutated(CONTROL, run, steps=steps), DIR)
        steps = copy.deepcopy(CONTROL['runs'][run]['steps'])
        steps[1]['bottom'] = 'ERROR: File access denied'
        assert f'{run}: the screen after y' in check.control_errors(mutated(CONTROL, run, steps=steps), DIR)
        steps = copy.deepcopy(CONTROL['runs'][run]['steps'])
        steps[1]['bottom'] = ''
        assert f'{run}: the screen after y' in check.control_errors(mutated(CONTROL, run, steps=steps), DIR)
        steps = copy.deepcopy(CONTROL['runs'][run]['steps'])
        steps[1]['error_rows'] = ['ERROR: x']
        assert f'{run}: an ERROR row' in check.control_errors(mutated(CONTROL, run, steps=steps), DIR)
        steps = copy.deepcopy(CONTROL['runs'][run]['steps'])
        steps[1]['key'] = 'n'
        assert f'{run}: the steps' in check.control_errors(mutated(CONTROL, run, steps=steps), DIR)
        steps = copy.deepcopy(CONTROL['runs'][run]['steps'])
        steps[0]['shot'] = 'x'
        assert f'{run}: the steps' in check.control_errors(mutated(CONTROL, run, steps=steps), DIR)
    rec = copy.deepcopy(CONTROL)
    del rec['runs']['control2']
    assert check.control_errors(rec, DIR) == ['the control runs']


def test_the_control_screens_are_checked_for_digest_size_and_equality(tmp_path):
    shutil.copytree(DIR, tmp_path / 'c')
    d = tmp_path / 'c'
    assert check.control_errors(CONTROL, d) == []
    (d / 'control1' / '01-after-y.png').write_bytes(b'x')
    assert 'control1/01-after-y.png: digest' in check.control_errors(CONTROL, d)
    shutil.rmtree(d)
    shutil.copytree(DIR, d)
    other = (d / 'control1' / '00-launch.png').read_bytes()
    (d / 'control2' / '01-after-y.png').write_bytes(other)                       # another screen in the second run, with its digest in the record
    rec = copy.deepcopy(CONTROL)
    rec['runs']['control2']['steps'][1]['sha256'] = hashlib.sha256(other).hexdigest()
    errs = check.control_errors(rec, d)
    assert "01-after-y: the two runs' screens differ outside the blinking letters" in errs
    rec = copy.deepcopy(CONTROL)
    rec['runs']['control2']['steps'][1]['bottom'] = 'INS-Change information'
    assert 'the two control runs differ' in check.control_errors(rec, DIR)
    from_png = (DIR / 'control1' / '00-launch.png').read_bytes()
    broken = bytearray(from_png)
    broken[16:24] = (1).to_bytes(4, 'big') + (1).to_bytes(4, 'big')
    shutil.rmtree(d)
    shutil.copytree(DIR, d)
    (d / 'control1' / '00-launch.png').write_bytes(bytes(broken))
    rec = copy.deepcopy(CONTROL)
    rec['runs']['control1']['steps'][0]['sha256'] = hashlib.sha256(bytes(broken)).hexdigest()
    assert 'control1/00-launch.png: the size' in check.control_errors(rec, d)


# ---------------------------------------------------------------- the autosave's blocks

def test_the_blocks_record_is_accepted_and_holds_the_stable_reads():
    assert check.block_errors(BLOCKS) == []
    assert BLOCKS['task'] == 'T254' and sorted(BLOCKS['runs']) == check.RUNS
    for name, run in BLOCKS['runs'].items():
        assert run['blocks'] == check.BLOCK_NAMES and isinstance(run['unstable_reads'], int)
        assert all(len(e['blocks']) == 28 for e in run['events']) and len(run['events']) == 3 + run['auto_save_byte']


def test_the_autosave_differs_from_the_viewers_save_by_twelve_bytes_of_the_human_clubs_record():
    run = BLOCKS['runs']['auto1-1']
    diff = run['diffs'][-1]
    assert (diff['from'], diff['to'], diff['total']) == (2, 3, 12)
    assert [i for i, c in enumerate(diff['bytes_per_block']) if c] == [check.BLOCK_NAMES.index('[DS:D7C2]')]
    assert [(c['offset'], c['from'], c['to']) for c in diff['changes_of_small_blocks']] == check.CHANGED
    assert all(7998 <= c['offset'] < 8060 for c in diff['changes_of_small_blocks'])
    assert check.differing_blocks(run['events'][2], run['events'][3]) == ['[DS:D7C2]']
    off = BLOCKS['runs']['auto0-1']['events']
    assert check.differing_blocks(BLOCKS['runs']['auto1-1']['events'][3], off[2]) == [check.SETTING_BLOCK]


def test_a_changed_block_digest_or_count_is_refused():
    for name in check.RUNS:
        run = copy.deepcopy(BLOCKS['runs'][name])
        run['events'][0]['blocks'][0] = '0' * 16                                  # a digest that differs where no byte differs
        assert f'{name}: the differences 0-2' in check.block_errors(mutated(BLOCKS, name, events=run['events']))
        run = copy.deepcopy(BLOCKS['runs'][name])
        run['events'][2]['sha256'] = run['events'][0]['sha256']                    # the same file with other blocks
        errs = check.block_errors(mutated(BLOCKS, name, events=run['events']))
        assert f'{name}: writes 0 and 2: the file and its blocks disagree' in errs
        run = copy.deepcopy(BLOCKS['runs'][name])
        run['events'][2]['blocks'] = run['events'][0]['blocks']                    # other files with the same blocks
        assert f'{name}: writes 0 and 2: the file and its blocks disagree' in check.block_errors(mutated(BLOCKS, name, events=run['events']))
        run = copy.deepcopy(BLOCKS['runs'][name])
        run = copy.deepcopy(BLOCKS['runs'][name])
        run['events'][0]['blocks'] = run['events'][0]['blocks'][:27]
        assert f'{name} write 0: the block digests' in check.block_errors(mutated(BLOCKS, name, events=run['events']))
        run = copy.deepcopy(BLOCKS['runs'][name])
        run['events'][0]['blocks'][0] = 'abc'
        assert f'{name} write 0: the block digests' in check.block_errors(mutated(BLOCKS, name, events=run['events']))
        assert f'{name}: the blocks' in check.block_errors(mutated(BLOCKS, name, blocks=['x'] + check.BLOCK_NAMES[1:]))
        assert f'{name}: the unstable reads' in check.block_errors(mutated(BLOCKS, name, unstable_reads=-1))
        assert f'{name}: the unstable reads' in check.block_errors(mutated(BLOCKS, name, unstable_reads='1'))
    rec = copy.deepcopy(BLOCKS)
    del rec['runs']['auto0-2']
    assert check.block_errors(rec) == ['the runs']


def test_the_differences_must_agree_with_the_digests_and_the_counts():
    name = 'auto1-1'
    for change, expected in (({'total': 13}, 'the differences 2-3'),
                             ({'bytes_per_block': [0] * 28}, 'the differences 2-3'),
                             ({'changes_of_small_blocks': []}, 'the listed changes 2-3')):
        run = copy.deepcopy(BLOCKS['runs'][name])
        run['diffs'][-1].update(change)
        assert f'{name}: {expected}' in check.block_errors(mutated(BLOCKS, name, diffs=run['diffs']))
    run = copy.deepcopy(BLOCKS['runs'][name])
    run['diffs'][-1]['changes_of_small_blocks'] = run['diffs'][-1]['changes_of_small_blocks'][:-1]
    assert f'{name}: the listed changes 2-3' in check.block_errors(mutated(BLOCKS, name, diffs=run['diffs']))
    run = copy.deepcopy(BLOCKS['runs'][name])
    run['diffs'] = run['diffs'][:1]
    assert f'{name}: the pairs of the game file' in check.block_errors(mutated(BLOCKS, name, diffs=run['diffs']))


def test_the_two_runs_of_a_setting_must_agree():
    run = copy.deepcopy(BLOCKS['runs']['auto0-2'])
    run['events'][2]['blocks'][5] = '1' * 16
    assert 'auto0: the two runs differ' in check.block_errors(mutated(BLOCKS, 'auto0-2', events=run['events']))
    assert check.block_errors(mutated(BLOCKS, 'auto0-2', unstable_reads=9)) == []                    # the host's count of unstable reads is not compared
    run = copy.deepcopy(BLOCKS['runs']['auto1-2'])
    for e in run['events']:
        e['at'] += 0.1
    assert check.block_errors(mutated(BLOCKS, 'auto1-2', events=run['events'])) == []


def with_small_block(block, count):
    """The record in which the diff 0-2 of both runs of the setting 1 has `count` differing bytes in `block` (their digests unchanged: the pattern of differing blocks is what the digests say)."""
    rec = copy.deepcopy(BLOCKS)
    for name in ('auto1-1', 'auto1-2'):
        diff = rec['runs'][name]['diffs'][0]
        per = diff['bytes_per_block']
        assert per[block] > 0
        per[block] = count
        diff['total'] = sum(per)
        diff['changes_of_small_blocks'] = [c for c in diff['changes_of_small_blocks'] if c['block'] != block]
        if 0 < count <= check.SMALL_BLOCK:
            diff['changes_of_small_blocks'] += [{'block': block, 'offset': k, 'from': 1, 'to': 2} for k in range(count)]
    return rec


def test_a_block_with_one_differing_byte_or_with_sixty_four_has_them_listed_and_with_more_it_has_not():
    block = check.BLOCK_NAMES.index('[DS:D7D2]')
    for count in (1, 64, 65):
        assert check.block_errors(with_small_block(block, count)) == [], count
    rec = with_small_block(block, 64)
    for name in ('auto1-1', 'auto1-2'):
        rec['runs'][name]['diffs'][0]['changes_of_small_blocks'].pop()
    assert 'auto1-1: the listed changes 0-2' in check.block_errors(rec)
    rec = with_small_block(block, 65)
    for name in ('auto1-1', 'auto1-2'):
        rec['runs'][name]['diffs'][0]['changes_of_small_blocks'].append({'block': block, 'offset': 0, 'from': 1, 'to': 2})
    assert 'auto1-1: the listed changes 0-2' in check.block_errors(rec)


def test_zero_unstable_reads_are_accepted():
    assert check.block_errors(mutated(BLOCKS, 'auto1-1', unstable_reads=0)) == []
    assert check.block_errors(mutated(BLOCKS, 'auto1-1', unstable_reads=1)) == []


def test_the_changes_must_lie_in_the_human_clubs_record_to_the_byte():
    first, last = 129 * 62, 130 * 62
    assert (first, last) == (7998, 8060)
    for offset, ok in ((first - 1, False), (first, True), (last - 1, True), (last, False)):
        run = copy.deepcopy(BLOCKS['runs']['auto1-1'])
        run['diffs'][-1]['changes_of_small_blocks'][0]['offset'] = offset
        errs = check.claim_errors(mutated(BLOCKS, 'auto1-1', diffs=run['diffs']))
        assert ("auto1-1: the changes are not in the human club's record" not in errs) == ok, offset


def test_the_claims_about_the_autosave_and_the_setting_are_checked():
    run = copy.deepcopy(BLOCKS['runs']['auto1-1'])
    run['diffs'][-1]['changes_of_small_blocks'][0]['to'] = 99
    assert 'auto1-1: the changed bytes' in check.claim_errors(mutated(BLOCKS, 'auto1-1', diffs=run['diffs']))
    run = copy.deepcopy(BLOCKS['runs']['auto1-2'])
    run['diffs'][-1]['changes_of_small_blocks'][5]['offset'] = 100
    assert any('auto1-2' in e for e in check.claim_errors(mutated(BLOCKS, 'auto1-2', diffs=run['diffs'])))
    run = copy.deepcopy(BLOCKS['runs']['auto1-1'])
    run['diffs'][-1]['changes_of_small_blocks'][0]['offset'] = 70000
    errs = check.claim_errors(mutated(BLOCKS, 'auto1-1', diffs=run['diffs']))
    assert "auto1-1: the changes are not in the human club's record" in errs
    run = copy.deepcopy(BLOCKS['runs']['auto1-1'])
    run['diffs'][-1]['total'] = 11
    assert 'auto1-1: the autosave and the viewer differ by 12 bytes of [DS:D7C2]' in check.claim_errors(mutated(BLOCKS, 'auto1-1', diffs=run['diffs']))
    run = copy.deepcopy(BLOCKS['runs']['auto1-1'])
    run['events'][3]['blocks'][0] = 'f' * 16
    errs = check.claim_errors(mutated(BLOCKS, 'auto1-1', events=run['events']))
    assert 'auto1-1: the blocks that differ' in errs
    run = copy.deepcopy(BLOCKS['runs']['auto0-1'])
    run['events'][0]['blocks'][5] = 'e' * 16
    errs = check.claim_errors(mutated(BLOCKS, 'auto0-1', events=run['events']))
    assert 'auto1-1 and auto0-1: the crafted game differs by more than the week-state block' in errs
    run = copy.deepcopy(BLOCKS['runs']['auto0-2'])
    run['events'][1]['blocks'][5] = 'e' * 16
    assert 'auto1-2 and auto0-2: the seasonal game differs by more than the week-state block' in check.claim_errors(mutated(BLOCKS, 'auto0-2', events=run['events']))
    run = copy.deepcopy(BLOCKS['runs']['auto0-2'])
    run['events'][2]['blocks'][5] = 'e' * 16
    assert "auto1-2 and auto0-2: the viewer's save differs by more than the week-state block" in check.claim_errors(mutated(BLOCKS, 'auto0-2', events=run['events']))
    assert check.claim_errors(BLOCKS) == []


def test_the_t252_model_of_the_writes_holds_for_these_runs():
    for name in check.RUNS:
        assert check.T252.event_errors(name, BLOCKS['runs'][name]) == []
    run = copy.deepcopy(BLOCKS['runs']['auto1-1'])
    run['events'][2]['step'] = 'step027-Return'
    assert any('write 2' in e for e in check.block_errors(mutated(BLOCKS, 'auto1-1', events=run['events'])))


# ---------------------------------------------------------------- the records are made from the runs

def test_make_records_read_the_runs(tmp_path):
    dirs = []
    for name in check.RUNS:
        d = tmp_path / name
        d.mkdir()
        run = copy.deepcopy(BLOCKS['runs'][name])
        run['files'] = {tag: {'SAVE1.1-0': {'ctime_ns': n}} for n, tag in enumerate(run.pop('steps'))}
        (d / 'files.json').write_text(json.dumps(run))
        dirs.append(d)
    assert check.make_blocks_record(dirs) == BLOCKS
    with pytest.raises(SystemExit, match='the runs are auto0-1, auto0-2, auto1-1, auto1-2'):
        check.make_blocks_record(dirs[:3] + [tmp_path / 'other'])
    c = []
    for name in check.CONTROL_RUNS:
        d = tmp_path / name
        d.mkdir()
        (d / 'files.json').write_text(json.dumps(CONTROL['runs'][name]))
        c.append(d)
    assert check.make_control_record(*c) == {**CONTROL}


def test_the_records_are_not_overwritten_and_a_missing_record_fails(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, 'argv', ['check.py', '--record-control', 'a', 'b'])
    with pytest.raises(SystemExit, match='records are immutable'):
        check.main()
    monkeypatch.setattr(sys, 'argv', ['check.py', '--record-blocks', 'a', 'b', 'c', 'd'])
    with pytest.raises(SystemExit, match='records are immutable'):
        check.main()
    monkeypatch.setattr(sys, 'argv', ['check.py', '--check'])
    monkeypatch.setattr(check, 'BLOCKS', tmp_path / 'absent.json')
    with pytest.raises(SystemExit, match='T254 FAILED: absent.json is missing'):
        check.main()
    monkeypatch.undo()
    monkeypatch.setattr(sys, 'argv', ['check.py', '--check'])
    monkeypatch.setattr(check, 'CONTROL', tmp_path / 'absent2.json')
    with pytest.raises(SystemExit, match='T254 FAILED: absent2.json is missing'):
        check.main()


def test_the_checker_runs_and_fails_on_a_wrong_record(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(sys, 'argv', ['check.py', '--check'])
    assert check.main() == 0
    assert 'T254 ok' in capsys.readouterr().out
    bad = tmp_path / 'b.json'
    bad.write_text(json.dumps(mutated(BLOCKS, 'auto1-1', unstable_reads=-5)))
    monkeypatch.setattr(check, 'BLOCKS', bad)
    with pytest.raises(SystemExit, match=r'T254 FAILED \(b.json\)'):
        check.main()
