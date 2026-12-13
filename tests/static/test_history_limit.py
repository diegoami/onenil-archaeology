"""T251 (F247): the history block holds thirty records; a season's end moves twenty-nine on, drops the oldest, writes the new record first (06E8:26C3), on a crafted block of thirty."""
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
spec = importlib.util.spec_from_file_location("t251_check", ROOT / "runs/T251/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())
RUN = check.HERE / 'run-r0001'
SPEC = check.SPEC
BEFORE = [bytes(r) for r in SPEC.RECORDS]
NEW = bytes(RECORD['new_record'])


def line(name, addr):
    return dict((a, t) for f, a, t in check.CITED if f == name)[addr]


def errors_of(rec, directory=RUN):
    return check.record_errors(rec, directory)


# ---------------------------------------------------------------- the listing

def test_the_listing_holds_every_cited_instruction():
    assert check.listing_errors() == []
    assert len(check.CITED) == 75
    assert {f for f, _, _ in check.CITED} == {'seg_06E8_04.asm', 'seg_24BC_01.asm', 'seg_01EF_04.asm'}


def test_a_changed_instruction_is_refused(monkeypatch):
    cited = list(check.CITED)
    for i in range(0, len(cited), 5):
        f, a, t = cited[i]
        monkeypatch.setattr(check, 'CITED', cited[:i] + [(f, a, t + ' ')] + cited[i + 1:])
        assert check.listing_errors() == [f'{f} {a}: {t} ']


def test_the_key_instructions_of_the_shift():
    assert line('seg_06E8_04.asm', '26C3') == 'enter 8, 0'
    assert any(t == 'push 0x6af' for f, a, t in check.CITED)
    assert any(t == 'push 0x3b' for f, a, t in check.CITED)
    assert any(t.endswith('0x27], ax') or '0x27' in t for f, a, t in check.CITED)


def test_the_sizes():
    assert (check.COUNT, check.SIZE, check.MOVE) == (30, 0x3B, 0x6AF)
    assert check.MOVE == 29 * check.SIZE
    assert (check.YEAR_AT, check.PRESENT_AT) == (0x27, 0x18)
    assert check.POSITION == {'p01': 1, 'p02': 2, 'p29': 29, 'p30': 30, 'p30-again': 30}
    assert check.SHOTS == ['p01', 'p02', 'p29', 'p30', 'p30-again'] and check.SHOT_FILES == [s + '.png' for s in check.SHOTS]


# ---------------------------------------------------------------- the crafted block

def test_the_crafted_block_is_thirty_distinct_records_all_in_use():
    assert len(BEFORE) == 30 and len(set(BEFORE)) == 30
    assert all(len(r) == 0x3B and r[0x18] for r in BEFORE)
    assert [check.year_of(r) for r in BEFORE] == list(range(1996, 1966, -1))


# ---------------------------------------------------------------- the model

def test_the_shift_puts_the_new_record_first_and_drops_the_oldest():
    after = check.shifted(BEFORE, NEW)
    assert len(after) == 30 and after[0] == NEW and after[1:] == BEFORE[:29]
    assert BEFORE[29] not in after and NEW not in BEFORE


def test_the_shift_keeps_the_count_at_thirty_whatever_the_block():
    block = [bytes([n]) * 0x3B for n in range(30)]
    after = check.shifted(block, b'new')
    assert after == [b'new'] + block[:29] and len(after) == 30


def test_the_shift_refuses_a_block_of_another_size():
    with pytest.raises(AssertionError):
        check.shifted(BEFORE[:29], NEW)


def test_the_year_is_the_season_plus_the_save_year():
    assert check.new_year(2, 1995) == 1997 and check.new_year(1, 1000) == 1001
    assert check.year_of(NEW) == 1997 == check.new_year(RECORD['season_after'], RECORD['year_base'])
    assert check.year_of(bytes(0x27) + bytes([0x34, 0x12]) + bytes(20)) == 0x1234


def test_the_positions_number_the_records_from_one():
    page = check.positions(check.shifted(BEFORE, NEW))
    assert sorted(page) == list(range(1, 31)) and page[1] == NEW and page[2] == BEFORE[0] and page[29] == BEFORE[27] and page[30] == BEFORE[28]


def test_the_digest_is_a_sha256_of_the_bytes():
    assert check.digest(NEW) == hashlib.sha256(NEW).hexdigest() and check.digest(list(NEW)) == check.digest(NEW)


# ---------------------------------------------------------------- the run

def test_the_run_is_accepted_and_the_record_is_the_runs():
    assert errors_of(RECORD) == []
    assert RECORD['task'] == 'T251' and sorted(RECORD['shots']) == sorted(check.SHOTS)
    assert RECORD['years_after'][:3] == [1997, 1996, 1995] and RECORD['years_after'][-1] == 1968
    assert (RECORD['week_after'], RECORD['season_after'], RECORD['year_base'], RECORD['manager_index']) == (0, 2, 1995, 1)


def test_the_committed_screens_are_the_recorded_ones():
    for shot in check.SHOTS:
        assert hashlib.sha256((RUN / f'{shot}.png').read_bytes()).hexdigest() == RECORD['shots'][shot]
    assert (RUN / 'p30.png').read_bytes() == (RUN / 'p30-again.png').read_bytes()
    assert len({(RUN / f).read_bytes() for f in check.SHOT_FILES}) == 4


def test_the_run_records_the_digests_of_the_block_before_and_after():
    assert RECORD['before'] == [hashlib.sha256(r).hexdigest() for r in BEFORE]
    assert RECORD['after'][1:] == RECORD['before'][:29] and RECORD['after'][0] == hashlib.sha256(NEW).hexdigest()
    assert RECORD['before'][29] not in RECORD['after']


def mutated(**changes):
    rec = copy.deepcopy(RECORD)
    rec.update(changes)
    return rec


def test_each_claim_about_the_block_is_checked():
    assert errors_of(mutated(before=RECORD['before'][::-1])) != []
    assert errors_of(mutated(before=RECORD['before'][:29])) != []
    assert 'the block after is not the shifted one' in errors_of(mutated(after=RECORD['after'][::-1]))
    assert 'the block after is not the shifted one' in errors_of(mutated(after=RECORD['before']))      # nothing moved
    assert 'the block after is not the shifted one' in errors_of(mutated(after=[RECORD['after'][0]] + RECORD['before'][1:] + [RECORD['before'][0]][:0]))
    assert 'the block before' in errors_of(mutated(after=RECORD['after'][:29]))
    assert 'the block before' in errors_of(mutated(new_record=RECORD['new_record'][:58]))
    assert 'the block before' in errors_of(mutated(new_record=RECORD['new_record'] + [0]))


def test_the_years_are_checked():
    assert 'the years' in errors_of(mutated(years_after=[1998] + RECORD['years_after'][1:]))
    assert 'the years' in errors_of(mutated(season_after=3))
    assert 'the years' in errors_of(mutated(year_base=1994))


def test_the_state_after_the_season_is_checked():
    assert 'the state after the season' in errors_of(mutated(week_after=1))
    assert 'the state after the season' in errors_of(mutated(manager_index=0))
    rec = mutated(season_after=3, year_base=1994)                    # the year agrees, the season does not
    assert 'the state after the season' in errors_of(rec)


def test_a_kept_oldest_or_an_old_new_record_is_refused():
    old = bytes(BEFORE[29])
    shifted_wrong = [bytes(NEW)] + BEFORE[:28] + [old]                # the oldest kept, the 29th dropped
    rec = mutated(after=[check.digest(r) for r in shifted_wrong])
    assert 'the oldest record is kept or the new one is not new' in errors_of(rec)
    rec = mutated(new_record=list(BEFORE[0]), after=[check.digest(r) for r in [BEFORE[0]] + BEFORE[:29]])
    assert 'the oldest record is kept or the new one is not new' in errors_of(rec)
    blank = bytearray(NEW)
    blank[0x18] = 0
    rec = mutated(new_record=list(blank), after=[check.digest(blank)] + RECORD['after'][1:])
    assert 'the oldest record is kept or the new one is not new' in errors_of(rec)


def test_a_changed_screen_is_refused(tmp_path):
    shutil.copytree(RUN, tmp_path / 'run')
    d = tmp_path / 'run'
    assert errors_of(RECORD, d) == []
    for shot in check.SHOTS:
        saved = (d / f'{shot}.png').read_bytes()
        other = (d / ('p02.png' if shot != 'p02' else 'p01.png')).read_bytes()
        (d / f'{shot}.png').write_bytes(other)
        assert errors_of(RECORD, d) != [], shot
        (d / f'{shot}.png').write_bytes(saved)
    assert errors_of(RECORD, d) == []


def test_the_screens_are_at_the_positions_they_show():
    page = check.positions(check.shifted(BEFORE, NEW))
    wrong = dict(check.POSITION, p29=28)
    try:
        check.POSITION = wrong
        assert errors_of(RECORD) != []
    finally:
        check.POSITION = {'p01': 1, 'p02': 2, 'p29': 29, 'p30': 30, 'p30-again': 30}
    assert errors_of(RECORD) == [] and page[29] == BEFORE[27]


def test_the_last_screen_must_repeat_the_one_before(tmp_path):
    shutil.copytree(RUN, tmp_path / 'run')
    d = tmp_path / 'run'
    rec = copy.deepcopy(RECORD)
    (d / 'p30-again.png').write_bytes((d / 'p29.png').read_bytes())
    rec['shots']['p30-again'] = hashlib.sha256((d / 'p29.png').read_bytes()).hexdigest()
    assert 'the screens are not four different ones with the last repeated' in errors_of(rec, d)      # four different, the last not repeated
    rec = copy.deepcopy(RECORD)
    (d / 'p30-again.png').write_bytes((d / 'p30.png').read_bytes())
    (d / 'p01.png').write_bytes((d / 'p02.png').read_bytes())
    rec['shots']['p01'] = rec['shots']['p02']
    assert 'the screens are not four different ones with the last repeated' in errors_of(rec, d)      # repeated, only three different


def test_a_digest_that_is_not_the_files_is_refused():
    rec = mutated(shots=dict(RECORD['shots'], p01='0' * 64))
    assert 'p01.png: digest' in errors_of(rec)


def test_a_record_of_another_task_or_with_other_screens_is_refused():
    assert errors_of(mutated(task='T250')) == ['task or shots']
    assert errors_of(mutated(shots={'p01': RECORD['shots']['p01']})) == ['task or shots']


# ---------------------------------------------------------------- the record is made from two equal runs

def test_make_record_needs_two_equal_runs(tmp_path):
    a, b = tmp_path / 'a', tmp_path / 'b'
    shutil.copytree(RUN, a)
    shutil.copytree(RUN, b)
    rec = check.make_record(a, b)
    assert rec['task'] == 'T251' and rec['shots'] == RECORD['shots'] and 'files.json' not in rec
    (b / 'p30.png').write_bytes(b'x')
    with pytest.raises(SystemExit, match='p30.png differs'):
        check.make_record(a, b)
    shutil.copy(RUN / 'p30.png', b / 'p30.png')
    files = json.loads((b / 'files.json').read_text())
    files['season_after'] = 9
    (b / 'files.json').write_text(json.dumps(files))
    with pytest.raises(SystemExit, match='files.json differs between the two runs$'):
        check.make_record(a, b)


def test_the_committed_record_is_made_from_the_committed_run(tmp_path):
    a = tmp_path / 'a'
    shutil.copytree(RUN, a)
    assert check.make_record(a, a) == RECORD


def test_the_record_is_not_overwritten(monkeypatch, capsys):
    monkeypatch.setattr(sys, 'argv', ['check.py', '--record', str(RUN), str(RUN)])
    with pytest.raises(SystemExit, match='records are immutable'):
        check.main()


def test_the_checker_runs(monkeypatch, capsys):
    monkeypatch.setattr(sys, 'argv', ['check.py', '--check'])
    assert check.main() == 0
    out = capsys.readouterr().out
    assert 'listing ok: 75 cited' in out and 'run ok' in out and '5 screens' in out


def test_the_checker_fails_on_a_changed_listing(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + 'x')] + check.CITED[1:])
    monkeypatch.setattr(sys, 'argv', ['check.py', '--check'])
    with pytest.raises(SystemExit, match='listing'):
        check.main()


def test_the_checker_fails_on_a_wrong_record(monkeypatch, tmp_path):
    bad = tmp_path / 'r.json'
    bad.write_text(json.dumps(mutated(week_after=3)))
    monkeypatch.setattr(check, 'RECORD', bad)
    monkeypatch.setattr(sys, 'argv', ['check.py', '--check'])
    with pytest.raises(SystemExit, match='FAILED'):
        check.main()
