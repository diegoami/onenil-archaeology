"""T492: the rules of `1B55:5516` (the generator of a new player's contract-row words +0 and +2: the sum of the coin-flip draws, then the second word from the first and the player's position), `1B55:6F7F`
(the line of a human club's congratulations screen: "ON WINNING THE <competition>" for a cup final, "ON WINNING <division>" for the champions of a level that stay in it, "ON GAINING PROMOTION"), `1B55:7432` (the quality byte +0x38 of the first club from list position 18 on that
exceeds a value gets that value) and `1B55:7478` (the byte +0x38 of the club at a history position gets at most a value) (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed (`5516(player)`, `6F7F(manager, kind)` far, `7432(value, link)`, `7478(position, value, link)`); `st` {'ds': the 64 KiB data segment, 'regions': the
regions the routine uses (oracle.ENTRIES), 'ss': the 64 KiB stack segment with the arguments pushed, 'ax' and 'dx': AX and DX at the entry}; `script` {the callee's name: the answers (AX), in order}. A callee
call is (its name, the words it reads in the order pushed): the model keeps the stack of the words the routine pushes, a callee takes the last words it pops (`POPS`), so a word a callee leaves is the first of
the next callee's. It returns (the value [AX, DX]; ['#DE'] when the routine faults on a division by zero; None when it never returns, the calls made in order, the state after). What the callees do is not modelled.
"""
START = 0xFFF0
DS_SEG = 0x2864             # the data segment's paragraph (`push ds`)
SS_SEG = 0x9000             # the stack segment's paragraph (`push ss`)
CS_SEG = 0x1B55             # the code segment of the routines (`push cs`: the strings in the code segment)
SEGMENTS = {0x4000: 'rows15', 0x5000: 'rows8', 0x6000: 'club62', 0x7000: 'hist', 0x8000: 'rec', 0xA000: 'seed'}
ROWS8_AT = 0xD7BA           # DS:D7BA, the far pointer to the 8-byte player rows (player 0 at the pointer)
ROWS15_AT = 0xD7BE          # DS:D7BE, the far pointer to the 15-byte contract rows of the players (player 0 at the pointer)
CLUB62_AT = 0xD7C2          # DS:D7C2, the far pointer to the 62-byte club records (club 1 is at the pointer)
REC_AT = 0xD7D2             # DS:D7D2, the far pointer to the week-state record
HIST_AT = 0xDCBC            # DS:DCBC, the far pointer to the history records (9 bytes for each manager)
SEED_AT = 0xDE84            # DS:DE84, the far pointer to the generator's seed word
POPS = {                    # the words each stubbed callee pops (its `ret n`: n / 2)
    '24BC:0D3F': 0, '232A:076D': 1, '26C9:0B53': 2, '26C9:0BD2': 2, '1B55:12B1': 2, '1B55:6EDF': 3,
}
COIN, RANDOM, COPY, CAT, TITLE, LINE = '24BC:0D3F', '232A:076D', '26C9:0B53', '26C9:0BD2', '1B55:12B1', '1B55:6EDF'


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    ss = bytearray(st['ss'])
    regions = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []
    stack = []
    far = name == '6F7F'
    bp = START - 2 * len(args) - (4 if far else 2) - 2          # the frame pointer of the routine (the call pushes the return address, `enter` the old bp)

    def word(at):
        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8

    def put(at, value):
        ss[at & 0xFFFF] = value & 0xFF
        ss[(at + 1) & 0xFFFF] = value >> 8 & 0xFF

    def stack_word(at):
        return ss[at & 0xFFFF] | ss[(at + 1) & 0xFFFF] << 8

    def arg(k):
        """The word the routine is pushed, counted from the last (k = 0) up."""
        return stack_word(bp + (6 if far else 4) + 2 * k)

    def signed(v):
        return (v & 0xFF) - ((v & 0x80) << 1)

    def signed16(v):
        return v - ((v & 0x8000) << 1)

    def region(at):
        """The bytes of the region the far pointer at `at` holds, and its offset."""
        return regions[SEGMENTS[word(at + 2)]], word(at)

    def push(*words):
        stack.extend(w & 0xFFFF for w in words)

    def call(callee):
        """A callee: it pops its words off the stack (they are recorded), its answer (AX) comes from the script."""
        n = POPS[callee]
        assert len(stack) >= n, callee          # a callee pops only the words the routine has pushed
        calls.append((callee, *stack[len(stack) - n:]))
        del stack[len(stack) - n:]
        return queue[callee].pop(0) & 0xFFFF

    def done(value):
        return value, calls, {'ds': ds, 'regions': regions, 'ss': ss}

    def generate(player):
        """`5516(player)`: the contract row's words +0 and +2 of the player."""
        rows8, base8 = region(ROWS8_AT)
        rows15, base15 = region(ROWS15_AT)
        seed, base_seed = region(SEED_AT)
        off8 = (base8 + (player << 3)) & 0xFFFF
        off15 = (base15 + 15 * player) & 0xFFFF
        put(bp - 8, off8)
        put(bp - 6, word(ROWS8_AT + 2))
        put(bp - 0xC, off15)
        put(bp - 0xA, word(ROWS15_AT + 2))
        seed[base_seed] = player & 0xFF
        seed[base_seed + 1] = player >> 8          # (the offset is never 0xFFFF: a word across the end of the segment is not in the segment)

        def set_row(at, value):
            rows15[(off15 + at) & 0xFFFF] = value & 0xFF
            rows15[(off15 + at + 1) & 0xFFFF] = value >> 8

        set_row(2, 0)          # (the word +0 is cleared too: the sum below is stored over it whatever it is)
        age = rows8[(off8 + 1) & 0xFFFF]
        put(bp - 0xE, age)
        ax = 0x14
        total = 0
        for i in range(0x14, age + 1):
            put(bp - 2, i)
            if call(COIN) & 0xFF:
                push(0x20)
                total = total + call(RANDOM) & 0xFFFF
            ax = i
        set_row(0, total)
        if total == 0:
            return done([ax, st['dx']])
        position = rows8[(off8 + 7) & 0xFFFF]
        if position == 0:
            push(total >> 1)
            low = call(RANDOM)
            push(total)          # (the high and low words of the first answer stay under it on the stack, and no callee reads them)
            other = call(RANDOM)
            value = total + signed16(other) - signed16(low) & 0xFFFFFFFF
            set_row(2, value & 0xFFFF)
            return done([value & 0xFFFF, value >> 16])
        divisor = ds[(position + 0x12CF) & 0xFFFF]
        if divisor == 0:
            return done(['#DE'])
        quotient = total // divisor
        push(int(signed16(quotient) / 2))
        low = call(RANDOM)
        push(low, quotient)
        other = call(RANDOM)
        result = other + quotient - low & 0xFFFF
        put(bp - 4, result)
        if 0 < result < 0x8000:
            set_row(2, result)
        return done([result, low])

    def screen(manager, kind):
        """`6F7F(manager, kind)`: a nonzero kind (a cup final won): "ON WINNING " + "THE " + the competition's title (`12B1`); kind 0 (the end of the season): the club's level `own` (byte +0x37 of its record) against the level `level` of the manager's history entry
        (+0x20 + 9 * manager): the same level and the place (byte +0x36) 1: "ON WINNING " + ("THE " for the level 0) + the division's name `DS:DCE6 + 16 * own`; a history level over the club's: "ON GAINING PROMOTION"; else no call."""
        clubs, base_clubs = region(CLUB62_AT)
        club = ds[(manager + 0xDCB9) & 0xFFFF]
        record = (base_clubs + 0x3E * club - 0x3E) & 0xFFFF
        put(bp - 4, record)
        put(bp - 2, word(CLUB62_AT + 2))
        text, title = bp - 0x104, bp - 0x204
        if kind & 0xFF:
            push(SS_SEG, text, DS_SEG, 0x1318)
            call(COPY)
            push(CS_SEG, 0x6F65)
            high = call(CAT) & 0xFF00
            rec, base_rec = region(REC_AT)
            push(SS_SEG, title, high | kind & 0xFF, high | rec[base_rec])
            call(TITLE)
            call(CAT)
            push(bp)
            return done([call(LINE), st['dx']])
        hist, base_hist = region(HIST_AT)
        level = hist[(base_hist + 9 * manager + 0x20) & 0xFFFF]
        ax = 9 * manager & 0xFF00 | level
        own, up = clubs[(record + 0x37) & 0xFFFF], clubs[(record + 0x36) & 0xFFFF]
        if level == own and up == 1:
            push(SS_SEG, text, DS_SEG, 0x1318)
            call(COPY)
            if own == 0:
                push(CS_SEG, 0x6F65)
                call(CAT)
            push(DS_SEG, (signed(own) << 4) + 0xDCE6)
            call(CAT)
            push(bp)
            ax = call(LINE)
        elif signed(level) > signed(own):
            push(CS_SEG, 0x6F6A, bp)
            ax = call(LINE)
        return done([ax, st['dx']])

    def raise_first(value):
        """`7432(value, link)`: the first club from the position 18 of the list `DS:D7D5` on (the positions wrap at 16 bits) whose byte +0x38 is over `value` (signed bytes) gets `value`."""
        clubs, base_clubs = region(CLUB62_AT)
        index = 0x12
        while True:
            put(bp - 2, index)
            club = ds[(index + 0xD7D5) & 0xFFFF]
            at = (base_clubs + 0x3E * club - 6) & 0xFFFF
            if signed(clubs[at]) > signed(value):
                clubs[at] = value & 0xFF
                return done([0x3E * club, st['dx'] & 0xFF00 | value & 0xFF])
            index = index + 1 & 0xFFFF
            if index == 0x12:
                return None, calls, {'ds': ds, 'regions': regions, 'ss': ss}

    def lower(position, value):
        """`7478(position, value, link)`: the club at `DS:DCBC + 2 * position - 6` (the position a signed byte) gets at most `value` as its byte +0x38."""
        clubs, base_clubs = region(CLUB62_AT)
        hist, base_hist = region(HIST_AT)
        club = hist[(base_hist + 2 * signed(position) - 6) & 0xFFFF]
        at = (base_clubs + 0x3E * club - 6) & 0xFFFF
        lowest = min(signed(clubs[at]), signed(value)) & 0xFF
        clubs[at] = lowest
        return done([0x3E * club >> 8 << 8 | lowest, st['dx']])

    if name == '5516':
        return generate(arg(0))
    if name == '6F7F':
        return screen(arg(1), arg(0))
    if name == '7432':
        return raise_first(arg(1))
    if name == '7478':
        return lower(arg(2), arg(1))
    raise KeyError(name)
