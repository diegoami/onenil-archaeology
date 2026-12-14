"""T255 (F250): the 12 bytes by which the autosave's file and the viewer's later save differ are the Players screen's reorder of the first eleven and its recount (F169, F170)."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t255_check", ROOT / "runs/T255/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())
CITED = {(f, a): t for f, a, t in check.CITED}


def line(name, addr):
    return CITED[(name, addr)]


def mutated(run, tag=None, **changes):
    rec = copy.deepcopy(RECORD)
    target = rec['runs'][run] if tag is None else rec['runs'][run][tag]
    target.update(changes)
    return rec


def tags(run='run1'):
    return list(RECORD['runs'][run])


# ---------------------------------------------------------------- the listing

def test_the_listing_holds_every_cited_instruction():
    assert check.listing_errors() == []
    assert len(CITED) == len(check.CITED) == 157
    assert {f for f, _, _ in check.CITED} == {'seg_0006_03.asm', 'seg_0AB9_19.asm', 'seg_1B55_11.asm'}


def test_a_changed_instruction_is_refused(monkeypatch):
    cited = list(check.CITED)
    for i in range(0, len(cited), 13):
        f, a, t = cited[i]
        monkeypatch.setattr(check, 'CITED', cited[:i] + [(f, a, t + ' ')] + cited[i + 1:])
        assert check.listing_errors() == [f'{f} {a}: {t} ']


def test_the_key_instructions():
    assert line('seg_0006_03.asm', '1C68') == 'mov byte ptr [0xe0], 3'                                                      # the space key selects row 3
    assert line('seg_0006_03.asm', '1D4E') == 'cmp al, 3' and line('seg_0006_03.asm', '1D66') == 'call far 0AB9:CBF0'           # row 3: the Players screen
    assert line('seg_0AB9_19.asm', 'CBFE') == 'cmp byte ptr [0xd91], 0' and line('seg_0AB9_19.asm', 'CC34') == 'call far 1B55:7777'  # the entry
    assert line('seg_0AB9_19.asm', 'D14C') == 'mov byte ptr es:[di + 0x32], 0' and line('seg_0AB9_19.asm', 'D16F') == 'inc byte ptr es:[di + 0x32]'
    assert line('seg_0AB9_19.asm', 'D173') == 'cmp word ptr [bp - 0xe], 0x14' and line('seg_0AB9_19.asm', 'D1A4') == 'inc byte ptr es:[di + 0x32]'
    assert line('seg_1B55_11.asm', '77C5') == 'cmp word ptr [bp - 0xe], 0xb' and line('seg_1B55_11.asm', '7823') == 'retf 6'     # the first eleven


def test_the_constants():
    assert (check.SLOTS, check.STARTERS, check.SIZE_AT, check.LEAVER_SLOT) == (20, 11, 0x32, 2)
    assert check.OWN_RECORD_OFFSET == 129 * 62 == 7998


# ---------------------------------------------------------------- the model

def test_the_recount_is_the_number_of_non_zero_words():
    assert check.recount([0] * 20) == 0 and check.recount([1] * 20) == 20 and check.recount([1, 0, 2, 0] + [0] * 16) == 2
    assert check.recount([1, 0, 2] + [0] * 17, own=[5, 0, 6]) == 4 and check.recount([], own=[1]) == 1


def test_the_reorder_keeps_ids_moves_holes_to_the_end_of_the_eleven_and_leaves_the_rest():
    before = [1, 2, 0, 3, 4, 5, 6, 7, 8, 9, 10, 0, 21, 22, 0, 0, 23, 24, 0, 0]
    after = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 0, 0, 21, 22, 0, 0, 23, 24, 0, 0]
    assert check.reordered(before, after)
    assert check.reordered(before, [1, 2, 4, 3, 5, 6, 7, 8, 9, 10, 0] + before[11:])                              # another order of the ids is the reorder's to decide (F170)
    assert not check.reordered(before, [1, 2, 0, 3, 4, 5, 6, 7, 8, 9, 10] + before[11:])                            # the hole stays
    assert not check.reordered(before, [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 0] + before[11:])                            # another id
    assert not check.reordered(before, after[:12] + [99] + after[13:])                                               # a word of the rest changed
    assert not check.reordered(before, after[:11] + [9] + after[12:])
    assert not check.reordered(before, after[:-1])
    assert check.reordered([0] * 20, [0] * 20) and check.reordered(list(range(1, 21)), list(range(1, 21)))


def test_the_record_bytes_and_their_changes():
    words = [0x0A17] + [0] * 19
    out = check.record_bytes(words, 14)
    assert (out[0], out[1]) == (0x17, 0x0A) and out[0x32] == 14 and len(out) == 41
    assert check.byte_changes([1] + [0] * 19, 15, [0x0A17] + [0] * 19, 14) == [(0, 1, 0x17), (1, 0, 0x0A), (0x32, 15, 14)]
    assert check.byte_changes([5] * 20, 3, [5] * 20, 3) == []
    assert check.byte_changes([0] * 20, 3, [0] * 20, 4) == [(0x32, 3, 4)]


# ---------------------------------------------------------------- the runs

def test_the_record_is_accepted():
    assert check.record_errors(RECORD) == []
    run = RECORD['runs']['run1']
    first, last = run[tags()[0]], run[tags()[-1]]
    assert first['size'] == check.recount(first['words']) == 15 and last['size'] == check.recount(last['words']) == 14
    assert RECORD['runs']['run1'] == RECORD['runs']['run2'] and len(run) == 26


def test_the_bytes_that_differ_between_the_autosaves_state_and_the_final_are_the_twelve_of_t254():
    run = RECORD['runs']['run1']
    hole = run['step008-space']
    last = run[tags()[-1]]
    changes = check.byte_changes(hole['words'], hole['size'], last['words'], last['size'])
    assert changes == [(o - 7998, a, b) for o, a, b in check.T254.CHANGED] and len(changes) == 12


def test_a_record_of_another_task_or_other_runs_is_refused():
    assert check.record_errors({**RECORD, 'task': 'T254'}) == ['task or runs']
    rec = copy.deepcopy(RECORD)
    del rec['runs']['run2']
    assert check.record_errors(rec) == ['task or runs']
    assert 'the two runs differ' in check.record_errors(mutated('run2', 'step020-Down', main_menu=False))


def test_a_run_with_too_few_steps_or_a_wrong_first_state_is_refused():
    rec = copy.deepcopy(RECORD)
    rec['runs']['run1'] = dict(list(rec['runs']['run1'].items())[:10])               # a run that stops before the count changes
    assert 'run1: the count never changes' in check.record_errors(rec)
    for name in ('run1', 'run2'):
        t = tags(name)
        assert f'{name}: the first state is not a squad with a full list and its count' in check.record_errors(mutated(name, t[0], size=14))
        rec = copy.deepcopy(RECORD)
        for tag in t:                                                       # a first state whose slot is empty and whose count agrees with it
            rec['runs'][name][tag]['words'][2] = 0
            rec['runs'][name][tag]['size'] = 14
        errs = check.record_errors(rec)
        assert f'{name}: the first state is not a squad with a full list and its count' in errs and f'{name}: no slot is emptied' in errs
        rec = copy.deepcopy(RECORD)
        rec['runs'][name] = {tag: v for tag, v in list(rec["runs"][name].items())[:8]}               # a run that stops right after the slot is emptied
        assert f'{name}: the reorder of the first eleven at the Players screen' in check.record_errors(rec)
        rec = copy.deepcopy(RECORD)
        rec['runs'][name] = {tag: v for tag, v in list(rec['runs'][name].items())[:9]}               # a run that stops right after the reorder
        assert f'{name}: the reorder of the first eleven at the Players screen' not in check.record_errors(rec)
        rec = copy.deepcopy(RECORD)
        rec['runs'][name] = {}
        assert f'{name}: the steps' in check.record_errors(rec)


def test_every_transition_of_the_squad_is_checked():
    name = 'run1'
    t = tags(name)
    # the squad changes before the slot is emptied
    rec = copy.deepcopy(RECORD)
    rec['runs'][name]['step004-space']['words'][5] = 7
    assert f'{name}: the squad changes before the slot is emptied' in check.record_errors(rec)
    # the emptied slot: another word, another size
    rec = copy.deepcopy(RECORD)
    rec['runs'][name]['step008-space']['words'][4] = 1
    assert f'{name}: the emptied slot (the count is stale)' in check.record_errors(rec)
    rec = copy.deepcopy(RECORD)
    rec['runs'][name]['step008-space']['size'] = 14
    assert f'{name}: the emptied slot (the count is stale)' in check.record_errors(rec)
    # the screens at the emptied slot
    for key in ('main_menu',):
        assert f'{name}: the slot is emptied when the notice of the leaving player is dismissed' in check.record_errors(mutated(name, 'step008-space', **{key: False}))
    for key in ('player_details', 'press_key'):
        assert f'{name}: the slot is emptied when the notice of the leaving player is dismissed' in check.record_errors(mutated(name, 'step007-space', **{key: False}))
    # the reorder
    assert f'{name}: the reorder of the first eleven at the Players screen' in check.record_errors(mutated(name, 'step009-space', players_screen=False))
    assert f'{name}: the reorder of the first eleven at the Players screen' in check.record_errors(mutated(name, 'step009-space', size=14))
    rec = copy.deepcopy(RECORD)
    rec['runs'][name]['step009-space']['words'][12] = 1
    assert f'{name}: the reorder of the first eleven at the Players screen' in check.record_errors(rec)
    rec = copy.deepcopy(RECORD)
    rec['runs'][name]['step009-space']['words'] = copy.deepcopy(rec['runs'][name]['step008-space']['words'])
    assert f'{name}: the reorder of the first eleven at the Players screen' in check.record_errors(rec)
    # the recount
    assert f'{name}: the recount when the Players screen is left' in check.record_errors(mutated(name, 'step012-Escape', main_menu=False))
    assert f'{name}: the recount when the Players screen is left' in check.record_errors(mutated(name, 'step011-Escape', players_screen=False))
    assert f'{name}: the recount when the Players screen is left' in check.record_errors(mutated(name, 'step012-Escape', size=13))
    rec = copy.deepcopy(RECORD)
    rec['runs'][name]['step012-Escape']['words'][11] = 1
    assert f'{name}: the recount when the Players screen is left' in check.record_errors(rec)
    # after the recount
    rec = copy.deepcopy(RECORD)
    rec['runs'][name]['step020-Down']['size'] = 15
    assert f'{name}: the squad changes after the recount' in check.record_errors(rec)
    # the bytes
    rec = copy.deepcopy(RECORD)
    for tag in t[11:]:
        rec['runs'][name][tag]['words'][19] = 1
        rec['runs'][name][tag]['size'] = 15 - 1
    assert any(e.startswith(f'{name}: the changed bytes') for e in check.record_errors(rec))


def test_a_run_without_a_hole_or_a_recount_is_refused():
    rec = copy.deepcopy(RECORD)
    for tag in tags('run1'):
        rec['runs']['run1'][tag]['words'][2] = 2592
    assert 'run1: no slot is emptied' in check.record_errors(rec)
    rec = copy.deepcopy(RECORD)
    for tag in tags('run1'):
        rec['runs']['run1'][tag]['size'] = 15
    assert 'run1: the count never changes' in check.record_errors(rec)


# ---------------------------------------------------------------- the record is made from the runs

def test_make_record_reads_the_two_runs(tmp_path):
    for n in (1, 2):
        d = tmp_path / f'run{n}'
        d.mkdir()
        (d / 'club.json').write_text(json.dumps(RECORD['runs'][f'run{n}']))
    assert check.make_record(tmp_path / 'run1', tmp_path / 'run2') == RECORD


def test_the_record_is_not_overwritten_and_a_missing_record_fails(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, 'argv', ['check.py', '--record', 'a', 'b'])
    with pytest.raises(SystemExit, match='records are immutable'):
        check.main()
    monkeypatch.setattr(sys, 'argv', ['check.py', '--check'])
    monkeypatch.setattr(check, 'RECORD', tmp_path / 'absent.json')
    with pytest.raises(SystemExit, match='T255 FAILED: absent.json is missing'):
        check.main()


def test_the_checker_runs_and_fails_on_a_changed_listing_or_a_wrong_record(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(sys, 'argv', ['check.py', '--check'])
    assert check.main() == 0
    assert 'listing ok: 157 cited' in capsys.readouterr().out
    bad = tmp_path / 'r.json'
    bad.write_text(json.dumps(mutated('run1', 'step012-Escape', size=13)))
    monkeypatch.setattr(check, 'RECORD', bad)
    with pytest.raises(SystemExit, match='T255 FAILED'):
        check.main()
    monkeypatch.undo()
    f, a, t = check.CITED[0]
    monkeypatch.setattr(sys, 'argv', ['check.py', '--check'])
    monkeypatch.setattr(check, 'CITED', [(f, a, t + 'x')] + check.CITED[1:])
    with pytest.raises(SystemExit, match='listing'):
        check.main()
