"""T238 (F235): the number-of-players prompt of a new game: the cited listing, the tables, the constants, the chooser's keys and wrap, the box's drawing, the committed box screens, the count the box stores and the saved games."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t238_check", ROOT / "runs/T238/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T238/screen-r0001.json'
HAVE_SAVES = bool(check.T234.states())
LEFT, RIGHT, UP, DOWN, HOME, END, PGUP, PGDN, RETURN, ESCAPE = 7, 8, 5, 6, 9, 0xA, 0xB, 0xC, 2, 1


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 403


def test_a_changed_cited_text_is_refused(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    assert check.listing_errors() == [f'{f} {a}: {t} x']
    monkeypatch.setattr(check, 'CITED', [(f, '0000', t)])
    assert len(check.listing_errors()) == 1


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert sorted(check.TABLE_SHAS) == [(0xF04, 12), (0x6AE8, 297), (0x7B96, 231)]
    base = dict(check.DS)
    for (a, n) in check.TABLE_SHAS:
        for off in (0, n - 1):
            patched = dict(base)
            patched[a + off] ^= 1
            monkeypatch.setattr(check, 'DS', patched)
            assert check.table_errors() == [f'DS:{a:X}']


def test_the_constants():
    assert (check.SCREEN_ROWS, check.SCREEN_COLS, check.CHOICES, check.FIRST_SEL) == (25, 80, 2, 1)
    assert (check.BAR_ROW, check.BAR_WIDTH, check.BAR_COLS, check.TEXT_ROW, check.TEXT_COL) == (20, 7, (33, 41), 23, 35)
    assert (check.TEXT_ATTR, check.BAR_ATTR) == (5, 0x70)
    assert (check.LEFT, check.RIGHT, check.UP, check.DOWN, check.HOME, check.END, check.PGUP, check.PGDN, check.RETURN, check.ESCAPE) == (7, 8, 5, 6, 9, 10, 11, 12, 2, 1)
    assert check.LABELS == ('ONE', 'TWO')
    assert (check.COUNT_AT, check.OFF['[DS:D7D2]']) == (3, check.T216.T189.OFF['[DS:D7D2]'])
    assert check.MENU_ON.search('║ NEXT PLAYER ║').group(1) == 'NEXT PLAYER'
    assert check.MENU_ON.search('║ PLAY NEXT GAME ║').group(1) == 'PLAY NEXT GAME'
    assert not check.MENU_ON.search('NEXT PLAYER')


# ---------------------------------------------------------------- the chooser

def test_the_wrap():
    assert [check.step(v, d) for v, d in ((1, 1), (2, 1), (1, -1), (2, -1))] == [2, 1, 2, 1]
    assert [check.step(v, 1, 1, 5) for v in range(1, 6)] == [2, 3, 4, 5, 1]
    assert [check.step(v, -1, 1, 5) for v in range(1, 6)] == [5, 1, 2, 3, 4]
    assert check.step(7, 1, 5, 9) == 8 and check.step(9, 1, 5, 9) == 5 and check.step(5, -1, 5, 9) == 9


def test_the_cursor_keys_wrap():
    for code, start, want in ((LEFT, 1, 2), (LEFT, 2, 1), (UP, 1, 2), (UP, 2, 1), (RIGHT, 1, 2), (RIGHT, 2, 1), (DOWN, 1, 2), (DOWN, 2, 1)):
        box = check.Players(start)
        assert box.press(code) is None and box.sel == want, (code, start)


def test_the_other_keys_choose_the_ends():
    for code, want in ((HOME, 1), (PGUP, 1), (END, 2), (PGDN, 2)):
        for start in (1, 2):
            box = check.Players(start)
            assert box.press(code) is None and box.sel == want, (code, start)


def test_return_ends_with_the_choice_and_escape_leaves():
    for start in (1, 2):
        box = check.Players(start)
        assert box.press(RETURN) == 'store' and box.sel == start
        assert box.press(ESCAPE) == 'exit' and box.sel == start


def test_the_other_keys_draw_the_box_again():
    for code in (0, 3, 4, 13, 14, 15, 0xC9, 0xFF, 0x20, 0x41):
        for start in (1, 2):
            box = check.Players(start)
            assert box.press(code) is None and box.sel == start, code


def test_the_box_opens_at_the_first_choice():
    assert check.Players().sel == 1
    assert check.Players().index() == 0 and check.Players(2).index() == 1


def test_the_keys_in_sequence():
    box = check.Players()
    assert [box.press(c) for c in (RIGHT, RIGHT, LEFT, END, HOME)] == [None] * 5 and box.sel == 1
    assert check.apply_keys(check.Players(), ['Right', 'Return']) == 'store'
    box = check.Players()
    assert check.apply_keys(box, ['Right', 'Return', 'Left']) == 'store' and box.sel == 2        # the keys after the end are not applied
    box = check.Players()
    assert check.apply_keys(box, ['Right', 'Left']) is None and box.sel == 1
    assert check.apply_keys(check.Players(), ['Escape', 'Return']) == 'exit'
    assert check.apply_keys(check.Players(), []) is None


# ---------------------------------------------------------------- the drawing

def test_the_screen_of_one_player():
    rows = check.screen(check.Players())
    assert len(rows) == 25
    assert rows[15] == '                      ┌──────────────────────────────────┐'
    assert rows[17] == '                      │▓PLEASE SELECT NUMBER OF PLAYERS▓▓│'
    assert rows[19] == '                      │▓▓▓▓▓▓▓▓╔═══════╤═══════╗▓▓▓▓▓▓▓▓▓│'
    assert rows[20] == '                      │▓▓▓▓▓▓▓▓║   ONE │ TWO   ║▓▓▓▓▓▓▓▓▓│'
    assert rows[21] == '                      │▓▓▓▓▓▓▓▓╚═══════╧═══════╝▓▓▓▓▓▓▓▓▓│'
    assert rows[22] == '                      │                                  │'
    assert rows[23] == '                      └─←↑↓→-move──ONE    player game────┘'
    assert rows[24] == ''
    assert rows[11] == '                    Advanced management for football addicts'
    assert rows[4].startswith('                       ▐▀▀▌')
    assert rows[12:15] == ['', '', '']


def test_the_screen_of_two_players_differs_only_in_the_text():
    one, two = check.screen(check.Players(1)), check.screen(check.Players(2))
    assert [i for i in range(25) if one[i] != two[i]] == [23]
    assert two[23] == '                      └─←↑↓→-move──TWO    player game────┘'


def test_the_bar():
    assert check.highlighted(check.Players(1)) == [[20, 'ONE']]
    assert check.highlighted(check.Players(2)) == [[20, 'TWO']]


def test_the_bar_cells_are_seven_wide_from_the_column(monkeypatch):
    monkeypatch.setattr(check, 'BAR_COLS', (32, 41))
    assert check.highlighted(check.Players(1)) == [[20, '║   ONE']]
    assert check.highlighted(check.Players(2)) == [[20, 'TWO']]
    monkeypatch.setattr(check, 'BAR_COLS', (33, 42))
    assert check.highlighted(check.Players(1)) == [[20, 'ONE']]
    assert check.highlighted(check.Players(2)) == [[20, 'TWO   ║']]
    monkeypatch.setattr(check, 'BAR_COLS', (33, 40))
    assert check.highlighted(check.Players(2)) == [[20, '│ TWO']]
    monkeypatch.setattr(check, 'BAR_COLS', (33, 41))
    monkeypatch.setattr(check, 'BAR_WIDTH', 6)
    assert check.highlighted(check.Players(2)) == [[20, 'TWO']]
    monkeypatch.setattr(check, 'BAR_WIDTH', 8)
    assert check.highlighted(check.Players(2)) == [[20, 'TWO   ║']]
    monkeypatch.setattr(check, 'BAR_ROW', 19)
    assert check.highlighted(check.Players(1))[0][0] == 19


def test_the_box_screen_is_recognised():
    rows = check.screen(check.Players())
    assert check.is_box(rows)
    assert not check.is_box(rows[:24])
    assert not check.is_box([r.replace('SELECT', 'SELEC ') for r in rows])
    assert not check.is_box([''] * 25)


# ---------------------------------------------------------------- the committed sessions

def sessions():
    return check.T236.sessions()


def find_session(task, number):
    for folder, steps in sessions():
        if folder.endswith(f'{task}/session-r{number:04d}'):
            return folder, steps


def with_text(sess, index, fn):
    folder, steps = sess
    steps = copy.deepcopy(steps)
    path, st = steps[index]
    st['text'] = fn(st['text'])
    return [(folder, steps)]


def with_keys(sess, index, keys_):
    folder, steps = sess
    steps = copy.deepcopy(steps)
    steps[index][1]['keys'] = keys_
    return [(folder, steps)]


def with_step(sess, index, **fields):
    folder, steps = sess
    steps = copy.deepcopy(steps)
    steps[index][1].update(fields)
    return [(folder, steps)]


def box_index(sess, n=0):
    return [i for i, (p, st) in enumerate(sess[1]) if check.is_box(st['text'].split('\n'))][n]


COUNTS = {'bars right': 8, 'box screens': 8, 'boxes': 7, 'chosen ONE': 6, 'chosen TWO': 1, 'menus not shown': 1, 'menus of the choice': 6, 'prompts not shown': 1, 'prompts of the choice': 6, 'screens drawn': 8}


def test_the_committed_boxes_are_the_models_drawings():
    counts, bad = check.invariants(sessions())
    assert bad == []
    assert counts == COUNTS


def test_the_two_player_session():
    sess = find_session('T44', 1)
    i = box_index(sess)
    assert sess[1][i + 1][1]['keys'] == ['Right', 'Return']
    counts, bad = check.invariants([sess])
    assert bad == [] and counts['chosen TWO'] == 1 and counts['prompts of the choice'] == 1 and counts['menus of the choice'] == 1
    for keys_ in (['Return'], ['Right', 'Right', 'Return'], ['Right', 'Left', 'Return'], ['Left', 'Right', 'Return'], ['End', 'Return'], ['Home', 'Return']):
        counts, bad = check.invariants(with_keys(sess, i + 1, keys_))
        assert bool(bad) == (keys_ in (['Return'], ['Right', 'Right', 'Return'], ['Right', 'Left', 'Return'], ['Left', 'Right', 'Return'], ['Home', 'Return'])), keys_
    assert check.invariants(with_keys(sess, i + 1, ['Up', 'Return']))[1] == []
    assert check.invariants(with_keys(sess, i + 1, ['Down', 'Return']))[1] == []
    assert check.invariants(with_keys(sess, i + 1, ['Next', 'Return']))[1] == []
    assert check.invariants(with_keys(sess, i + 1, ['Prior', 'Return']))[1]
    assert check.invariants(with_keys(sess, i + 1, ['Right']))[1]
    assert check.invariants(with_keys(sess, i + 1, ['Escape']))[1]
    assert check.invariants(with_keys(sess, i + 1, ['Right', 'Escape', 'Return']))[1]


def test_the_one_player_sessions_refuse_two():
    sess = find_session('T44', 2)
    i = box_index(sess)
    assert sess[1][i + 1][1]['keys'] == ['Return']
    assert check.invariants([sess])[1] == []
    assert check.invariants(with_keys(sess, i + 1, ['Right', 'Return']))[1]
    assert check.invariants(with_keys(sess, i + 1, ['End', 'Return']))[1]
    assert check.invariants(with_keys(sess, i + 1, ['Right', 'Left', 'Return']))[1] == []
    assert check.invariants(with_keys(sess, i + 1, ['Right', 'Right', 'Return']))[1] == []
    assert check.invariants(with_keys(sess, i + 1, ['Left', 'Left', 'Return']))[1] == []
    assert check.invariants(with_keys(sess, i + 1, ['Left', 'Return']))[1]


def test_the_session_with_the_two_screens():
    sess = find_session('T42', 2)
    i = box_index(sess)
    assert [sess[1][i + k][1]['keys'] for k in (1, 2)] == [['Right'], ['Left', 'Return']]
    counts, bad = check.invariants([sess])
    assert bad == [] and counts['box screens'] == 2 and counts['screens drawn'] == 2 and counts['bars right'] == 2 and counts['chosen ONE'] == 1
    assert counts['prompts not shown'] == 1 and counts['menus not shown'] == 1
    for keys_ in (['Left'], ['Up'], ['Down'], ['End'], ['Home']):
        changed = with_keys(sess, i + 1, keys_)
        assert bool(check.invariants(changed)[1]) == (keys_ == ['Home']), keys_       # Left, Up and Down also wrap to TWO
    assert check.invariants(with_keys(sess, i + 2, ['Return']))[1] == []       # TWO chosen, and the session shows no manager prompt
    assert check.invariants(with_keys(sess, i + 2, ['Left']))[1]
    assert check.invariants(with_keys(sess, i + 2, ['Right', 'Return']))[1] == []


def test_a_changed_box_screen_is_refused():
    sess = find_session('T44', 2)
    i = box_index(sess)
    # a box whose title is changed is not recognised as the box: the counts of the record then differ
    changed = with_text(sess, i, lambda t: t.replace('PLEASE SELECT NUMBER OF PLAYERS', 'PLEASE SELECT NUMBER OF PLAYER '))
    assert check.invariants(changed)[0] != COUNTS
    for old, new in (('ONE │ TWO', 'ONE │ TWO '.replace('│', '┼')), ('ONE    player game', 'TWO    player game'),
                     ('╔═══════╤═══════╗', '╔═══════╦═══════╗'), ('▓PLEASE', ' PLEASE')):
        changed = with_text(sess, i, lambda t, old=old, new=new: t.replace(old, new))
        assert check.invariants(changed)[1], old
    changed = with_text(sess, i, lambda t: t.replace('Advanced management for football addicts', 'Advanced management for football addict '))
    assert check.invariants(changed)[1]


def test_a_changed_bar_is_refused():
    sess = find_session('T44', 2)
    i = box_index(sess)
    assert sess[1][i][1]['highlighted'] == [[20, 'ONE']]
    for hl in ([[20, 'TWO']], [[19, 'ONE']], [[21, 'ONE']], [], [[20, 'ONE'], [20, 'TWO']], [[20, 'ON']], [[20, ' ONE']]):
        assert check.invariants(with_step(sess, i, highlighted=hl))[1], hl
    assert check.invariants(with_step(sess, i, highlighted=[[20, 'ONE']]))[1] == []


def test_the_count_must_be_the_number_of_manager_prompts():
    sess = find_session('T44', 1)
    folder, steps = sess
    prompts = [k for k, (p, st) in enumerate(steps) if check.T236.prompt_of(st['text'].split('\n')) == 'manager']
    assert len(prompts) >= 2
    drop = [(p, st) for k, (p, st) in enumerate(steps) if k < prompts[-1] - 0 or k > prompts[-1] + 2]
    counts, bad = check.invariants([(folder, drop)])
    assert bad or counts.get('prompts of the choice', 0) == 0


def test_the_first_menu_must_say_next_player_for_two():
    sess = find_session('T44', 1)
    first = min(i for i, (p, st) in enumerate(sess[1]) if 'NEXT PLAYER' in st['text'])
    changed = with_text(sess, first, lambda t: t.replace('║ NEXT PLAYER', '║ PLAY NEXT GAME'.ljust(len('║ NEXT PLAYER'))[:len('║ NEXT PLAYER')]))
    assert check.invariants(changed)[1]
    sess = find_session('T44', 2)
    first = min(i for i, (p, st) in enumerate(sess[1]) if 'PLAY NEXT GAME' in st['text'])
    changed = with_text(sess, first, lambda t: t.replace('║ PLAY NEXT GAME', '║ NEXT PLAYER    '))
    assert check.invariants(changed)[1]


def test_a_box_that_never_ends_is_refused():
    sess = find_session('T44', 2)
    i = box_index(sess)
    assert check.invariants(with_keys(sess, i + 1, []))[1]
    assert check.invariants(with_keys(sess, i + 1, ['Right']))[1]


def test_a_box_that_ends_early_is_refused():
    sess = find_session('T42', 2)
    i = box_index(sess)
    changed = with_keys(sess, i + 1, ['Return'])
    assert check.invariants(changed)[1]


# ---------------------------------------------------------------- the saved games

def test_the_saved_games_hold_a_count_the_box_can_store():
    if not HAVE_SAVES:
        assert check.saved_counts() == ({}, [])
        return
    counts, bad = check.saved_counts()
    assert bad == [] and counts == {'saved games': 12, 'saved games of 1 player': 12}


def fake_states(counts):
    from types import SimpleNamespace
    out = []
    for k, n in enumerate(counts):
        img = bytearray(check.OFF['[DS:D7D2]'] + 20)
        img[check.OFF['[DS:D7D2]'] + 3] = n
        img[check.OFF['[DS:D7D2]'] + 2] = 7
        img[check.OFF['[DS:D7D2]'] + 4] = 9
        out.append((f's{k}', SimpleNamespace(img=bytes(img)), 'sha'))
    return out


def test_the_saved_games_are_counted_by_the_byte_at_plus_three(monkeypatch):
    monkeypatch.setattr(check.T234, 'states', lambda: fake_states([1, 1, 2, 1]))
    assert check.saved_counts() == ({'saved games': 4, 'saved games of 1 player': 3, 'saved games of 2 players': 1}, [])
    for n in (0, 3, 4, 255):
        monkeypatch.setattr(check.T234, 'states', lambda n=n: fake_states([1, n]))
        counts, bad = check.saved_counts()
        assert bad == [('s1', n)]
    monkeypatch.setattr(check.T234, 'states', lambda: [])
    assert check.saved_counts() == ({}, [])


# ---------------------------------------------------------------- the record and the command

@pytest.mark.skipif(not REC.exists(), reason='the record is not committed')
def test_the_record_holds_the_counts():
    rec = json.loads(REC.read_text())
    assert rec['task'] == 'T238'
    assert rec['counts'] == COUNTS
    assert rec['saved'] == {'saved games': 12, 'saved games of 1 player': 12}


def run_main(monkeypatch, capsys, *args):
    monkeypatch.setattr(sys, 'argv', ['check.py', *args])
    try:
        check.main()
    except SystemExit as e:
        return e.code, capsys.readouterr().out
    return None, capsys.readouterr().out


def test_the_check_command_prints_the_counts(monkeypatch, capsys):
    code, out = run_main(monkeypatch, capsys, '--check')
    assert code is None
    assert 'T238 listing ok: 403 cited instructions, the 3 tables' in out
    assert "'box screens': 8" in out


def test_a_record_is_never_overwritten(monkeypatch, capsys):
    code, _ = run_main(monkeypatch, capsys, '--record')
    assert code is not None and ('exists' in str(code) or 'needs' in str(code))


def test_the_check_command_refuses_a_changed_cited_text(monkeypatch, capsys):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + 'x')])
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'T238 FAILED (listing or tables)' in str(code)


def test_the_check_command_refuses_a_contradicting_screen(monkeypatch, capsys):
    sess = find_session('T44', 2)
    i = box_index(sess)
    changed = with_text(sess, i, lambda t: t.replace('ONE    player', 'TWO    player'))
    monkeypatch.setattr(check.T236, 'sessions', lambda: changed)
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'T238 FAILED: the committed screens contradict the rules' in str(code)


def test_the_check_command_refuses_a_saved_game_with_another_count(monkeypatch, capsys):
    monkeypatch.setattr(check.T234, 'states', lambda: fake_states([1, 5]))
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'T238 FAILED: the saved games hold a count' in str(code)
