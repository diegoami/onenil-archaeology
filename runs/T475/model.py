"""T475: the rule of the competitions' sorts `01EF:3FC3`, `40A1`, `41EC` and `4227` in plain Python (no machine code).

The state: `ds` ({address: bytes}: the order array `DS:DCAD + position`, or the league table's `DS:D7D5 + position`), `groups` and `table` (the 12-byte club records; the club `id`'s record starts at `12 (id - 1)`), `bases` (the records'
offsets in their segments, the harness's). A record byte read outside the array is 0 (the machine's memory is zero there).
"""
GROUP_ARRAY = 0xDCAD
TABLE_ARRAY = 0xD7D5


class Sorter:
    def __init__(self, state):
        self.ds = {}
        for a, raw in state['ds'].items():
            for k, b in enumerate(raw):
                self.ds[a + k] = b
        self.rec = {'groups': state['groups'], 'table': state['table']}
        self.base = state['bases']
        self.swaps = []

    def byte(self, which, off):
        i = off & 0xFFFF
        i -= self.base[which]
        return self.rec[which][i] if i >= 0 else 0

    def word(self, which, off):
        return self.byte(which, off) | self.byte(which, off + 1) << 8

    def key(self, which, rec_id):
        """the points: the byte at `12 id - 11` (`es:[di - 0xb]`)"""
        return self.byte(which, self.base[which] + 12 * rec_id - 11)

    def quick(self, which, array, a, b):
        """3FC3 / 4227: a quicksort of the order array's positions a ... b, the key descending, the pivot the middle one"""
        i, j = a, b
        pivot = self.key(which, self.ds[array + (a + b) // 2 & 0xFFFF])
        while True:
            while self.key(which, self.ds[array + i]) > pivot:
                i += 1
            while self.key(which, self.ds[array + j]) < pivot:
                j -= 1
            if i <= j:
                self.ds[array + i], self.ds[array + j] = self.ds[array + j], self.ds[array + i]
                i += 1
                j -= 1
            if i > j:
                break
        if a < j:
            self.quick(which, array, a, j)
        if i < b:
            self.quick(which, array, i, b)

    def tie(self, a, b):
        """40A1: for each position i from a + 1 to b and each j from b down to i: equal points order by the low byte of the goal difference (signed), then by the goals for"""
        if a + 1 > b:
            return
        for i in range(a + 1, b + 1):
            for j in range(b, i - 1, -1):
                prev, club = self.ds[GROUP_ARRAY + j - 1], self.ds[GROUP_ARRAY + j]
                if self.key('groups', club) != self.key('groups', prev):
                    continue
                gf_c, ga_c = self.word('groups', self.base['groups'] + 12 * club - 4), self.word('groups', self.base['groups'] + 12 * club - 2)
                gf_p, ga_p = self.word('groups', self.base['groups'] + 12 * prev - 4), self.word('groups', self.base['groups'] + 12 * prev - 2)
                dc, dp = (gf_c - ga_c) & 0xFF, (gf_p - ga_p) & 0xFF
                dc, dp = dc - 256 if dc > 127 else dc, dp - 256 if dp > 127 else dp
                if dp < dc or (dp == dc and gf_c > gf_p):
                    self.ds[GROUP_ARRAY + j - 1], self.ds[GROUP_ARRAY + j] = club, prev
                    self.swaps.append(j)

    def groups_sort(self):
        """41EC: positions 1-4, then 5-8"""
        for a in (1, 5):
            self.quick('groups', GROUP_ARRAY, a, a + 3)
            self.tie(a, a + 3)


def run(kind, state, args):
    s = Sorter(state)
    if kind == 'quick_groups':
        s.quick('groups', GROUP_ARRAY, *args)
    elif kind == 'tie':
        s.tie(*args)
    elif kind == 'groups_sort':
        s.groups_sort()
    else:
        s.quick('table', TABLE_ARRAY, *args)
    return s
