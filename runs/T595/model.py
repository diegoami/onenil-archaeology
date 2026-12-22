"""T595: plain readings of `1998:1126` (with `1B99`, `10CA`, `0F06`), of `1B55:284E` (with `2735`, `2700`), of `72D6` and of `4A8F`."""
import struct

M32 = 0xFFFFFFFF


def signed8(v):
    return v - 0x100 if v & 0x80 else v


def signed16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def signed32(v):
    return int.from_bytes((v & M32).to_bytes(4, 'little'), 'little', signed=True)


def quotient(a, b):
    """the signed divide, truncating toward zero"""
    return int(a / b)


class World:
    """the data segment and the regions its pointers name, writable, with the calls to the stubbed routines"""

    def __init__(self, oracle, ds, ss, regions, answers):
        self.o = oracle
        self.ds, self.ss = bytearray(ds), ss
        self.r = {name: bytearray(data) for name, data in regions.items()}
        self.calls, self.answers = [], tuple(answers)

    def byte(self, region, at):
        return self.r[region][at & 0xFFFF]

    def word(self, region, at):
        return self.byte(region, at) | self.byte(region, at + 1) << 8

    def put(self, region, at, value):
        self.r[region][at & 0xFFFF] = value & 0xFF

    def put_long(self, region, at, value):
        struct.pack_into('<I', self.r[region], at, value & M32)

    def dword(self, at):
        return struct.unpack_from('<H', self.ds, at)[0]

    def random(self, n):
        """`232A:076D`: the seed `DS:DE84` points at steps; the answer is 1 .. n"""
        seed = (self.word('seed', 0) * 0x7ABD + 0x1B0F) & 0xFFFF
        struct.pack_into('<H', self.r['seed'], 0, seed)
        return ((seed * n) >> 16) + 1


def rec(club):
    """the club's 62-byte record"""
    return 62 * (club - 1) & 0xFFFF


def rank_265b(w, club):
    """`265B` less its constant 0xB1 + 0x10, which cancels in the only use here, a difference: -(rec[0x33] + the place), the place being
    the byte +36h, else byte 5 of the first player's 8-byte entry"""
    place = w.byte('clubs', rec(club) + 0x36)
    if not place:
        place = w.byte('p8', 8 * w.word('clubs', rec(club)) + 5)
    return -(w.byte('clubs', rec(club) + 0x33) + place)


def raise_4a8f(w, club, delta):
    """`4A8F(club, delta)`: the ratings of the first two staff entries of the club move by delta, within 1 .. 176"""
    for k in range(2):
        entry = w.word('clubs', rec(club) + 0x28 + 2 * k)
        if entry:
            at = 4 * entry + 2
            rating = max(1, min(0xB0, signed16(w.byte('staff', at) + delta)))
            w.put('staff', at, rating)


def boost_0dd5(w, pid):
    """`0DD5`: the pull back to the middle of byte +6 of the 15-byte row: +2 below 8, +1 below 16, -1 from 24"""
    value = signed8(w.byte('p15', 15 * pid + 6))
    if value < 8:
        return 2
    if value < 16:
        return 1
    return 0 if value < 24 else -1


def set_form(w, pid, value):
    """`0DAE`: byte +6 is the low byte of the value, read as signed and held within 1 .. 32"""
    w.put('p15', 15 * pid + 6, max(1, min(0x20, signed8(value & 0xFF))))


def rated_player_0f7e(w, pid, slot):
    """`0F7E`: a squad player's byte +6 after a match, by the number the match kept for his slot"""
    if not pid:
        return
    if slot >= 12 and not w.byte('p15', 15 * pid + 0x0B) >> 2 & 1:
        return
    club = w.byte('p8', 8 * pid)
    if not w.byte('p8', 8 * pid + 7) and not w.ds[0xD0C4 + (club == w.dword(0xD6E4))]:
        step = 3                                            # a goalkeeper on the side the byte leaves unrated: the top step
    else:
        score = signed16(w.dword(0xD146 + 0x28 * (club == w.dword(0xD6E6)) + 2 * slot) - 0x37)
        if score > 5000:
            score = signed16(score - 10000)
        step = sum(score >= bound for bound in (-50, 0, 20, 40, 80, 150, 300)) - 4
    set_form(w, pid, signed8(w.byte('p15', 15 * pid + 6)) + step + boost_0dd5(w, pid))


def drawn_player_0e25(w, pid, move):
    """`0E25`: in a match that does not rate the players, byte +6 moves by draws in the direction of the staff's move"""
    boost = boost_0dd5(w, pid)
    spread = (abs(move) + 2) & 0xFFFF
    value = signed8(w.byte('p15', 15 * pid + 6))
    small = w.random(2)
    if move >= 0:                                           # with no move both draws are of 1 .. 2
        value += w.random(spread) - small
    else:
        value += small - w.random(spread)
    set_form(w, pid, value + boost)


def result_1126(w, home, away):
    """`1126(home, away)`: the staff ratings of both clubs move by the difference of their ranks and the goals, and the players' form follows"""
    home_goals, away_goals = w.ds[0xD086], w.ds[0xD087]
    lead = home_goals - away_goals
    won, lost = max(lead, 0), min(lead, 0)
    worth_home, worth_away = rank_265b(w, home), rank_265b(w, away)
    home_move = quotient(signed16(worth_away - worth_home), 32) + won + 2 * lost
    away_move = quotient(signed16(worth_home - worth_away), 32) - 2 * lost - won
    home_move, away_move = signed16(home_move), signed16(away_move)
    if w.ds[0xD6DD]:
        raise_4a8f(w, home, home_move)
        raise_4a8f(w, away, away_move)
    rated = (w.byte('clubs', rec(home) + 0x3A) or w.byte('clubs', rec(away) + 0x3A)) and not w.ds[0xD075]
    if rated:
        for slot in range(1, 21):
            rated_player_0f7e(w, w.word('clubs', rec(home) + 2 * slot - 2), slot)
            rated_player_0f7e(w, w.word('clubs', rec(away) + 2 * slot - 2), slot)
    else:
        for slot in range(1, 12):
            drawn_player_0e25(w, w.word('clubs', rec(home) + 2 * slot - 2), home_move)
            drawn_player_0e25(w, w.word('clubs', rec(away) + 2 * slot - 2), away_move)


def calendar(w, club):
    """the three bytes of the club's week in the schedule, as an offset"""
    return (0xAE * club + 3 * w.byte('game', 0) - 0xB1) & 0xFFFF


def capacity_2700(w, club):
    """`2700`: a thousand times the byte `DS:D9E5 + club`"""
    return w.ds[0xD9E5 + club] * 1000


def support_2735(w, club):
    """`2735`: the spectators a club brings"""
    at = calendar(w, club)
    size = w.ds[0xD935 + club]
    factor = 8 if not w.ds[0xD6DD] else 12 if not w.byte('schedule', at) else 15
    extra = w.random(999)
    cell = 12 * (w.byte('schedule', at + 2) & 0x0F != 0) + min(11, size // 18)
    crowd = w.ds[0x1022 + cell] * size * factor
    crowd = quotient(signed32(crowd * (31 - w.byte('clubs', rec(club) + 0x36))), 30)
    return (crowd + extra) & M32


def gate_284e(w):
    """`284E`: the attendance of the match of `DS:D6E4` and `D6E6`, the receipts of a human club and the log of its week"""
    first, second = w.dword(0xD6E4), w.dword(0xD6E6)
    at = calendar(w, second)
    crowd = (support_2735(w, first) + support_2735(w, second)) & M32
    if w.byte('schedule', at + 2) & 0x0F == 1:
        room = capacity_2700(w, second)
        if room < signed32(crowd):
            crowd = (room + 1 - w.random(50)) & M32
    else:
        limit = w.ds[0x1086 + (3 <= w.byte('schedule', at) <= 4)]
        if limit < quotient(signed32(crowd), 1000):
            crowd = (limit * 1000 - w.random(500)) & M32
    struct.pack_into('<I', w.ds, 0xD6E8, crowd)
    for m in (1, 2):
        club = w.ds[0xDCB9 + m]
        if club not in (first, second):
            continue
        level = signed8(w.byte('clubs', rec(second) + 0x37))
        price = w.ds[(0x1074 + level) & 0xFFFF] + signed8(w.ds[(0x107C + signed8(w.byte('schedule', at))) & 0xFFFF])
        takings = quotient(signed32(crowd * price), 2)
        w.put_long('money', 0x5E * m - 0x5E + 0x1A, takings)
        log = (0xE8 * m - 0xE8 + 4 * w.byte('game', 0) - 4) & 0xFFFF
        w.put('log', log + 3, club)
        thousands = quotient(signed32(crowd), 1000)
        w.put('log', log, thousands)
        rest = signed32(crowd) - 1000 * thousands
        w.put('log', log + 1, rest)
        w.put('log', log + 2, rest >> 8)


def won_1735(w, club, week):
    """`1735(club, week)`: the result byte's low nibble above its high one, or the schedule's third byte says 8 in its high nibble"""
    result = w.byte('results', 0x3A * club + week - 0x3B)
    if result & 0x0F > result >> 4:
        return True
    return w.byte('schedule', 0xAE * club + 3 * week - 0xAF) >> 4 == 8


def round_winner_72d6(w, kind, code, argument, frame):
    """`72D6(kind, code, argument)` inside the round's loop: the winner of the tie of the club at parent+8 in the week at parent+6 is paid,
    its record's byte +38h takes `code`, and a human winner is congratulated"""
    week, club = (struct.unpack_from('<H', w.ss, frame + off)[0] for off in (6, 8))
    opponent = w.byte('schedule', 0xAE * club + 3 * week - 0xB0)
    if kind & 0xFF == 8:
        w.calls.append(['1ADA', club, 0x30, 0x35])
        won = w.answers[0] & 0xFF
    else:
        won = won_1735(w, club, week)
    winner = club if won else opponent
    w.calls.append(['4B1C', winner, argument])
    w.put('clubs', rec(winner) + 0x38, code)
    if winner in (w.ds[0xDCBA], w.ds[0xDCBB]):
        manager = 1 + (w.ds[0xDCBA] != winner)
        w.calls.append(['6F7F', manager, kind & 0xFF])
        w.calls.append(['34B1', manager, week, kind & 0xFF])
