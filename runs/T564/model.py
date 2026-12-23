"""T564: the rules of twelve routines (a model, checked against the routines' machine code): the scout's result rows (`01EF:0626`), the club-minimum refusal (`06A2`), the scout's six tests (`1043`,
`10B1`, `113B`, `119D`, `1207`, `1278`), the filter (`1324`), the walk (`13BD`) and the chairman's squad limit (`1B55:5D5D`, `5DC7`).

`rule(name, args, state, script)` -> (the calls, the state after, AL or None); `args` are the words in the order pushed, `state` {'ds': bytes, 'ss': bytes, 'regions': {name: bytes},
'segments': {name: segment}}, `script` {stub: {id: answer} or [answers]}."""

DS = 0x2864
SS = 'the stack segment'


def signed8(v):
    return v - 0x100 if v & 0x80 else v


def order(v):
    """A signed long's place in the signed order, as an unsigned number."""
    return v ^ 0x80000000


class Machine:
    def __init__(self, state, script):
        self.ds = bytearray(state['ds'])
        self.ss = bytearray(state['ss'])
        self.regions = {key: bytearray(v) for key, v in state['regions'].items()}
        self.mem = {state['segments'][key]: v for key, v in self.regions.items()}
        self.mem[DS] = self.ds
        self.mem[SS] = self.ss
        self.script = {key: (dict(v) if isinstance(v, dict) else list(v)) for key, v in script.items()}
        self.calls = []

    def byte(self, seg, off):
        return self.mem[seg][off & 0xFFFF]

    def word(self, seg, off):
        return self.byte(seg, off) | self.byte(seg, off + 1) << 8

    def put(self, seg, off, value):
        self.mem[seg][off & 0xFFFF] = value & 0xFF

    def put_word(self, seg, off, value):
        self.put(seg, off, value)
        self.put(seg, off + 1, value >> 8)

    def far(self, at):
        return self.word(DS, at + 2), self.word(DS, at)

    def text(self, seg, off):
        """The Pascal string at seg:off with its length byte."""
        return bytes(self.byte(seg, off + i) for i in range(self.byte(seg, off) + 1))

    def call(self, name, *words):
        self.calls.append((name, *words))
        if len(self.calls) // len(self.ds):            # a runaway loop
            raise OverflowError('too many calls')

    def answer(self, name, key):
        answers = self.script.get(name, {})
        if isinstance(answers, dict):
            return answers.get(key, 0)
        return answers.pop(0) if answers else 0

    # ---- the records

    def manager(self):
        seg, off = self.far(0xD7D2)
        return self.byte(seg, off + 4)

    def conditions(self):
        """The 37 bytes of the manager's conditions record: (segment, offset)."""
        seg, off = self.far(0xD7D2)
        return seg, (off + 0x83 + 37 * self.manager()) & 0xFFFF

    def flag(self, i):
        seg, off = self.conditions()
        return self.byte(seg, off + i)

    def record8(self, player):
        seg, off = self.far(0xD7BA)
        return seg, (off + 8 * player) & 0xFFFF

    def record15(self, player):
        seg, off = self.far(0xD7BE)
        return seg, (off + 15 * player) & 0xFFFF

    def club(self, number):
        """The segment and offset of the record of the club `number` (from 1)."""
        seg, off = self.far(0xD7C2)
        return seg, (off + 62 * number - 62) & 0xFFFF


# ---------------------------------------------------------------- 01EF:0626: the rows of the result list

def rows(m, args):
    top, kind = args
    m.call('232A:052F', DS, 0x317C, DS, 0xDD5C)
    text = m.text(DS, (9 * kind + 0xE4) & 0xFFFF)
    m.put_word(DS, 0xDD64, 7)
    m.call('232A:041B', 7, text, 2, 0x3C, DS, 0xDD5C)
    if top == 0 or top > 0xFFEC:            # nothing to list: an empty window, or one that wraps the word
        return
    row = 4
    for n in range(top, top + 20):
        if n <= m.word(DS, 0xD686):
            m.call('1B55:1FF1', m.word(DS, 0xD1DA + 2 * n), row, 0x3C)
            row += 1


# ---------------------------------------------------------------- 01EF:06A2: the club's minimum

def refuses(m, player):
    seg, off = m.record8(player)
    club = m.byte(seg, off)
    if club == m.byte(DS, 0xDCBA) or club == m.byte(DS, 0xDCBB):
        return 0
    cseg, coff = m.club(club)
    level = signed8(m.byte(cseg, coff + 0x37))
    return 1 if m.byte(cseg, coff + 0x32) < m.byte(DS, 0xA262 + level) else 0


# ---------------------------------------------------------------- the six tests

def nationality(m, player):
    seg, off = m.far(0xD7AE)
    home = m.byte(seg, off + player) == m.byte(DS, 0xDCD8)
    if m.flag(0x23) != 0 and home:
        return 1
    return 1 if m.flag(0x24) != 0 and not home else 0


def age(m, player):
    seg, off = m.record8(player)
    years = m.byte(seg, off + 1)
    for i in range(1, 8):
        if m.flag(0x15 + i) != 0 and m.byte(DS, 0x1E3 + i) <= years < m.byte(DS, 0x1E4 + i):
            return 1
    return 0


def rating(m, player):
    m.call('1B55:4E0C', player)
    return m.answer('1B55:4E0C', player)


def hardness(m, player):
    if m.flag(0x1D) != 0 and rating(m, player) < 9:
        return 1
    return 1 if m.flag(0x1E) != 0 and rating(m, player) >= 9 else 0


def confidence(m, player):
    seg, off = m.record15(player)
    value = signed8(m.byte(seg, off + 6))
    if m.flag(0x1F) != 0 and value < 0x11:
        return 1
    return 1 if m.flag(0x20) != 0 and value >= 0x11 else 0


def fitness(m, player):
    seg, off = m.record15(player)
    value = signed8(m.byte(seg, off + 7))
    if m.flag(0x21) != 0 and (m.byte(seg, off + 8) == 0 or value < 9):
        return 1
    return 1 if m.flag(0x22) != 0 and value >= 9 else 0


def cost(m, player):
    m.call('1B55:485D', player)
    return order(m.answer('1B55:485D', player))


def bound(m, i):
    return order(m.word(DS, 0x1E8 + 4 * i) | m.word(DS, 0x1EA + 4 * i) << 16)


def price(m, player):
    for i in range(1, 10):
        if m.flag(i - 1) != 0 and cost(m, player) >= bound(m, i) and cost(m, player) < bound(m, i + 1):
            return 1
    return 0


TESTS = {'1043': nationality, '10B1': age, '113B': hardness, '119D': confidence, '1207': fitness, '1278': price}


# ---------------------------------------------------------------- 01EF:1324: the filter

def fits(m, player, own_club):
    seg, off = m.record8(player)
    if m.byte(seg, off) == own_club:
        return 0
    if m.flag(8 + m.byte(seg, off + 7)) == 0:
        return 0
    for test in TESTS.values():
        if not test(m, player):
            return 0
    return 1


# ---------------------------------------------------------------- 01EF:13BD: the walk

def add(m, player):
    """`1B55:453D`: the list at DS:D1DA, from its second word, at most 400."""
    count = m.word(DS, 0xD686)
    if count < 400:
        m.put_word(DS, 0xD686, count + 1)
        m.put_word(DS, 0xD1DA + 2 * (count + 1), player)


def walk(m, bp):
    m.put_word(DS, 0xD686, 0)
    m.put_word(SS, bp - 6, 1)
    m.put(DS, 0x1E3, 1)
    own = m.word(SS, bp - 4)
    for place in range(1, 177):
        number = m.byte(DS, 0xD7D5 + place)
        if number == own:
            continue
        seg, off = m.club(number)
        for slot in range(1, 21):
            player = m.word(seg, off + 2 * slot - 2)
            if player != 0 and fits(m, player, own):
                add(m, player)
    other = m.byte(DS, 0x20F + m.manager())
    if m.byte(DS, 0xDCB9 + other) == 0:
        return
    seg, off = m.far(0xD7D2)
    for slot in range(1, 21):
        player = m.word(seg, off + 40 * other + 2 * slot + 0x2E)
        if player != 0 and fits(m, player, own):
            add(m, player)


# ---------------------------------------------------------------- 1B55:5D5D, 5DC7: the chairman's limit

def count_list(m, seg, off):
    """The players of the twenty words at seg:off older than 17 with a contract left."""
    n = 0
    for slot in range(1, 21):
        player = m.word(seg, off + 2 * slot - 2)
        if player == 0:
            continue
        aseg, aoff = m.record8(player)
        cseg, coff = m.record15(player)
        if m.byte(aseg, aoff + 1) > 0x11 and m.byte(cseg, coff + 0xC) != 0:
            n += 1
    return n


def enough(m, manager):
    club = m.byte(DS, 0xDCB9 + manager)
    cseg, coff = m.club(club)
    seg, off = m.far(0xD7D2)
    number = count_list(m, cseg, coff) + count_list(m, seg, (off + 40 * manager + 0x30) & 0xFFFF)
    sseg, soff = m.far(0xDCC8)
    entry = m.word(cseg, coff + 0x30)
    rating_of_chairman = m.byte(sseg, soff + 4 * entry + 2)
    return 1 if number >= int((rating_of_chairman - 1) / 16) + 22 else 0


def rule(name, args, state, script):
    m = Machine(state, script)
    al = None
    if name == '0626':
        rows(m, args)
    elif name == '06A2':
        al = refuses(m, args[0])
    elif name == '1324':
        player, bp = args
        al = fits(m, player, m.word(SS, bp - 4))
    elif name == '13BD':
        walk(m, args[0])
    elif name == '5D5D':
        seg, off, bp = args
        m.put_word(SS, bp - 4, m.word(SS, bp - 4) + count_list(m, seg, off))
    elif name == '5DC7':
        al = enough(m, args[0])
    else:
        al = TESTS[name](m, m.word(SS, args[0] + 6))
    return m.calls, {'ds': m.ds, 'ss': m.ss, 'regions': m.regions}, al
