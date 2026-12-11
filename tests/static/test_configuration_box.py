"""T232 (F229): the game configuration box: the cited listing, the tables, the drawing, the reading of the ticks, the keys, the replay of the committed sessions, the saved games' settings and the record."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t232_check", ROOT / "runs/T232/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T232/box-r0001.json'
HAVE_SAVES = (ROOT / '.cache/saves/new-season/SAVE1.1-0').exists()
ON = (1, 1, 1, 1, 1)


def nz(counts):
    return {k: v for k, v in counts.items() if v}


def text_of(settings):
    return '\n'.join(check.draw(settings))


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 280


def test_a_changed_cited_text_is_refused(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    assert check.listing_errors() == [f'{f} {a}: {t} x']
    monkeypatch.setattr(check, 'CITED', [(f, '0000', t)])
    assert len(check.listing_errors()) == 1


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert len(check.TABLE_SHAS) == 4
    base = dict(check.DS)
    for (a, n) in check.TABLE_SHAS:
        for off in (0, n - 1):
            patched = dict(base)
            patched[a + off] ^= 1
            monkeypatch.setattr(check, 'DS', patched)
            assert check.table_errors() == [f'DS:{a:X}']


def test_the_constants_of_the_routine():
    assert (check.SCREEN_ROWS, check.SCREEN_COLS, check.FIRST_COL, check.LAST_COL, check.BLOCK_ROWS) == (25, 80, 56, 80, 24)
    assert (check.TICK_COL, check.COUNT, check.FLAGS_AT, check.SETTINGS) == (79, 6, 0xF2, 5)
    assert check.ROWS == (8, 10, 12, 14, 16, 18) and check.SYMBOLS == ('x', '√')
    assert check.WORDS == ('Watch match', 'Sacking', 'Auto save game', 'Friendlies', 'Auto player select', 'Continue')
    assert [check.DS[0x20 + k] for k in range(8)] == [1, 0, 8, 10, 12, 14, 16, 18]
    assert (check.ESC, check.RET, check.UP, check.DOWN, check.LEFT, check.RIGHT, check.HOME, check.END, check.PGUP, check.PGDN) == (1, 2, 5, 6, 7, 8, 9, 10, 11, 12)
    assert check.KEY_NAMES['Return'] == 2 and check.KEY_NAMES['PageDown'] == 12 and len(check.KEY_NAMES) == 10


# ---------------------------------------------------------------- the drawing

def test_the_symbol_of_a_setting_is_the_table_byte():
    assert check.symbol(0) == 'x' and check.symbol(1) == '√'


def test_the_drawing_has_the_box_the_labels_the_help_and_the_ticks():
    lines = check.draw((0, 1, 1, 0, 1))
    assert len(lines) == 25 and max(len(l) for l in lines) == 80
    assert lines[6][56:80] == '╔════════════════════╦═╕'
    assert lines[7][56:80] == '║ Watch match        ║x│'
    assert lines[9][56:80] == '║ Sacking            ║√│'
    assert lines[11][56:80] == '║ Auto save game     ║√│'
    assert lines[13][56:80] == '║ Friendlies         ║x│'
    assert lines[15][56:80] == '║ Auto player select ║√│'
    assert lines[17][56:80] == '║ Continue           ║√│'
    assert lines[18][56:80] == '╚════════════════════╩═╛'
    assert lines[22].strip() == '↑↓-move ◄┘-select' and lines[22].index('↑') == 59
    assert all(not l.strip() for l in lines[:6] + lines[19:22] + lines[23:])
    assert check.draw(ON)[7][78] == '√' and check.draw((0,) * 5)[17][78] == '√'


def test_the_drawing_places_the_tick_on_its_own_row_only():
    for k in range(5):
        values = tuple(0 if i == k else 1 for i in range(5))
        lines = check.draw(values)
        assert [lines[r - 1][78] for r in check.ROWS[:5]] == ['x' if i == k else '√' for i in range(5)]
    assert check.draw((0, 0, 0, 0, 0))[17][77] == '║' and check.draw(ON)[17][79] == '│'


def test_the_block_is_the_columns_56_to_80_of_24_rows():
    lines = check.draw(ON)
    box = check.box_of(lines)
    assert len(box) == 24 and {len(r) for r in box} == {25}
    assert box[7] == ' ║ Watch match        ║√│' and box[0] == ' ' * 25 and box[6][0] == ' '
    assert check.box_of(['x' * 55 + 'yz'])[0] == 'yz' + ' ' * 23 and check.box_of(['x' * 80 + 'q'])[0] == 'x' * 25


def test_the_ticks_are_read_back_to_the_settings():
    for values in ((0, 1, 1, 1, 1), (1, 0, 1, 0, 1), ON, (0,) * 5):
        assert check.read(text_of(values)) == (values, 1)
    lines = check.draw(ON)
    lines[9] = lines[9][:78] + '?' + lines[9][79:]
    assert check.read('\n'.join(lines)) == ((1, None, 1, 1, 1), 1)
    lines = check.draw(ON)
    lines[17] = lines[17][:78] + 'x' + lines[17][79:]
    assert check.read('\n'.join(lines)) == (ON, 0)
    lines = check.draw(ON)
    lines[7] = lines[7][:77] + '√' + lines[7][78:]          # the neighbouring cell is not the tick
    assert check.read('\n'.join(lines)) == (ON, 1)


def test_the_box_is_told_from_other_screens():
    assert check.is_box(text_of(ON)) and not check.is_box('Watch match') and not check.is_box('Auto player select')


def test_a_screen_is_compared_with_its_drawing():
    text = text_of((0, 1, 1, 1, 1))
    assert check.differences(text) == [] and check.explain(text) == []
    lines = [l.ljust(80) for l in text.split('\n')]
    lines[10] = lines[10][:60] + 'X' + lines[10][61:]
    assert [r for r, *_ in check.differences('\n'.join(lines))] == [11]
    assert 'row 11' in check.explain('\n'.join(lines))[0]
    lines = [l.ljust(80) for l in text.split('\n')]
    lines[0] = lines[0][:55] + 'X' + lines[0][56:]            # the column 56 is in the block
    assert [r for r, *_ in check.differences('\n'.join(lines))] == [1]
    lines = [l.ljust(80) for l in text.split('\n')]
    lines[0] = lines[0][:54] + 'X' + lines[0][55:]            # the column 55 is not
    assert check.differences('\n'.join(lines)) == []
    lines = [l.ljust(80) for l in text.split('\n')]
    lines[23] = lines[23][:60] + 'X' + lines[23][61:]
    assert [r for r, *_ in check.differences('\n'.join(lines))] == [24]
    lines = [l.ljust(80) for l in text.split('\n')]
    lines[24] = 'X' * 80
    assert check.differences('\n'.join(lines)) == []          # the row 25 is not in the block
    lines = [l.ljust(80) for l in text.split('\n')]
    lines[9] = lines[9][:78] + '?' + lines[9][79:]
    assert check.differences('\n'.join(lines)) == [(0, 'a tick', 'unreadable')]
    lines = [l.ljust(80) for l in text.split('\n')]
    lines[17] = lines[17][:78] + 'x' + lines[17][79:]
    assert check.differences('\n'.join(lines)) == [(0, 'a tick', 'unreadable')]


def write_step(path, number, text, **rest):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'number': number, 'text': text, **rest}))


def test_the_corpus_takes_only_the_box_screens(tmp_path, monkeypatch):
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    good = check.draw((0, 1, 1, 1, 1))
    write_step(tmp_path / 'runs/A/step-0001.json', 1, '\n'.join(good))
    write_step(tmp_path / 'runs/B/step-0001.json', 1, '\n'.join(good))
    write_step(tmp_path / 'runs/B/step-0002.json', 2, '\n'.join(good[:24]))
    write_step(tmp_path / 'runs/B/step-0003.json', 3, '\n'.join(good).replace('Watch match', 'Watch mat'))
    write_step(tmp_path / 'runs/B/step-0004.json', 4, 'Auto player select')
    (tmp_path / 'runs/D').mkdir()
    (tmp_path / 'runs/D/step-0001.json').write_text(json.dumps(['Auto player select']))
    (tmp_path / 'runs/D/step-0002.json').write_text(json.dumps({'nothing': 'Auto player select'}))
    found = check.corpus_screens()
    assert list(found.values()) == [['runs/A/step-0001.json', 2]]
    assert list(found) == ['\n'.join(l.rstrip() for l in good)]


# ---------------------------------------------------------------- the keys

def test_the_row_moves_by_one_and_wraps_over_six():
    assert [check.step(r, check.DOWN) for r in range(1, 7)] == [2, 3, 4, 5, 6, 1]
    assert [check.step(r, check.UP) for r in range(1, 7)] == [6, 1, 2, 3, 4, 5]
    assert [check.step(r, check.RIGHT) for r in range(1, 7)] == [2, 3, 4, 5, 6, 1]
    assert [check.step(r, check.LEFT) for r in range(1, 7)] == [6, 1, 2, 3, 4, 5]
    assert [check.step(r, check.HOME) for r in range(1, 7)] == [1] * 6 and [check.step(r, check.PGUP) for r in range(1, 7)] == [1] * 6
    assert [check.step(r, check.END) for r in range(1, 7)] == [6] * 6 and [check.step(r, check.PGDN) for r in range(1, 7)] == [6] * 6
    assert [check.step(3, k) for k in (check.ESC, check.RET, 0, 13, 255)] == [3] * 5


def test_return_toggles_the_row_and_leaves_on_continue():
    assert check.press((1, 1, 1, 1, 1), 1, check.RET) == ((0, 1, 1, 1, 1), 1, False)
    assert check.press((0, 1, 1, 1, 1), 1, check.RET) == ((1, 1, 1, 1, 1), 1, False)
    for row in range(1, 6):
        values = [1] * 5
        values[row - 1] = 0
        assert check.press(ON, row, check.RET) == (tuple(values), row, False)
        assert check.press(tuple(values), row, check.RET) == (ON, row, False)
    assert check.press((0, 0, 0, 0, 0), 5, check.RET) == ((0, 0, 0, 0, 1), 5, False)
    assert check.press((7, 1, 1, 1, 1), 1, check.RET) == ((0, 1, 1, 1, 1), 1, False)
    assert check.press((0, 1, 1, 1, 1), 6, check.RET) == ((0, 1, 1, 1, 1), 6, True)
    assert check.press(ON, 6, check.RET)[2] is True


def test_escape_leaves_from_any_row_and_other_keys_stay():
    for row in range(1, 7):
        assert check.press((0, 1, 0, 1, 0), row, check.ESC) == ((0, 1, 0, 1, 0), row, True)
    assert check.press(ON, 2, check.DOWN) == (ON, 3, False) and check.press(ON, 2, check.UP) == (ON, 1, False)
    assert check.press(ON, 2, 99) == (ON, 2, False)


def test_a_sequence_of_keys_is_run_until_the_box_is_left():
    assert check.run(ON, 1, ['Down', 'Down', 'Return']) == ((1, 1, 0, 1, 1), 3, False)
    assert check.run(ON, 1, []) == (ON, 1, False)
    assert check.run(ON, 5, ['Down', 'Return']) == (ON, 6, True)
    assert check.run(ON, 1, ['Escape', 'Return', 'Down']) == (ON, 1, True)
    assert check.run(ON, 1, ['Return', 'Escape', 'Return']) == ((0, 1, 1, 1, 1), 1, True)
    assert check.run(ON, 2, ['End', 'Home', 'PageDown', 'PageUp', 'Left', 'Right', 'Up']) == (ON, 6, False)
    with pytest.raises(KeyError):
        check.run(ON, 1, ['F1'])


def test_the_row_of_a_highlight():
    assert check.row_of([[7, 'Watch match']]) == 1 and check.row_of([[17, 'Continue']]) == 6
    assert check.row_of([[13, '1│7,9│4│0,0│0│0│ ║ Friendlies']]) == 4
    assert check.row_of([[9, '│ ║ Sacking   ']]) == 2 and check.row_of([[11, 'Auto save game  ']]) == 3 and check.row_of([[15, 'x ║ Auto player select']]) == 5
    assert check.row_of([[8, 'Watch match']]) is None and check.row_of([[7, 'Sacking']]) is None
    assert check.row_of([]) is None and check.row_of(None) is None
    assert check.row_of([[1, 'Sacking'], [9, 'Sacking']]) == 2


def record(number, settings, row, keys, box=True):
    text = text_of(settings) if box else 'the main menu'
    return {'number': number, 'text': text, 'keys': keys, 'highlighted': [[check.ROWS[row - 1] - 1, check.WORDS[row - 1]]] if box else [[3, 'x']]}


def test_the_replay_follows_the_keys_between_two_box_screens():
    a = record(1, ON, 1, [])
    pairs = [(a, record(2, ON, 2, ['Down']), 'runs/X'), (record(2, ON, 2, ['Down']), record(3, (1, 0, 1, 1, 1), 2, ['Return']), 'runs/X'),
             (record(3, (1, 0, 1, 1, 1), 2, ['Return']), record(4, ON, 2, ['Escape'], box=False), 'runs/X')]
    c, bad = check.replay(pairs)
    assert bad == []
    assert nz(c) == {'steps that stay in the box': 2, 'steps that change a setting': 1, 'steps that move the row': 1, 'steps that leave the box': 1}


def test_the_replay_counts_a_step_without_a_key_and_a_leaving_on_continue():
    p = record(1, ON, 6, [])
    c, bad = check.replay([(p, record(2, ON, 6, []), 'runs/X'), (p, record(3, ON, 6, ['Return'], box=False), 'runs/X')])
    assert bad == []
    assert nz(c) == {'steps that stay in the box': 1, 'steps without a key': 1, 'steps that leave the box': 1, 'steps that leave on Continue': 1}


def test_the_replay_refuses_a_step_the_model_does_not_give():
    a = record(1, ON, 1, [])
    c, bad = check.replay([(a, record(2, ON, 3, ['Down']), 'runs/X')])
    assert bad == ['runs/X step 2: the model gives (1, 1, 1, 1, 1) row 2, the screen (1, 1, 1, 1, 1) row 3']
    c, bad = check.replay([(a, record(2, (0, 1, 1, 1, 1), 1, ['Down']), 'runs/X')])
    assert len(bad) == 1 and 'row 2' in bad[0]
    c, bad = check.replay([(a, record(2, ON, 1, ['Escape']), 'runs/X')])
    assert bad == ['runs/X step 2: the model leaves the box, the screen shows it']
    c, bad = check.replay([(a, record(2, ON, 1, ['Down'], box=False), 'runs/X')])
    assert bad == ['runs/X step 2: the screen is not the box and the model stays']


def test_a_burst_that_loses_one_key_is_counted_and_a_lost_two_is_refused():
    a = record(1, ON, 1, [])
    c, bad = check.replay([(a, record(2, ON, 4, ['Down'] * 4), 'runs/X')])
    assert bad == [] and nz(c) == {'steps of several keys that lose one key': 1}
    c, bad = check.replay([(a, record(2, ON, 3, ['Down'] * 4), 'runs/X')])
    assert len(bad) == 1
    c, bad = check.replay([(a, record(2, ON, 5, ['Down'] * 4), 'runs/X')])
    assert bad == [] and nz(c) == {'steps that move the row': 1, 'steps that stay in the box': 1}
    c, bad = check.replay([(a, record(2, ON, 2, ['Down']), 'runs/X')])
    assert bad == []
    c, bad = check.replay([(a, record(2, ON, 1, ['Down']), 'runs/X')])
    assert len(bad) == 1          # a single key is never lost


def test_a_burst_of_two_keys_may_lose_one():
    a = record(1, ON, 1, [])
    c, bad = check.replay([(a, record(2, ON, 2, ['Down', 'Down']), 'runs/X')])
    assert bad == [] and nz(c) == {'steps of several keys that lose one key': 1}


def test_leaving_by_escape_on_the_last_row_is_not_leaving_on_continue():
    p = record(1, ON, 6, [])
    c, bad = check.replay([(p, record(2, ON, 6, ['Escape'], box=False), 'runs/X')])
    assert bad == [] and nz(c) == {'steps that leave the box': 1}
    q = record(1, ON, 5, [])
    c, bad = check.replay([(q, record(2, ON, 5, ['Return', 'Escape'], box=False), 'runs/X')])
    assert bad == [] and nz(c) == {'steps that leave the box': 1}


def test_the_replay_skips_a_previous_screen_without_a_selected_row():
    p = record(1, ON, 1, [])
    p['highlighted'] = []
    c, bad = check.replay([(p, record(2, ON, 2, ['Down']), 'runs/X')])
    assert bad == [] and c == {'previous screens without a selected row': 1}


def test_the_box_opens_at_the_row_it_was_left_at():
    outside = record(1, ON, 1, [], box=False)
    first = record(2, ON, 1, ['Return'])
    down = record(3, ON, 3, ['Down', 'Down'])
    out = record(4, ON, 3, ['Escape'], box=False)
    again = record(5, ON, 3, ['Return'])
    pairs = [(outside, first, 'runs/X'), (first, down, 'runs/X'), (down, out, 'runs/X'), (out, again, 'runs/X')]
    c, bad = check.replay(pairs)
    assert bad == [] and c['entries'] == 2 and c['entries at the row the box was left at (the first at row 1)'] == 2
    wrong = record(5, ON, 1, ['Return'])
    c, bad = check.replay([(outside, first, 'runs/X'), (first, down, 'runs/X'), (down, out, 'runs/X'), (out, wrong, 'runs/X')])
    assert bad == ['runs/X step 5: the box opens at the row 1, the model 3']
    c, bad = check.replay([(outside, record(2, ON, 3, ['Return']), 'runs/X')])
    assert bad == ['runs/X step 2: the box opens at the row 3, the model 1']
    c, bad = check.replay([(outside, first, 'runs/X'), (outside, first, 'runs/Y')])
    assert bad == [] and c['entries'] == 2


def test_the_sessions_pairs_are_consecutive_steps(tmp_path, monkeypatch):
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    write_step(tmp_path / 'runs/S/step-0001.json', 1, text_of(ON))
    write_step(tmp_path / 'runs/S/step-0002.json', 2, text_of(ON), keys=['Down'])
    write_step(tmp_path / 'runs/S/step-0004.json', 4, 'x')
    write_step(tmp_path / 'runs/T/step-0001.json', 1, 'y')
    (tmp_path / 'runs/T/step-0002.json').write_text(json.dumps([1]))
    (tmp_path / 'runs/T/step-0003.json').write_text(json.dumps({'text': 'z'}))
    pairs = check.session_pairs()
    assert [(a['number'], b['number'], w) for a, b, w in pairs] == [(1, 2, 'runs/S')]


# ---------------------------------------------------------------- the corpus and the states

def test_the_corpus_counts_the_committed_screens_and_sessions():
    screens = check.corpus_screens()
    assert len(screens) == 10 and sum(n for _, n in screens.values()) == 28
    counts, bad = check.invariants(screens, check.session_pairs())
    assert bad == []
    assert counts['screens'] == 10 and counts['records'] == 28 and counts['distinct settings'] == 4
    assert counts['screens with a setting off'] == 7 and counts['screens with all settings on'] == 3
    assert counts['replay: steps that stay in the box'] == 16 and counts['replay: steps that leave the box'] == 10 and counts['replay: entries'] == 11
    assert counts['replay: steps of several keys that lose one key'] == 1 and counts['replay: steps that leave on Continue'] == 0


def test_the_invariants_refuse_a_screen_the_routine_does_not_draw():
    good = text_of(ON)
    bad_text = good.replace('Sacking', 'Sackin ')
    counts, bad = check.invariants({good: ['a', 1], bad_text: ['b', 1]}, [])
    assert counts == {} and len(bad) == 1 and bad[0][0] == 'b'
    counts, bad = check.invariants({good: ['a', 3], text_of((0, 1, 1, 1, 1)): ['b', 2]}, [])
    assert bad == [] and counts == {'distinct settings': 2, 'records': 5, 'screens': 2, 'screens with a setting off': 1, 'screens with all settings on': 1}
    counts, bad = check.invariants({text_of((0, 1, 1, 1, 1)): ['b', 2]}, [])
    assert bad == [] and counts['screens with all settings on'] == 0 and counts['screens with a setting off'] == 1
    a = record(1, ON, 1, [])
    counts, bad = check.invariants({good: ['a', 1]}, [(a, record(2, ON, 3, ['Down']), 'runs/X')])
    assert len(bad) == 1 and bad[0][0] == 'replay'


def blank_image():
    save = importlib.util.spec_from_file_location('save', ROOT / 'tools/data/save.py')
    mod = importlib.util.module_from_spec(save)
    save.loader.exec_module(mod)
    return bytearray(mod.SIZE)


def test_the_settings_are_the_five_bytes_of_the_week_state_record():
    img = blank_image()
    o = check.blocks()['[DS:D7D2]']
    for k, v in enumerate((0, 1, 0, 1, 1)):
        img[o + 0xF2 + k] = v
    img[o + 0xF1] = 1
    img[o + 0xF7] = 1
    assert check.settings_of(bytes(img)) == (0, 1, 0, 1, 1)


def test_the_state_counts_of_synthetic_saved_games(monkeypatch):
    good, other = blank_image(), blank_image()
    o = check.blocks()['[DS:D7D2]']
    for k in range(5):
        good[o + 0xF2 + k] = 1
        other[o + 0xF2 + k] = 1
    good[o + 0xF2] = 0
    sts = [('a', check.T225.Image(bytes(good)), 'x'), ('b', check.T225.Image(bytes(other)), 'y')]
    monkeypatch.setattr(check, 'states', lambda: sts)
    c, bad = check.state_counts()
    assert bad == [] and c['saved games'] == 2 and c['saved games with Watch match off'] == 1 and c['saved games with Watch match on'] == 1
    assert c['saved games with Sacking on'] == 2 and 'saved games with Sacking off' not in c
    other[o + 0xF4] = 2
    sts[1] = ('b', check.T225.Image(bytes(other)), 'y')
    c, bad = check.state_counts()
    assert bad == ['b: a setting byte above 1: (1, 1, 2, 1, 1)']
    monkeypatch.setattr(check, 'states', lambda: [])
    assert check.state_counts() == ({}, [])


def test_the_record_agrees_with_the_committed_screens():
    rec = json.loads(REC.read_text())
    counts, _ = check.invariants(check.corpus_screens(), check.session_pairs())
    assert rec['task'] == 'T232' and rec['counts'] == counts


@pytest.mark.skipif(not HAVE_SAVES, reason='the saved games are private (.cache)')
def test_the_record_agrees_with_the_saved_games():
    rec = json.loads(REC.read_text())
    state, bad = check.state_counts()
    assert bad == [] and rec['states'] == state
    assert state['saved games'] == 12 and state['saved games with Watch match off'] == 12 and state['saved games with Friendlies on'] == 12
