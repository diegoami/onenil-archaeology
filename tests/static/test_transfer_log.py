"""T212 (F209): the human manager's transfer log 1B55:6350 with the screen 0006:0C1E, and the squad bookkeeping of a purchase and a sale."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t212_check", ROOT / "runs/T212/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

E = dict(cls=67, pid=2590, flag=1, other=35, age=21, position=12, w0=32, w2=12, season=1, week=6, amount=715000)


def entry(**kw):
    d = dict(E, **kw)
    return check.make_entry(d['cls'], d['pid'], d['flag'], d['other'], d['age'], d['position'], d['w0'], d['w2'], d['season'], d['week'], d['amount'])


def test_the_cited_instructions_and_the_texts_are_in_the_listing_and_the_dump():
    assert check.listing_errors() == [] and check.text_errors() == []
    assert len(check.CITED) == 924


def test_a_changed_cited_instruction_is_refused(monkeypatch):
    name, addr, text = check.CITED[30]
    monkeypatch.setattr(check, 'CITED', [(name, addr, text + ' ')])
    assert check.listing_errors() == [f'{name} {addr}: {text} ']


def test_a_changed_text_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'TEXTS', {0x04: b'\x06bought\x04sol1'})
    assert check.text_errors() == ['DS:4']


def test_the_flag_is_one_when_the_manager_is_the_seller():
    assert check.entry_flag(130, 130) == 1 and check.entry_flag(130, 35) == 0 and check.entry_flag(0, 0) == 1
    assert check.words_of(1) == ('sold', 'to') and check.words_of(0) == ('bought', 'from')


def test_the_entry_layout_round_trips():
    e = entry()
    assert len(e) == 18 and e[0] == 67 and e[1:3] == (2590).to_bytes(2, 'little') and e[3] == 1 and e[4] == 35 and e[5] == 21 and e[6] == 12
    assert e[7:11] == (715000).to_bytes(4, 'little') and e[0xB:0xD] == bytes([32, 0]) and e[0xD:0xF] == bytes([12, 0]) and e[0xF:0x11] == bytes([1, 0]) and e[0x11] == 6
    assert check.decode_entry(e) == E
    assert check.decode_entry(entry(amount=0x1_0000_0001))['amount'] == 1                            # a long: the high word is kept to 32 bits


@pytest.mark.parametrize('field,shifted', [('pid', dict(pid=2591)), ('flag', dict(flag=0)), ('other', dict(other=36)), ('age', dict(age=22)),
                                           ('position', dict(position=3)), ('w0', dict(w0=33)), ('w2', dict(w2=13)), ('season', dict(season=2)), ('week', dict(week=7))])
def test_every_field_sits_at_its_own_offset(field, shifted):
    a, b = entry(), entry(**shifted)
    assert sum(x != y for x, y in zip(a, b)) >= 1
    assert check.decode_entry(b)[field] == shifted[field]


def test_a_push_puts_the_newest_entry_first_and_leaves_entry_zero():
    block = bytes(check.BLOCK)
    header = bytes(range(1, 19))
    block = header + block[18:]
    first, second, third = entry(pid=1, week=1), entry(pid=2, week=2), entry(pid=3, week=3)
    for e in (first, second, third):
        block = check.push_entry(block, e)
    ents = check.entries_of(block)
    assert len(block) == check.BLOCK and ents[0] == header and ents[1:4] == [third, second, first]
    assert check.last_used(block) == 3


def test_the_oldest_entry_falls_out_and_the_last_entry_is_never_written():
    block = bytes(check.BLOCK)
    for k in range(1, 700):
        block = check.push_entry(block, entry(pid=k, week=(k % 200) + 1))
    ents = check.entries_of(block)
    assert len(ents) == 501 and ents[0] == bytes(18) and ents[500] == bytes(18)
    assert [check.decode_entry(ents[i])['pid'] for i in (1, 2, 499)] == [699, 698, 201]
    assert check.last_used(block) == 499


def test_a_changed_shift_length_changes_the_log():
    block = bytes(check.BLOCK)
    for k in range(1, 4):
        block = check.push_entry(block, entry(pid=k))
    short = bytes(check.BLOCK)
    for k in range(1, 4):
        short = check.push_entry(short, entry(pid=k), shift=0)
    assert block != short and check.last_used(short) == 1
    full = bytes(check.BLOCK)
    for k in range(1, 700):
        full = check.push_entry(full, entry(pid=k))
    over = bytes(check.BLOCK)
    for k in range(1, 700):
        over = check.push_entry(over, entry(pid=k), shift=check.SHIFT + 18)
    assert check.last_used(full) == 499 and check.last_used(over) == 500


def test_an_entry_is_used_when_its_season_word_is_not_zero_and_shown_above_age_fourteen():
    assert check.is_used(entry()) and not check.is_used(bytes(18)) and not check.is_used(entry(season=0))
    assert check.is_shown(entry(age=15)) and not check.is_shown(entry(age=14)) and not check.is_shown(entry(age=0)) and check.is_shown(entry(age=255))


def test_the_first_free_slot_and_the_slot_of_an_id():
    squad = [0] * 20
    assert check.first_free(squad) == 1 and check.slot_of(squad, 5) == 0
    squad[0], squad[1], squad[4] = 7, 9, 5
    assert check.first_free(squad) == 3 and check.slot_of(squad, 5) == 5 and check.slot_of(squad, 9) == 2
    full = list(range(1, 21))
    assert check.first_free(full) == 0 and check.slot_of(full, 20) == 20 and check.slot_of(full, 21) == 0
    assert check.slot_of([3, 3] + [0] * 18, 3) == 1                                             # the first


def test_the_squad_is_full_only_when_both_lists_are_full():
    full, empty = list(range(1, 21)), [0] * 20
    assert not check.squad_is_full(full, empty) and not check.squad_is_full(empty, full) and check.squad_is_full(full, full) and not check.squad_is_full(empty, empty)
    almost = list(range(1, 20)) + [0]
    assert not check.squad_is_full(full, almost) and check.squad_is_full(full, list(range(1, 21)))


def test_a_purchase_goes_to_the_club_list_then_to_the_managers_own_list():
    club = [11, 12, 0, 14] + [0] * 16
    c, o, where, slot = check.place_arrival(club, [0] * 20, 99)
    assert (where, slot, c[2], o) == ('club', 3, 99, [0] * 20) and club[2] == 0                # the argument list is not changed
    full = list(range(1, 21))
    c, o, where, slot = check.place_arrival(full, [5, 0] + [0] * 18, 99)
    assert (where, slot, o[1], c) == ('overflow', 2, 99, full)
    c, o, where, slot = check.place_arrival(full, list(range(1, 21)), 99)
    assert (where, slot) == ('overflow', 0) and o == list(range(1, 21))                          # no free slot anywhere: the test 5CFB came first


def test_a_seller_is_taken_from_the_club_list_else_from_the_other_list():
    club, other = [4, 8, 15] + [0] * 17, [16, 23, 42] + [0] * 17
    c, o, where, delta = check.remove_seller(club, other, 8)
    assert (c[:3], o[:3], where, delta) == ([4, 0, 15], [16, 23, 42], 'club', -1)
    c, o, where, delta = check.remove_seller(club, other, 23)
    assert (c[:3], o[:3], where, delta) == ([4, 8, 15], [16, 0, 42], 'other', -1)
    c, o, where, delta = check.remove_seller(club, other, 77)
    assert (c, o, where, delta) == (club, other, 'stray', -1)                                    # not found: the count still falls (0B0E, 39D7)
    assert check.remove_seller([8] + [0] * 19, [8] + [0] * 19, 8)[:3] == ([0] * 20, [8] + [0] * 19, 'club')


def test_the_count_is_a_byte():
    assert check.count_after(18, -1) == 17 and check.count_after(0, -1) == 255 and check.count_after(255, 1) == 0


def test_the_ten_saves_when_present():
    path = check.T189.SAVES / 'post-league30/SAVE1.1-0'
    if not path.exists():
        pytest.skip('no saves under .cache (rule 14)')
    games = sorted(check.T189.games() + [('post-league30', path.read_bytes())], key=lambda t: t[1][check.GAME])
    sold = {v for v in check.T211.screen_survey(check.T205.screens())['sold'] if v}
    ls = check.log_survey(games, sold)
    assert (ls['saves'], ls['blocks_ok'], ls['persistent'], ls['fields_ok'], ls['record_ok'], ls['count_ok']) == (10, 10, 10, 10, 10, 10)
    assert ls['entries'] == [0, 0, 1, 1, 1, 1, 1, 2, 2, 3]
    assert [(d['pid'], d['amount'], d['week']) for d in ls['last']] == [(2594, 590000, 53), (2595, 765000, 33), (2590, 715000, 6)]
    assert check.replay_pairs(games) == 9 and check.replay_pairs(games, shift=0) < 9
    assert check.log_survey(games, sold, flag_of=lambda m, c: 1 - check.entry_flag(m, c))['fields_ok'] == 2
    assert check.log_survey(games, set())['fields_ok'] == 2                                      # the amounts are the printed values
