"""T496: the rules of `1B55:5A60` (the squad screen that follows `5975`: it asks the screen, draws 14 lines and reads a key until the key byte is 1 (leave: 0xFF) or 2 (the chosen line: the line's number less one)), `1B55:5B3C` (the scan from a drawn
row for the first player row whose byte 0 is 0) and `1B55:5E79` (the generator of a new player for a club: a free row, a position drawn against the club's table, the row's bytes and the club's lists) (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed (`5A60(flag)` far, `5B3C()` near, `5E79(manager, club)` far); `st` {'ds': the 64 KiB data segment, 'regions': the regions the routine uses (oracle.ENTRIES), 'ss': the 64 KiB
stack segment with the arguments pushed, 'ax' and 'dx': AX and DX at the entry}; `script` {the callee's name: the answers (AX), in order}. A callee call is (its name, the words it reads in the order pushed): the model keeps the stack of the words the
routine pushes, a callee takes the last words it pops (`POPS`), so a word a callee leaves is the first of the next callee's. It returns (the value [AX, DX]; None when it never returns, the calls made in order, the state after). What the callees do is not modelled.
"""
START = 0xFFF0
DS_SEG = 0x2864             # the data segment's paragraph (`push ds`)
SS_SEG = 0x9000             # the stack segment's paragraph (`push ss`)
CS_SEG = 0x1B55             # the code segment of the routines (`push cs`: the string in the code segment)
SEGMENTS = {0x4000: 'rows15', 0x5000: 'rows8', 0x6000: 'club62', 0x7000: 'b6', 0x8000: 'rec', 0xA000: 'ae', 0xB000: 'aa', 0xC000: 'c8'}
ROWS8_AT = 0xD7BA           # DS:D7BA, the far pointer to the 8-byte player rows (player 0 at the pointer)
ROWS15_AT = 0xD7BE          # DS:D7BE, the far pointer to the 15-byte contract rows of the players (player 0 at the pointer)
CLUB62_AT = 0xD7C2          # DS:D7C2, the far pointer to the 62-byte club records (club 1 is at the pointer)
REC_AT = 0xD7D2             # DS:D7D2, the far pointer to the week-state record (40 bytes for each manager)
B6_AT = 0xD7B6              # DS:D7B6, the far pointer to a byte table by club (club 1 at the pointer)
AE_AT = 0xD7AE              # DS:D7AE, the far pointer to a byte table by player
AA_AT = 0xD7AA              # DS:D7AA, the far pointer to the byte table by player that holds the name class
C8_AT = 0xDCC8              # DS:DCC8, the far pointer to the table of 4-byte entries
KEY = 0xDE88                # DS:DE88, the byte the key read leaves
CHOICE = 0x12E0             # DS:12E0, the byte the key read leaves (the line number)
POPS = {                    # the words each stubbed callee pops (its `ret n`: n / 2)
    '232A:076D': 1, '232A:0098': 3, '232A:052F': 4, '232A:041B': 7, '232A:0203': 3, '26C9:0A12': 5, '232A:099B': 0, '232A:0EC4': 3, '26C9:0C6F': 1, '26C9:0BFE': 4, '24BC:0222': 4, '24BC:0D1C': 1,
    '1B55:59C1': 1, '1B55:5CFB': 1, '1B55:5A60': 1, '1B55:5B3C': 0, '1B55:4E81': 1, '1B55:1B8E': 1, '1B55:5E5C': 0, '1B55:5CA9': 2, '1B55:535B': 1, '1B55:5284': 1, '1B55:5C2F': 1, '1B55:53FB': 1,
}
EFFECTS = {'232A:0EC4': (KEY, CHOICE)}      # the bytes of the data segment an answer that is a tuple (AX, the first byte, the second byte) sets
RANDOM, ASK, ASKED, TITLE, LINE, FRAME, FOOT, KEYS, POS, DRAW = '232A:076D', '1B55:59C1', '232A:0098', '232A:052F', '232A:041B', '232A:0203', '26C9:0A12', '232A:0EC4', '26C9:0BFE', '26C9:0C6F'
MENU, SCREEN, SLOT, CHECK, OWNER, CLASS, NEAR, WIPE, RANK = '1B55:5CFB', '1B55:5A60', '1B55:5B3C', '1B55:4E81', '1B55:1B8E', '1B55:5E5C', '1B55:5CA9', '24BC:0222', '24BC:0D1C'
RATE, FIT, FORM, LIST, WAIT = '1B55:535B', '1B55:5284', '1B55:5C2F', '1B55:53FB', '232A:099B'


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    ss = bytearray(st['ss'])
    regions = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []
    stack = []
    far = name != '5B3C'
    bp = START - 2 * len(args) - (4 if far else 2) - 2          # the frame pointer of the routine (the call pushes the return address, `enter` the old bp)

    def word(at):
        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8

    def put(at, value):
        ss[at & 0xFFFF] = value & 0xFF
        ss[(at + 1) & 0xFFFF] = value >> 8 & 0xFF

    def put8(at, value):
        ss[at & 0xFFFF] = value & 0xFF

    def setw(table, at, value):
        table[at & 0xFFFF] = value & 0xFF
        table[(at + 1) & 0xFFFF] = value >> 8 & 0xFF

    def stack_word(at):
        return ss[at & 0xFFFF] | ss[(at + 1) & 0xFFFF] << 8

    def arg(k):
        """The word the far routine is pushed, counted from the last (k = 0) up (the return address is 4 bytes)."""
        return stack_word(bp + 6 + 2 * k)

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
        """A callee: it pops its words off the stack (they are recorded), its answer (AX) comes from the script (0 when the script has no more)."""
        n = POPS[callee]
        assert len(stack) >= n, callee          # a callee pops only the words the routine has pushed
        calls.append((callee, *stack[len(stack) - n:]))
        del stack[len(stack) - n:]
        if len(calls) // len(ds):
            raise OverflowError('a loop that does not end')
        answer = queue[callee].pop(0) if queue.get(callee) else 0
        if isinstance(answer, tuple):
            for at, value in zip(EFFECTS[callee], answer[1:]):
                ds[at] = value & 0xFF
            answer = answer[0]
        return answer & 0xFFFF

    def done(value):
        return value, calls, {'ds': ds, 'regions': regions, 'ss': ss}

    def never():
        return None, calls, {'ds': ds, 'regions': regions, 'ss': ss}

    def left():
        return len(queue.get(RANDOM, [])) + len(queue.get(CHECK, []))

    def screen(flag):
        """`5A60(flag)`: with a nonzero flag byte the helper `59C1` is asked first (its answer's low byte: 1 or 0), `0098` is given that and decides whether the screen is left at once (a nonzero low byte: the answer 0xFF); else the title,
        the 14 lines (the bytes of `DS:8708` and the 19-byte texts from `DS:8724`), the frame, the foot and the key read repeat until the key byte `DS:DE88` is 1 (0xFF) or 2 (the line `DS:12E0` less one); a key byte of another value redraws."""
        put8(bp - 1, 0xFF)
        ax = st['ax']
        asked = 0
        if flag & 0xFF:
            push(bp)
            ax = call(ASK)
            asked = 1 if ax & 0xFF else 0
        ax = ax & 0xFF00 | asked
        push(ax, CS_SEG, 0x5A31)
        ax = call(ASKED)
        if ax & 0xFF == 0:
            push(DS_SEG, 0x145E, DS_SEG, 0xDD5C)
            call(TITLE)
            while True:
                push(DS_SEG, 0x136A, DS_SEG, 0xDD5C)
                call(TITLE)
                high = 0
                for line in range(0xE):
                    push(high | ds[line + 0x8708], DS_SEG, line * 0x13 + 0x8724, line + 5, 0x3C, DS_SEG, 0xDD5C)
                    high = call(LINE) & 0xFF00
                put(bp - 4, 0xD)
                push(ds[CHOICE] + 4, 0x3B, 0x14)
                call(FRAME)
                push(word(0xDD5E), word(0xDD5C), word(0xDD5A), word(0xDD58), 0xFA0)
                call(FOOT)
                call(WAIT)
                push(DS_SEG, CHOICE, 0xE)
                ax = call(KEYS)
                if ds[KEY] == 1:
                    break
                if ds[KEY] == 2:
                    ax = ds[CHOICE] - 1 & 0xFFFF
                    put8(bp - 1, ax)
                    break
                if not queue.get(KEYS):
                    return never()
        return done([ax >> 8 << 8 | ss[bp - 1 & 0xFFFF], st['dx']])

    def free_row():
        """`5B3C()`: the position is a drawn word (`076D(0x190)`) plus 0xDC0, on 16 bits; the first position whose 8-byte row begins with the byte 0 is the answer; a position goes up by one and goes back to 0xDC1 when it passes 0xF50;
        no position of 0xDC1 to 0xF50 that is free: the scan never ends."""
        rows8, base8 = region(ROWS8_AT)
        push(0x190)
        position = call(RANDOM) + 0xDC0 & 0xFFFF
        seen = set()
        while rows8[base8 + (position << 3) & 0xFFFF]:
            seen.add(position)
            if len(seen) // len(rows8):
                raise OverflowError('a loop that does not end')
            position = position + 1 & 0xFFFF
            if position > 0xF50:
                position = 0xDC1
            if position in seen:
                return never()
        put(bp - 4, position)
        put(bp - 2, position)
        return done([position, st['dx']])

    def generate(manager, club):
        """`5E79(manager, club)`: see F491."""
        setw(ds, 0xD684, 0)
        push(manager)
        ax = call(MENU)
        if ax & 0xFF:
            return done([ax, st['dx']])
        push(1)
        ax = call(SCREEN)
        kind = ax & 0xFF
        if kind == 0xFF:
            put8(bp - 7, kind)
            return done([ax, st['dx']])
        slot = call(SLOT)
        put(bp - 2, slot)
        first = kind
        put8(bp - 9, first)
        if kind:
            push(5)
            top = call(RANDOM) + 9 & 0xFFFF
            limit = top & 0xFF
            put8(bp - 8, limit)
            push(SS_SEG, bp - 0x10C, top & 0xFF00 | kind)
            call(DRAW)
            push(DS_SEG, 0xD9A)
            found = call(POS)
            put(bp - 6, found)
            put8(bp - 0xA, 1)
            while True:
                idle = left()
                push(0xD)
                draw = call(RANDOM)
                if ds[(signed(kind) * 14 + draw + 0xDA6) & 0xFFFF] >= signed(limit):
                    ok = True
                    if found:
                        push(slot)
                        ok = (1 if found > 3 else 0) == call(CHECK) & 0xFF
                    if ok:
                        kind = draw & 0xFF
                        break
                if left() == idle:
                    return never()
        club_of = ds[manager + 0xDCB9 & 0xFFFF]
        push(club_of)
        ax = call(OWNER)
        ae, ae_base = region(AE_AT)
        if ax & 0xFF == 0:
            b6, b6_base = region(B6_AT)
            ae[ae_base + slot & 0xFFFF] = b6[b6_base + club_of - 1 & 0xFFFF]
        aa, aa_base = region(AA_AT)
        aa[aa_base + slot & 0xFFFF] = call(CLASS) & 0xFF
        rows8, base8 = region(ROWS8_AT)
        row8 = base8 + (slot << 3) & 0xFFFF
        push(word(ROWS8_AT + 2), row8, 8, 0)
        call(WIPE)
        rows15, base15 = region(ROWS15_AT)
        row15 = base15 + 15 * slot & 0xFFFF
        push(word(ROWS15_AT + 2), row15, 0xF, 0)
        call(WIPE)
        clubs, base62 = region(CLUB62_AT)
        record = base62 + 0x3E * club - 0x3E & 0xFFFF
        recs, base_rec = region(REC_AT)
        where = base_rec + 0x28 * manager + 0x30 & 0xFFFF
        push(word(REC_AT + 2), where)
        if call(NEAR):
            push(slot, word(REC_AT + 2), where)
            index = call(NEAR)
            setw(recs, base_rec + 0x28 * manager + (index << 1) + 0x2E, stack.pop())
        else:
            push(slot, word(CLUB62_AT + 2), record)
            index = call(NEAR)
            setw(clubs, record + (index << 1) - 2, stack.pop())
        put(bp - 0x10, row8)
        put(bp - 0xE, word(ROWS8_AT + 2))

        def at8(k):
            return row8 + k & 0xFFFF
        rows8[row8] = club & 0xFF
        rows8[at8(7)] = kind
        rows8[at8(6)] = first
        push(0x10)
        rows8[at8(5)] = call(RANDOM) & 0xFF
        if kind == 0:
            rows8[at8(1)] = 0x11
        else:
            push(3)
            rows8[at8(1)] = call(RANDOM) + 0xE & 0xFF
        push(slot)
        call(RATE)
        tier = clubs[base62 + 0x3E * (club & 0xFF) - 7 & 0xFFFF]
        push(ds[signed(tier) + 0x130A & 0xFFFF])
        if call(RANK) & 0xFF:
            push(0xB0)
            rating = call(RANDOM)
        else:
            c8, c8_base = region(C8_AT)
            at = base62 + 0x3E * club & 0xFFFF
            entry = clubs[at - 0x10 & 0xFFFF] | clubs[at - 0xF & 0xFFFF] << 8
            push(c8[c8_base + (entry << 2) + 2 & 0xFFFF])
            push(call(RANDOM))
            push(0xB1 - clubs[at - 0xB & 0xFFFF])
            rating = call(RANDOM) + stack.pop() & 0xFFFF
        half = signed16(rating + 0x4F & 0xFFFF)
        quotient = int(half / 2)
        put(bp - 0xC, quotient)
        rows8[at8(3)] = quotient & 0xFF
        push(slot)
        call(FIT)
        push(rows8[at8(4)] >> 1)
        rows8[at8(4)] = rows8[at8(4)] - call(RANDOM) & 0xFF
        push(slot)
        call(FORM)
        rows15[row15 + 9 & 0xFFFF] = 0x14
        rows15[row15 + 0xD & 0xFFFF] = 3
        push(slot)
        call(LIST)
        used = base62 + 0x3E * club - 0xC & 0xFFFF
        clubs[used] = clubs[used] + 1 & 0xFF
        setw(ds, 0xD684, slot)
        put8(bp - 7, kind)
        return done([slot, half - 2 * quotient & 0xFFFF])

    if name == '5A60':
        return screen(arg(0))
    if name == '5B3C':
        return free_row()
    if name == '5E79':
        return generate(arg(1), arg(0))
    raise KeyError(name)
