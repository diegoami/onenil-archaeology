"""T459: the rule of the headless match `0AB9:E8F3` with `D904` and `D983`, in plain Python (no machine code): the state is the same bytes the machine code reads.

The state: `clubs` (62-byte records, club c at 62*(c-1)), `calendar` (club c, week w: 3 bytes at 174*c + 3*w - 177), `scores` (58*c + w - 59), the data bytes `ds` ({address: bytes}: the list `D4FB + index`, `D086/D087`,
the strengths `D674..D682`), the fixture index `index` and the week `week`. Reads outside an array return 0 (the machine's memory there is zero); offsets wrap at 16 bits as the code's `add di` does.
"""
MAPPED = {12: 10, 22: 20, 33: 27, 43: 39, 53: 48}      # 1998:022B
CUP_KINDS = (3, 4)


def _get(arr, base, off):
    i = ((base + off) & 0xFFFF) - base
    return arr[i] if 0 <= i < len(arr) else 0


def _put(arr, base, off, v):
    i = ((base + off) & 0xFFFF) - base
    if 0 <= i < len(arr):
        arr[i] = v & 0xFF


def cal_off(club, week):
    return (174 * club + 3 * week - 177) & 0xFFFF


def score_off(club, week):
    return (58 * club + week - 59) & 0xFFFF


class Ctx:
    def __init__(self, state, values):
        self.cal_base, self.score_base, self.club_base = state['bases']      # the arrays' offsets in their segments (the harness's); the code's addresses are these plus the index
        self.cal = bytearray(state['calendar'])
        self.score = bytearray(state['scores'])
        self.club = bytes(state['clubs'])
        self.ds = {}
        for a, raw in state['ds'].items():
            for k, b in enumerate(raw):
                self.ds[a + k] = b
        self.v = {k: list(x) for k, x in values.items()}
        self.events = []
        self.shaved = False

    def random(self, n):
        self.events.append(('random', (n & 0xFFFF,)))
        return self.v['random'].pop(0) & 0xFFFF

    def word(self, a):
        return self.ds[a] | self.ds[a + 1] << 8


def chances(x, k):
    """D983(k): `k` rounds; each side's three contests in turn, each won when its draw beats the other side's; the first lost one ends that side's round."""
    if not 1 <= k & 0xFFFF:
        return
    for _ in range(k & 0xFFFF):
        for j in (0, 1):
            a = x.random(x.word(0xD67C + 2 * (j ^ 1)))
            b = x.random(x.word(0xD67C + 2 * j))
            if b <= a:                    # signed compare of two draws that are at most the strengths' words
                continue
            a = x.random(x.word(0xD678 + 2 * (j ^ 1)))
            b = x.random(x.word(0xD680 + 2 * j))
            if b <= a:
                continue
            a = x.random(x.word(0xD674 + 2 * (j ^ 1)))
            b = x.random(x.word(0xD680 + 2 * j))
            if b <= a:
                continue
            x.ds[0xD086 + j] = (x.ds[0xD086 + j] + 1) & 0xFF


def level(x, club, week):
    b = _get(x.score, x.score_base, score_off(club, week))
    return int(b & 15 == b >> 4)


def legs(x, club, first, week):
    """1B55:17F9 then 1A1C: the two legs' goals add up level and the away goals too."""
    b1, b2 = _get(x.score, x.score_base, score_off(club, first)), _get(x.score, x.score_base, score_off(club, week))
    lo, hi = (b1 & 15) + (b2 & 15) & 0xFF, (b1 >> 4) + (b2 >> 4) & 0xFF
    if lo != hi:
        return 0

    def pick(flag):              # 19CD: the leg week in which the club's venue nibble is `flag`
        return first if _get(x.cal, x.cal_base, cal_off(club, first) + 2) & 15 == flag else week
    home, away = pick(1), pick(0)
    return int(_get(x.score, x.score_base, score_off(club, home)) >> 4 == _get(x.score, x.score_base, score_off(club, away)) & 15)


def needs_winner(x, club, week, stale):
    kind = _get(x.cal, x.cal_base, cal_off(club, week))
    if kind in CUP_KINDS or (kind == 6 and week == 0x39) or (kind == 7 and week == 0x30):
        return level(x, club, week)
    first = MAPPED.get(week, stale)
    return legs(x, club, first, week)


def d904(state, club, week, values, stale):
    x = Ctx(state, values)
    return needs_winner(x, club, week, stale), x


def d983(state, k, values):
    x = Ctx(state, values)
    chances(x, k)
    return x


def e8f3(state, values, stale):
    """`stale` = (the first ask's leftover word, the second ask's): `1998:022B` returns its uninitialised local for a week it does not map."""
    x = Ctx(state, values)
    c, w = x.ds[0xD4FB + state['index']], state['week']
    ca = cal_off(c, w)
    o = _get(x.cal, x.cal_base, ca + 1)
    home = int(_get(x.cal, x.cal_base, ca + 2) & 15 == 1)
    x.events.append(('set', (home, 0, c)))
    x.events.append(('set', (0, 1, o)))
    chances(x, 8)
    if _get(x.club, x.club_base, 62 * c - 7) == 0 and _get(x.club, x.club_base, 62 * o - 7) == 0 and x.ds[0xD086] > 1 and x.ds[0xD087] > 1:
        x.ds[0xD086] -= 1
        x.ds[0xD087] -= 1
        x.shaved = True

    def store():
        _put(x.score, x.score_base, score_off(c, w), x.ds[0xD087] * 16 + x.ds[0xD086])
    store()
    if _get(x.cal, x.cal_base, ca + 2) >> 4 == 1:
        if needs_winner(x, c, w, stale[0]):
            chances(x, 3)
            store()
            if needs_winner(x, c, w, stale[1]):
                x.events.append(('coin', (2,)))
                if x.v['coin'].pop(0) & 0xFF:
                    _put(x.cal, x.cal_base, ca + 2, (_get(x.cal, x.cal_base, ca + 2) & 15) + 0x80)
                else:
                    oa = cal_off(o, w)
                    _put(x.cal, x.cal_base, oa + 2, (_get(x.cal, x.cal_base, oa + 2) & 15) + 0x80)
    return x
