"""T188 (F186): the domestic cups of the kinds 3 and 4 (06E8:0AD1 with 0926, 0A44, 09AE and 1B55:1735), on synthetic games."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t188_check", ROOT / "runs/T188/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

HOME = 9
LIST = list(range(1, 177))


def country(c):
    return HOME if c <= 100 else 40


def blank():
    img = bytearray(check.RES + 176 * 58 + 64)
    img[check.HOME] = HOME
    img[check.LIST:check.LIST + 176] = bytes(LIST)
    return img


def put(img, kind, w, a, b, va, vb):
    for c, o, v in ((a, b, va), (b, a, vb)):
        x = check.FIX + (c - 1) * 174 + 3 * (w - 1)
        img[x:x + 3] = bytes((kind, o, v))


def play(img, c, w, gf, ga):
    img[check.RES + (c - 1) * 58 + w - 1] = gf | (ga << 4)


def draw(img, kind, w, clubs, single=False):
    for i in range(0, len(clubs), 2):
        if single:
            put(img, kind, w, clubs[i], clubs[i + 1], 0x12, 0x12)
        else:
            put(img, kind, w, clubs[i], clubs[i + 1], 0x11, 0x10)


def first_round(kind):
    return LIST[16:80] if kind == 3 else [c for c in LIST if country(c) == HOME][:64]


def full(kind=3, rounds=2):
    img = blank()
    clubs = first_round(kind)
    for i in range(rounds):
        w = check.ROUNDS[kind][i]
        draw(img, kind, w, clubs, single=w > check.SINGLE[kind])
        if i < rounds - 1:
            nxt = []
            for j in range(0, len(clubs), 2):
                play(img, clubs[j], w, 1, 0)
                play(img, clubs[j + 1], w, 0, 1)
                nxt.append(clubs[j])
            clubs = nxt
    return img, clubs


def failures(img, kind=None):
    res = check.rules(bytes(img), LIST, country)
    return {k: v[1] for k, v in res.items() if v[1]}


def test_the_cited_instructions_and_tables_are_in_the_listing():
    assert check.listing_errors() == [] and check.table_errors() == []


def test_a_consistent_game_passes_for_both_cups():
    for kind in (3, 4):
        img, _ = full(kind, rounds=3)
        assert failures(img) == {}, kind


def test_round_one_of_kind_3_is_the_positions_17_to_80_and_of_kind_4_the_first_64_home_clubs():
    assert check.rules(bytes(full(3, 1)[0]), LIST, country)['R1 round 1'] == (1, [])
    img = blank()
    draw(img, 3, 8, LIST[17:81])                       # one position late
    assert failures(img)['R1 round 1']
    img = blank()
    draw(img, 4, 23, [c for c in LIST if country(c) == HOME][1:65])
    assert failures(img)['R1 round 1']
    img = blank()
    draw(img, 4, 23, LIST[:64])                        # clubs 1-64 are the first 64 home clubs
    assert not failures(img).get('R1 round 1')


def test_the_survivors_are_the_winners_by_goals_or_the_tie_break_flag():
    img, clubs = full(3, 2)
    assert failures(img) == {}
    c = clubs[0]
    play(img, c, 8, 0, 1)                              # the survivor now lost
    assert failures(img)['R2 survivors']
    play(img, c, 8, 2, 2)                              # a draw: needs the flag
    assert failures(img)['R2 survivors']
    x = check.FIX + (c - 1) * 174 + 3 * 7
    img[x + 2] = 0x80 | 0x01                           # high nibble 8: the tie-break flag
    assert not failures(img).get('R2 survivors')


def test_round_sizes_halve_and_rounds_are_contiguous():
    img, clubs = full(3, 2)
    x = check.FIX + (clubs[0] - 1) * 174 + 3 * (14 - 1)
    img[x:x + 3] = bytes((0, 0, 0))                    # a round-2 club leaves
    assert failures(img)['R3 rounds and sizes']
    img = blank()
    draw(img, 3, 14, LIST[16:80][::2][:32])            # round 2 without round 1
    assert failures(img)['R3 rounds and sizes']


def test_each_entry_has_a_mutual_opponent():
    img, clubs = full(3, 1)
    x = check.FIX + (clubs[0] - 1) * 174 + 3 * 7
    img[x + 1] = clubs[4]
    assert failures(img)['R4 pairs']


def test_the_venues_are_home_and_away_or_two_twos_in_the_single_matches():
    img, clubs = full(3, 1)
    x = check.FIX + (clubs[0] - 1) * 174 + 3 * 7
    img[x + 2] = 0x10                                  # both away
    assert failures(img)['R5 venues']
    img, _ = full(3, 5)                                # round 5 (week 31) is a single match
    assert failures(img) == {}
    w = 31
    c = next(iter(check.members(bytes(img), 3, w)))
    x = check.FIX + (c - 1) * 174 + 3 * (w - 1)
    img[x + 2] = 0x11                                  # a home/away venue in a single match
    assert failures(img)['R5 venues']
    img, _ = full(4, 4)                                # the kind 4 round 4 (week 41) still has two legs
    assert failures(img) == {}


def test_the_finalists_are_in_the_game_bytes():
    img, clubs = full(3, 6)
    for k, c in enumerate(sorted(check.members(bytes(img), 3, 37))):
        img[check.GAME + 0xF + k] = c
    assert not failures(img).get('R6 finals')
    img[check.GAME + 0xF] = 1
    assert failures(img)['R6 finals']
    img, clubs = full(4, 6)
    for k, c in enumerate(sorted(check.members(bytes(img), 4, 51))):
        img[check.GAME + 0x11 + k] = c
    assert not failures(img).get('R6 finals')


def test_the_round_tables_hold():
    ds = check.ds_bytes()
    for kind, ws in check.ROUNDS.items():
        assert all(ds[0x2FC + a] == b for a, b in zip(ws, ws[1:]))
        assert all(ds[0xA26A + w] == kind for w in ws)
    assert [ds[0x113C + i] for i in range(4)] == [1, 2, 0, 2]


def test_which_rounds_are_single_matches_is_fixed_by_the_week():
    # 3B99's x = 1 for kind 3 after week 0x19 (31, 37) and kind 4 after week 0x29 (46, 51): a venue byte 0x12 for both clubs
    for kind, ws, singles in ((3, check.ROUNDS[3], (31, 37)), (4, check.ROUNDS[4], (46, 51))):
        for i, w in enumerate(ws):
            img = blank()
            clubs = first_round(kind)[:64 >> i]
            draw(img, kind, w, clubs, single=w in singles)
            assert not failures(img).get('R5 venues'), (kind, w)
            img = blank()
            draw(img, kind, w, clubs, single=w not in singles)
            assert failures(img).get('R5 venues'), (kind, w)


def test_the_final_has_two_clubs_and_a_third_is_refused():
    img, clubs = full(3, 6)
    img[check.GAME + 0xF], img[check.GAME + 0x10] = sorted(check.members(bytes(img), 3, 37))
    assert failures(img) == {}
    x = check.FIX + (clubs[0] - 1) * 174 + 3 * (37 - 1)
    other = next(c for c in LIST[16:80] if c not in clubs)
    y = check.FIX + (other - 1) * 174 + 3 * (37 - 1)
    img[y:y + 3] = bytes((3, other ^ 1, 0x12))
    assert failures(img)['R3 rounds and sizes']


def test_the_venue_high_nibble_is_drawn_played_or_tie_break():
    img, clubs = full(3, 1)
    for hi, ok in ((1, True), (4, True), (8, True), (2, False), (0, False)):
        for c, low in ((clubs[0], 1), (clubs[1], 0)):
            x = check.FIX + (c - 1) * 174 + 3 * 7
            img[x + 2] = hi << 4 | low
        assert bool(failures(img).get('R5 venues')) is (not ok), hi
