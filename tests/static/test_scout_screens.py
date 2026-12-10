"""T214 (F211): the scout's conditions screen, its cursor and keys, the result list, and the three gates before the bid screen."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t214_check", ROOT / "runs/T214/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
K0 = [0] * 37


def kf(*on):
    k = list(K0)
    for i in on:
        k[i] = 1
    return k


def test_the_cited_instructions_the_tables_and_the_texts_are_in_the_listing_and_the_dump():
    assert check.listing_errors() == [] and check.table_errors() == [] and check.text_errors() == []
    assert len(check.CITED) == 1084


def test_a_changed_cited_instruction_a_table_or_a_text_is_refused(monkeypatch):
    name, addr, text = check.CITED[200]
    monkeypatch.setattr(check, 'CITED', [(name, addr, text + ' ')])
    assert check.listing_errors() == [f'{name} {addr}: {text} ']
    monkeypatch.setitem(check.TABLE_SHAS, (0xA262, 16), '0' * 64)
    assert check.table_errors() == ['DS:A262']
    monkeypatch.setattr(check, 'TEXTS', [('seg_01EF_01.asm', '0D2F', " doesn't want to join")])
    assert check.text_errors() == ['seg_01EF_01.asm 0D2F']


def test_the_cursor_wraps_over_one_to_thirty_seven():
    assert check.wrap(1, -1, 1, 37) == 37 and check.wrap(37, 1, 1, 37) == 1 and check.wrap(5, 1, 1, 37) == 6 and check.wrap(5, -1, 1, 37) == 4
    assert check.wrap(36, 3, 1, 37) == 2 and check.wrap(2, -3, 1, 37) == 36


def test_the_keys_move_the_cursor():
    c = check.cursor_after
    assert c(29, check.LEFT) == 22 and c(22, check.RIGHT) == 29 and c(1, check.LEFT) == 30 and c(30, check.RIGHT) == 1
    assert c(1, check.UP) == 37 and c(37, check.DOWN) == 1 and c(29, check.DOWN) == 30 and c(29, check.UP) == 28
    assert c(12, check.HOME) == 1 and c(12, check.PGUP) == 1 and c(12, check.END) == 37 and c(12, check.PGDN) == 37
    assert c(12, check.ESC) == 12 and c(12, check.RET) == 12 and c(12, 0x20) == 12 and c(12, None) == 12


def test_the_graph_tables_are_what_the_cursor_reads(monkeypatch):
    monkeypatch.setattr(check, 'LEFT_T', check.RIGHT_T)
    monkeypatch.setattr(check, 'RIGHT_T', check.LEFT_T)
    assert check.cursor_after(29, check.LEFT) != 22 and check.graph_errors() != []


def test_return_flips_the_flag_under_the_cursor_only():
    cur, k, ev = check.cond_key(22, kf(21), check.RET)
    assert (cur, ev) == (22, None) and k == K0
    cur, k, ev = check.cond_key(3, K0, check.RET)
    assert k == kf(2) and ev is None
    cur, k, ev = check.cond_key(3, kf(2), check.RET)
    assert k == K0
    assert check.cond_key(3, kf(2), check.LEFT)[1] == kf(2) and check.cond_key(3, kf(2), 0x20)[1] == kf(2)


def test_escape_leaves_and_return_on_done_starts_the_search():
    assert check.cond_key(5, kf(1), check.ESC) == (5, kf(1), 'exit')
    cur, k, ev = check.cond_key(29, K0, check.RET)
    assert (cur, ev) == (29, 'search') and k[0x1C] == 1 and sum(k) == 1
    assert check.cond_key(29, K0, check.DOWN)[2] is None


def test_the_screen_opens_on_done_with_the_flag_cleared():
    assert check.fresh(kf(0x1C, 4)) == (29, kf(4))


@pytest.mark.parametrize('first', [0x1E, 0x20, 0x22, 0x24])
def test_a_pair_is_never_left_with_both_off(first):
    a, b = first, first + 1                                    # the cursor ids of the pair: soft, hard ...
    for before in ((1, 1), (1, 0), (0, 1)):
        for cur in (a, b):
            k = list(K0)
            k[a - 1], k[b - 1] = before
            _, k2, _ = check.cond_key(cur, k, check.RET)
            assert (k2[a - 1], k2[b - 1]) != (0, 0)
    k = kf(a - 1)                                              # (1, 0): the first flag toggled off forces the second on
    assert check.cond_key(a, k, check.RET)[1][a - 1:b] == [0, 1]
    k = kf(b - 1)                                              # (0, 1): the second toggled off forces the first on
    assert check.cond_key(b, k, check.RET)[1][a - 1:b] == [1, 0]
    k = kf(a - 1, b - 1)
    assert check.cond_key(a, k, check.RET)[1][a - 1:b] == [0, 1] and check.cond_key(b, k, check.RET)[1][a - 1:b] == [1, 0]


def test_other_cells_have_no_pair_rule():
    for cur in (1, 8, 9, 22, 23, 28):
        _, k, _ = check.cond_key(cur, kf(cur - 1), check.RET)
        assert k == K0                                          # a lone flag can be turned off: all positions off is allowed


def test_the_navigator_moves_a_row_and_scrolls_at_the_page_ends():
    n = check.navigate
    assert n(15, 20, 1, 1, check.DOWN) == (1, 2) and n(15, 20, 1, 15, check.DOWN) == (1, 15) and n(15, 20, 1, 1, check.UP) == (1, 1)
    assert n(45, 20, 1, 20, check.DOWN) == (2, 20) and n(45, 20, 2, 1, check.UP) == (1, 1) and n(45, 20, 26, 20, check.DOWN) == (26, 20)
    assert n(45, 20, 1, 5, check.PGDN) == (21, 5) and n(45, 20, 21, 5, check.PGDN) == (26, 5) and n(45, 20, 26, 5, check.PGDN) == (26, 20) and n(15, 20, 1, 3, check.PGDN) == (1, 15)
    assert n(45, 20, 26, 5, check.PGUP) == (6, 5) and n(45, 20, 6, 5, check.PGUP) == (1, 5) and n(45, 20, 1, 5, check.PGUP) == (1, 1)
    assert n(45, 20, 9, 7, check.HOME) == (1, 1) and n(45, 20, 1, 1, check.END) == (26, 20) and n(15, 20, 1, 1, check.END) == (1, 15) and n(45, 20, 1, 1, 0x20) == (1, 1)


def test_the_list_key_enters_the_bid_and_escape_goes_back():
    assert check.list_key(15, 1, 2, check.RET) == (1, 2, 'bid') and check.list_key(0, 1, 1, check.RET) == (1, 1, None)
    assert check.list_key(15, 1, 2, check.ESC) == (1, 2, 'back') and check.list_key(15, 1, 2, check.DOWN) == (1, 3, None)


def test_a_search_with_no_player_returns_to_the_conditions():
    s = check.Session(kf(4), 0)
    s.press(check.RET)
    s.press(check.RET)
    assert s.state == 'COND' and s.cursor == 29 and s.k[0x1C] == 0 and s.k[4] == 1


def test_the_session_walks_screens_and_a_purchase_rebuilds_the_list():
    s = check.Session(kf(4), 15, bought=True)
    for key in (check.RET, check.RET, check.DOWN, check.DOWN, check.RET):
        s.press(key)
    assert (s.state, s.selected()) == ('BID', 2)
    s.press(check.ESC)
    assert (s.state, s.top, s.row) == ('LIST', 1, 1)             # the walk is run again: 13BD sets the top and the row to 1
    s = check.Session(kf(4), 15)
    for key in (check.RET, check.RET, check.DOWN, check.RET, check.ESC):
        s.press(key)
    assert (s.state, s.row) == ('LIST', 2)
    s.press(check.ESC)
    assert s.state == 'COND' and s.cursor == 29


def test_the_session_of_t50_through_the_model():
    assert check.replay_session() == (16, [])


def test_a_changed_graph_or_pair_or_search_is_seen_by_the_session(monkeypatch):
    monkeypatch.setattr(check, 'LEFT_T', check.LEFT_T[:29] + [21] + check.LEFT_T[30:])
    assert check.replay_session()[1] != []


def test_each_cursor_cell_holds_its_label_and_the_flag_after_it():
    assert check.geometry_errors() == [] and len(check.LABELS) == 37
    text = json.loads((check.T50 / 'step-0048.json').read_text())['text']
    assert check.geometry_errors(text.replace('striker', 'strikes')) == ["id 22: 'strikes'"]


def test_a_moved_highlight_cell_is_seen(monkeypatch):
    monkeypatch.setitem(check.DS, 0x125 + 5, 12)
    assert check.geometry_errors() != []


def test_the_chairman_limit():
    e = check.enough_players
    assert e(22, 1) and not e(21, 1) and e(22, 0) and not e(21, 0)
    assert not e(22, 17) and e(23, 17) and e(30, 139) and not e(29, 139) and e(37, 255) and not e(36, 255)


def test_the_count_for_the_chairman_needs_age_over_seventeen_and_a_contract():
    assert check.counts_for_chairman([(17, 5), (18, 5), (18, 0), (30, 1), (40, 200)]) == 3


def test_a_club_below_its_minimum_refuses_and_a_human_club_never_does():
    r = check.refuses_to_sell
    assert r(False, 17, 1) == 1 and r(False, 18, 1) == 0 and r(False, 19, 1) == 0 and r(True, 5, 1) == 0
    assert r(False, 18, 0) == 1 and r(False, 19, 0) == 0 and r(False, 0, 7) == 0 and r(False, 0, 8) == 1 and r(False, 0, 9) == 1 and r(False, 1, 9) == 0
    assert check.MINIMUM[:7] == [19, 18, 17, 16, 15, 14, 18]


def test_the_gates_are_tried_in_order():
    b = check.bid_entry
    assert b(True, True, True) == 'full squad' and b(False, True, True) == 'chairman' and b(False, False, True) == 'wont join' and b(False, False, False) == 'bid'


def test_the_gates_on_the_supplied_save():
    if not SAVE.exists():
        pytest.skip('no saves under .cache (rule 14)')
    save, league = SAVE.read_bytes(), (ROOT / '.cache/One-Nil96/ENGL-95.DAT').read_bytes()
    for name, age, club in (('J Gould', 26, 'Coventry City'), ('D Holdsworth', 26, 'Wimbledon')):
        g = check.gate_state(save, check.find_player(save, league, name, age, club))
        assert g['outcome'] == 'bid' and (g['club_count'], g['minimum'], g['limit'], g['eligible']) == (18, 18, 30, 18)


def test_the_record_agrees_with_the_model():
    rec = json.loads((ROOT / 'runs/T214/screens-r0001.json').read_text())['counts']
    assert rec['screens_shown'] == 16 and rec['graph'] == {'left': check.LEFT_T, 'right': check.RIGHT_T}
    assert [r['clubs_below_minimum'] for r in rec['survey']] == [14, 15, 19, 26, 25, 29, 34, 36, 35, 32] and all(r['limit'] == 30 for r in rec['survey'])


def test_the_key_codes_are_the_listings():
    assert check.key_code_errors() == []
    assert (check.ESC, check.RET, check.UP, check.DOWN, check.LEFT, check.RIGHT, check.HOME, check.END, check.PGUP, check.PGDN, check.PAGE) == (1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 20)


def test_a_changed_key_code_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'LEFT', 8)
    assert check.key_code_errors() != []


def test_the_wrap_at_both_ends_of_the_range():
    assert check.wrap(36, 1, 1, 37) == 37 and check.wrap(2, -1, 1, 37) == 1 and check.wrap(37, -1, 1, 37) == 36 and check.wrap(1, 1, 1, 37) == 2


def test_a_pair_that_starts_with_both_off_ends_with_the_other_on():
    k = list(K0)
    assert check.cond_key(0x1E, k, check.RET)[1][0x1D:0x1F] == [1, 0]        # soft turned on: the first flag is on, no rule
    assert check.cond_key(0x1F, k, check.RET)[1][0x1D:0x1F] == [1, 1]        # hard turned on: the first flag is off, so it is forced on


def test_the_list_page_and_the_boundaries_of_the_pages():
    n = check.navigate
    assert check.list_key(45, 1, 20, check.DOWN) == (2, 20, None) and check.list_key(45, 1, 19, check.DOWN) == (1, 20, None)
    assert n(45, 20, 20, 5, check.PGUP) == (1, 5) and n(45, 20, 21, 5, check.PGUP) == (1, 5) and n(45, 20, 22, 5, check.PGUP) == (2, 5)
    assert n(41, 20, 1, 5, check.PGDN) == (21, 5) and n(40, 20, 1, 5, check.PGDN) == (21, 5) and n(39, 20, 1, 5, check.PGDN) == (20, 5)


def test_the_menu_opens_the_screen_on_return_only():
    s = check.Session(K0, 3)
    s.press(check.ESC)
    s.press(check.DOWN)
    assert s.state == 'MENU'
    s.press(check.RET)
    assert s.state == 'COND'


def test_the_chairman_limit_at_the_edges_of_the_divide():
    assert check.enough_players(22, 16) and not check.enough_players(22, 17) and check.enough_players(23, 17) and check.enough_players(22, 1)


def _image():
    img = bytearray(194426)
    g, club = check.T189.GAME, check.T189.CLUB
    img[g + 4] = 1
    img[check.R37] = 5
    rec = lambda c: club + 62 * (c - 1)

    def player(pid, age, contract, club_id):
        a, b = check.T189.P8 + 8 * pid, check.T197.P15 + 15 * pid
        img[a], img[a + 1], img[b + 0xC] = club_id, age, contract
    for slot, (pid, age) in enumerate(((10, 20), (11, 17), (12, 20))):
        player(pid, age, 5, 5)
    img[rec(5):rec(5) + 4] = (10).to_bytes(2, 'little') + (11).to_bytes(2, 'little')
    img[g + 0x28 + 0x30:g + 0x28 + 0x32] = (12).to_bytes(2, 'little')
    img[rec(5) + 0x30:rec(5) + 0x32] = (3).to_bytes(2, 'little')
    img[check.T189.OFF['[DS:DCC8]'] + 4 * 3 + 2] = 33
    player(20, 22, 5, 6)
    img[rec(6) + 0x32], img[rec(6) + 0x37] = 17, 1
    return img, g, rec


def test_the_gates_on_a_built_image():
    img, g, rec = _image()
    s = check.gate_state(bytes(img), 20)
    assert (s['eligible'], s['rating'], s['limit'], s['enough'], s['full'], s['refused'], s['outcome']) == (2, 33, 24, False, False, True, 'wont join')     # the manager's own list counts, age 17 does not
    for i in range(20):
        img[rec(5) + 2 * i:rec(5) + 2 * i + 2] = (30 + i).to_bytes(2, 'little')
        img[g + 0x28 + 0x30 + 2 * i:g + 0x28 + 0x30 + 2 * i + 2] = (60 + i).to_bytes(2, 'little')
    assert check.gate_state(bytes(img), 20)['outcome'] == 'full squad'


def test_the_screen_reopens_on_done_whatever_the_cursor_was():
    s = check.Session(kf(4), 3)
    s.press(check.RET)
    s.press(check.LEFT)
    s.press(check.DOWN)
    assert s.cursor not in (29,)
    s.press(check.ESC)
    s.press(check.RET)
    assert (s.state, s.cursor, s.k) == ('COND', 29, kf(4))
