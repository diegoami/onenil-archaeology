"""T233 (F230): the tactics screen of a match: the cited listing, the tables, the help box, the bit toggle, the keys, the replay of the committed sessions and the record."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t233_check", ROOT / "runs/T233/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T233/screen-r0001.json'
T228 = check.T228


def nz(counts):
    return {k: v for k, v in counts.items() if v}


def panel_text(byte):
    """A tactics screen: T228's panel of the byte (the club, the averages and the value of a sample) over the help box."""
    panel = T228.Panel('Blackburn R', '4-4-2', ('fine', 'ok', 'ok', 'average'), 5910000, byte)
    lines = [l.ljust(80) for l in T228.draw(panel)[:24]]
    box = check.draw()
    out = [l[:55] + (box[i].ljust(80)[55:80]) for i, l in enumerate(lines)]
    return '\n'.join(out + [''])


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 240


def test_a_changed_cited_text_is_refused(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    assert check.listing_errors() == [f'{f} {a}: {t} x']
    monkeypatch.setattr(check, 'CITED', [(f, '0000', t)])
    assert len(check.listing_errors()) == 1


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert len(check.TABLE_SHAS) == 3
    base = dict(check.DS)
    for (a, n) in check.TABLE_SHAS:
        for off in (0, n - 1):
            patched = dict(base)
            patched[a + off] ^= 1
            monkeypatch.setattr(check, 'DS', patched)
            assert check.table_errors() == [f'DS:{a:X}']


def test_the_constants_of_the_routine():
    assert (check.SCREEN_ROWS, check.SCREEN_COLS, check.FIRST_COL, check.LAST_COL, check.BLOCK_ROWS) == (25, 80, 56, 80, 24)
    assert (check.COUNT, check.HIGHLIGHT_ROW, check.TACTICS_AT) == (8, 15, 0x39)
    assert check.LABELS == ('positioning', 'possession', 'passing', 'aggression', 'defence', 'protection', 'offside', 'marking')
    assert check.DS[0xBEE] == 1
    assert (check.ESC, check.RET, check.UP, check.DOWN, check.LEFT, check.RIGHT, check.HOME, check.END, check.PGUP, check.PGDN) == (1, 2, 5, 6, 7, 8, 9, 10, 11, 12)
    assert check.KEY_NAMES['Enter'] == 2 and check.KEY_NAMES['Return'] == 2 and check.KEY_NAMES['PageDown'] == 12 and len(check.KEY_NAMES) == 11


def test_the_labels_are_those_of_the_panels_stored_screen():
    rows = T228.T221.template(0x3B82)
    for k, label in enumerate(check.LABELS):
        assert rows[check.HIGHLIGHT_ROW + k].count(label) == 1 and rows[check.HIGHLIGHT_ROW + k].index(label) == 22


# ---------------------------------------------------------------- the drawing

def test_the_help_box_is_the_stored_screen():
    lines = check.draw()
    assert len(lines) == 25 and max(len(l) for l in lines) <= 80
    assert lines[14][56:74] == '┌────────────────┐'
    assert lines[16][56:74] == '│   ↑↓-move      │'
    assert lines[18][56:74] == '│   ◄┘-change    │'
    assert lines[20][56:74] == '│  Esc-exit      │'
    assert lines[22][56:74] == '└────────────────┘'
    assert all(not l.strip() for l in lines[:14] + lines[23:])
    assert lines[15][56:74] == '│                │' and lines[17][56:74] == '│                │' and lines[19][56:74] == '│                │' and lines[21][56:74] == '│                │'


def test_the_block_is_the_columns_56_to_80_of_24_rows():
    box = check.box_of(check.draw())
    assert len(box) == 24 and {len(r) for r in box} == {25}
    assert box[14] == ' ┌────────────────┐      ' and box[0] == ' ' * 25
    assert check.box_of(['x' * 55 + 'yz'])[0] == 'yz' + ' ' * 23 and check.box_of(['x' * 80 + 'q'])[0] == 'x' * 25


def test_a_tactics_screen_is_told_from_other_screens():
    assert check.is_tactics(panel_text(0))
    assert not check.is_tactics('-change Esc-exit') and not check.is_tactics('FIRST TEAM AVERAGES Esc-exit') and not check.is_tactics('FIRST TEAM AVERAGES -change')


def test_the_tactics_are_read_back_and_the_box_compared():
    for byte in (0, 255, 0x4B, 1, 0x80):
        text = panel_text(byte)
        assert T228.read(text).tactics == byte
        assert check.differences(text) == [] and check.explain(text) == []


def test_a_changed_cell_of_the_box_is_a_difference():
    lines = [l.ljust(80) for l in panel_text(0x4B).split('\n')]
    lines[16] = lines[16][:62] + 'X' + lines[16][63:]
    assert [r for r, *_ in check.differences('\n'.join(lines))] == [17]
    assert 'row 17' in check.explain('\n'.join(lines))[0]
    lines = [l.ljust(80) for l in panel_text(0x4B).split('\n')]
    lines[0] = lines[0][:55] + 'X' + lines[0][56:]            # the column 56 is in the block
    assert [r for r, *_ in check.differences('\n'.join(lines))] == [1]
    lines = [l.ljust(80) for l in panel_text(0x4B).split('\n')]
    lines[0] = lines[0][:54] + 'X' + lines[0][55:]            # the column 55 is not
    assert check.differences('\n'.join(lines)) == []
    lines = [l.ljust(80) for l in panel_text(0x4B).split('\n')]
    lines[23] = lines[23][:60] + 'X' + lines[23][61:]
    assert [r for r, *_ in check.differences('\n'.join(lines))] == [24]
    lines = [l.ljust(80) for l in panel_text(0x4B).split('\n')]
    lines[24] = 'X' * 80
    assert check.differences('\n'.join(lines)) == []          # the row 25 is not in the block
    lines = [l.ljust(80) for l in panel_text(0x4B).split('\n')]
    lines[17] = lines[17][:30] + ' ' * 20 + lines[17][50:]
    assert check.differences('\n'.join(lines)) == [(0, 'the tactics', 'unreadable')]


def write_step(path, number, text, **rest):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'number': number, 'text': text, **rest}))


def test_the_corpus_takes_only_the_tactics_screens(tmp_path, monkeypatch):
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    good = panel_text(0x4B)
    write_step(tmp_path / 'runs/A/step-0001.json', 1, good)
    write_step(tmp_path / 'runs/B/step-0001.json', 1, good)
    write_step(tmp_path / 'runs/B/step-0002.json', 2, '\n'.join(good.split('\n')[:24]))
    write_step(tmp_path / 'runs/B/step-0003.json', 3, good.replace('FIRST TEAM AVERAGES', 'FIRST TEAM AVERAGEX'))
    write_step(tmp_path / 'runs/B/step-0004.json', 4, 'Esc-exit')
    (tmp_path / 'runs/D').mkdir()
    (tmp_path / 'runs/D/step-0001.json').write_text(json.dumps(['Esc-exit']))
    (tmp_path / 'runs/D/step-0002.json').write_text(json.dumps({'nothing': 'Esc-exit'}))
    found = check.corpus_screens()
    assert list(found.values()) == [['runs/A/step-0001.json', 2]]
    assert list(found) == ['\n'.join(l.rstrip() for l in good.split('\n'))]


# ---------------------------------------------------------------- the keys

def test_the_bit_of_the_row_is_flipped():
    assert [check.toggle(0, r) for r in range(1, 9)] == [1, 2, 4, 8, 16, 32, 64, 128]
    assert [check.toggle(255, r) for r in range(1, 9)] == [254, 253, 251, 247, 239, 223, 191, 127]
    assert check.toggle(check.toggle(0x4B, 3), 3) == 0x4B and check.toggle(0x4B, 3) == 0x4F


def test_the_row_moves_by_one_and_wraps_over_eight():
    assert [check.step(r, check.DOWN) for r in range(1, 9)] == [2, 3, 4, 5, 6, 7, 8, 1]
    assert [check.step(r, check.UP) for r in range(1, 9)] == [8, 1, 2, 3, 4, 5, 6, 7]
    assert [check.step(r, check.RIGHT) for r in range(1, 9)] == [2, 3, 4, 5, 6, 7, 8, 1]
    assert [check.step(r, check.LEFT) for r in range(1, 9)] == [8, 1, 2, 3, 4, 5, 6, 7]
    assert [check.step(r, check.HOME) for r in range(1, 9)] == [1] * 8 and [check.step(r, check.PGUP) for r in range(1, 9)] == [1] * 8
    assert [check.step(r, check.END) for r in range(1, 9)] == [8] * 8 and [check.step(r, check.PGDN) for r in range(1, 9)] == [8] * 8
    assert [check.step(3, k) for k in (check.ESC, check.RET, 0, 13, 255)] == [3] * 5


def test_return_flips_the_bit_and_escape_leaves():
    assert check.press(0, 1, check.RET) == (1, 1, False) and check.press(1, 1, check.RET) == (0, 1, False)
    assert check.press(0x4B, 8, check.RET) == (0xCB, 8, False)
    for row in range(1, 9):
        assert check.press(0x4B, row, check.ESC) == (0x4B, row, True)
    assert check.press(7, 2, check.DOWN) == (7, 3, False) and check.press(7, 2, 99) == (7, 2, False)


def test_a_sequence_of_keys_is_run_until_the_screen_is_left():
    assert check.run(0, 1, ['Down', 'Down', 'Return']) == (4, 3, False)
    assert check.run(5, 1, []) == (5, 1, False)
    assert check.run(0, 1, ['Return', 'Escape', 'Return']) == (1, 1, True)
    assert check.run(0, 1, ['Enter', 'Enter']) == (0, 1, False)
    assert check.run(0, 2, ['End', 'Home', 'PageDown', 'PageUp', 'Left', 'Right', 'Up']) == (0, 8, False)
    with pytest.raises(KeyError):
        check.run(0, 1, ['F1'])


def test_the_row_of_a_highlight():
    assert check.row_of([[15, 'positioning        push forward']]) == 1 and check.row_of([[22, 'marking                   zonal']]) == 8
    assert check.row_of([[18, 'Change tactics  ║ │ aggression           go in hard']]) == 4
    assert check.row_of([[16, 'possession']]) == 2 and check.row_of([[17, 'passing']]) == 3 and check.row_of([[19, 'defence']]) == 5
    assert check.row_of([[20, 'protection']]) == 6 and check.row_of([[21, 'offside']]) == 7
    assert check.row_of([[14, 'positioning']]) is None and check.row_of([[15, 'possession']]) is None and check.row_of([[15, 'Change tactics']]) is None
    assert check.row_of([]) is None and check.row_of(None) is None
    assert check.row_of([[18, 'Change tactics'], [17, 'passing  x']]) == 3


def record(number, byte, row, keys, tactics=True):
    text = panel_text(byte) if tactics else 'the match menu'
    return {'number': number, 'text': text, 'keys': keys, 'highlighted': [[check.HIGHLIGHT_ROW + row - 1, check.LABELS[row - 1] + '  x']] if tactics else [[3, 'x']]}


def test_the_replay_follows_the_keys_between_two_tactics_screens():
    a = record(1, 0x4B, 1, [])
    b = record(2, 0x4B, 2, ['Down'])
    c = record(3, 0x49, 2, ['Return'])
    d = record(4, 0x49, 2, ['Escape'], tactics=False)
    counts, bad = check.replay([(a, b, 'runs/X'), (b, c, 'runs/X'), (c, d, 'runs/X')])
    assert bad == []
    assert nz(counts) == {'steps that stay on the screen': 2, 'steps that change a tactic': 1, 'steps that move the row': 1, 'steps that leave the screen': 1}


def test_the_replay_counts_a_step_without_a_key():
    p = record(1, 0, 8, [])
    counts, bad = check.replay([(p, record(2, 0, 8, []), 'runs/X')])
    assert bad == [] and nz(counts) == {'steps that stay on the screen': 1, 'steps without a key': 1}


def test_the_replay_refuses_a_step_the_model_does_not_give():
    a = record(1, 0, 1, [])
    counts, bad = check.replay([(a, record(2, 0, 3, ['Down']), 'runs/X')])
    assert bad == ['runs/X step 2: the model gives 0 row 2, the screen 0 row 3']
    counts, bad = check.replay([(a, record(2, 1, 1, ['Down']), 'runs/X')])
    assert len(bad) == 1 and 'row 2' in bad[0]
    counts, bad = check.replay([(a, record(2, 0, 1, ['Escape']), 'runs/X')])
    assert bad == ['runs/X step 2: the model leaves the screen, the screen shows it']
    counts, bad = check.replay([(a, record(2, 0, 1, ['Down'], tactics=False), 'runs/X')])
    assert bad == ['runs/X step 2: the screen is not the tactics screen and the model stays']


def test_a_burst_that_loses_one_key_is_counted_and_two_lost_are_refused():
    a = record(1, 0, 1, [])
    counts, bad = check.replay([(a, record(2, 0, 4, ['Down'] * 4), 'runs/X')])
    assert bad == [] and nz(counts) == {'steps of several keys that lose one key': 1}
    counts, bad = check.replay([(a, record(2, 0, 3, ['Down'] * 4), 'runs/X')])
    assert len(bad) == 1
    counts, bad = check.replay([(a, record(2, 0, 5, ['Down'] * 4), 'runs/X')])
    assert bad == [] and nz(counts) == {'steps that move the row': 1, 'steps that stay on the screen': 1}
    counts, bad = check.replay([(a, record(2, 0, 2, ['Down', 'Down']), 'runs/X')])
    assert bad == [] and nz(counts) == {'steps of several keys that lose one key': 1}
    counts, bad = check.replay([(a, record(2, 0, 1, ['Down']), 'runs/X')])
    assert len(bad) == 1          # a single key is never lost


def test_a_burst_with_a_return_is_exact():
    a = record(1, 0x4B, 1, [])
    counts, bad = check.replay([(a, record(2, 0x4B ^ 8, 4, ['Down', 'Down', 'Down', 'Return']), 'runs/X')])
    assert bad == [] and nz(counts) == {'steps that stay on the screen': 1, 'steps that change a tactic': 1, 'steps that move the row': 1}


def test_the_replay_skips_a_previous_screen_without_a_selected_row():
    p = record(1, 0, 1, [])
    p['highlighted'] = []
    counts, bad = check.replay([(p, record(2, 0, 2, ['Down']), 'runs/X')])
    assert bad == [] and nz(counts) == {'previous screens without a selected row': 1}


def test_leaving_by_escape_from_any_row_is_a_leaving():
    for row in (1, 8):
        counts, bad = check.replay([(record(1, 0, row, []), record(2, 0, row, ['Escape'], tactics=False), 'runs/X')])
        assert bad == [] and nz(counts) == {'steps that leave the screen': 1}


def test_the_screen_opens_at_the_row_it_was_left_at():
    outside = record(1, 0, 1, [], tactics=False)
    first = record(2, 0, 1, ['Return'])
    down = record(3, 0, 3, ['Down', 'Down'])
    out = record(4, 0, 3, ['Escape'], tactics=False)
    again = record(5, 0, 3, ['Return'])
    pairs = [(outside, first, 'runs/X'), (first, down, 'runs/X'), (down, out, 'runs/X'), (out, again, 'runs/X')]
    counts, bad = check.replay(pairs)
    assert bad == [] and counts['entries'] == 2 and counts['entries at the row the screen was left at (the first at row 1)'] == 2
    wrong = record(5, 0, 1, ['Return'])
    counts, bad = check.replay([(outside, first, 'runs/X'), (first, down, 'runs/X'), (down, out, 'runs/X'), (out, wrong, 'runs/X')])
    assert bad == ['runs/X step 5: the screen opens at the row 1, the model 3']
    counts, bad = check.replay([(outside, record(2, 0, 3, ['Return']), 'runs/X')])
    assert bad == ['runs/X step 2: the screen opens at the row 3, the model 1']
    counts, bad = check.replay([(outside, first, 'runs/X'), (outside, first, 'runs/Y')])
    assert bad == [] and counts['entries'] == 2


def test_the_sessions_pairs_are_consecutive_steps(tmp_path, monkeypatch):
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    write_step(tmp_path / 'runs/S/step-0001.json', 1, 'a')
    write_step(tmp_path / 'runs/S/step-0002.json', 2, 'b', keys=['Down'])
    write_step(tmp_path / 'runs/S/step-0004.json', 4, 'c')
    write_step(tmp_path / 'runs/T/step-0001.json', 1, 'y')
    (tmp_path / 'runs/T/step-0002.json').write_text(json.dumps([1]))
    (tmp_path / 'runs/T/step-0003.json').write_text(json.dumps({'text': 'z'}))
    pairs = check.session_pairs()
    assert [(a['number'], b['number'], w) for a, b, w in pairs] == [(1, 2, 'runs/S')]


# ---------------------------------------------------------------- the corpus and the record

def test_the_corpus_counts_the_committed_screens_and_sessions():
    screens = check.corpus_screens()
    assert len(screens) == 12 and sum(n for _, n in screens.values()) == 34
    counts, bad = check.invariants(screens, check.session_pairs())
    assert bad == []
    assert counts['screens'] == 12 and counts['records'] == 34 and counts['distinct tactics bytes'] == 9
    assert counts['replay: steps that stay on the screen'] == 30 and counts['replay: steps that leave the screen'] == 4 and counts['replay: entries'] == 4
    assert counts['replay: steps that change a tactic'] == 22 and counts['replay: steps that move the row'] == 9


def test_the_invariants_refuse_a_screen_the_routine_does_not_draw():
    good = panel_text(0x4B)
    bad_text = good.replace('Esc-exit', 'Esc-exiT')
    counts, bad = check.invariants({good: ['a', 1], bad_text: ['b', 1]}, [])
    assert counts == {} and len(bad) == 1 and bad[0][0] == 'b'
    counts, bad = check.invariants({good: ['a', 3], panel_text(0): ['b', 2]}, [])
    assert bad == [] and counts == {'distinct tactics bytes': 2, 'records': 5, 'screens': 2}
    a = record(1, 0, 1, [])
    counts, bad = check.invariants({good: ['a', 1]}, [(a, record(2, 0, 3, ['Down']), 'runs/X')])
    assert len(bad) == 1 and bad[0][0] == 'replay'


def test_the_record_agrees_with_the_committed_screens():
    rec = json.loads(REC.read_text())
    counts, _ = check.invariants(check.corpus_screens(), check.session_pairs())
    assert rec['task'] == 'T233' and rec['counts'] == counts
