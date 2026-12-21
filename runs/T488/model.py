"""T488: the rules of `0AB9:8D6F` (the PLAYER DETAILS panel: every string and bar it hands to the print routines, in order, and the words each takes), `1998:15FA` (the loop over the 176 clubs and their 20
squad slots that gives the injury step to the players of a club with no fixture that week), `1B55:20B1` (the setter of one (club, count) pair of the form state) and `1B55:223F` (the per-match update of the
form counters, the league table and the club record) (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed (`8D6F(id)`, `15FA()`, `20B1(value, index, frame)`, `223F(winner, loser, venue, loser_venue, unused)`); `st` {'ds': the 64 KiB data segment, 'regions':
the regions the routine uses (oracle.ENTRIES), 'ss': the 64 KiB stack segment with the arguments pushed, 'ax' and 'dx': AX and DX at the entry}; `script` {the callee's name: the answers, in order}: an answer is
the AX the callee leaves, or (AX, effects) with the effects {'dx': DX (a callee that returns a long)}. A callee call is (its name, the words it reads in the order pushed): the model keeps the stack of
the words the routine pushes, a callee takes the last words it pops (`POPS`), so a word a callee leaves is the first of the next callee's. It returns (the value [AX] or [AX, DX], the calls made in order, the state
after). What the callees do is not modelled.
"""
START = 0xFFF0
DS_SEG = 0x2864             # the data segment's paragraph (`push ds`)
SS_SEG = 0x9000             # the stack segment's paragraph (`push ss`)
CS_SEG = 0x0AB9             # the code segment of `8D6F` (`push cs`: the strings in the code segment)
SEGMENTS = {0x4000: 'rows15', 0x5000: 'rows8', 0x6000: 'club62', 0x8000: 'rec', 0xA000: 'init', 0xB000: 'country', 0xC000: 'fix', 0xD000: 'form', 0xE000: 't12'}
ROWS8_AT = 0xD7BA           # DS:D7BA, the far pointer to the 8-byte player rows (player 0 at the pointer)
ROWS15_AT = 0xD7BE          # DS:D7BE, the far pointer to the 15-byte contract rows of the players (player 0 at the pointer)
CLUB62_AT = 0xD7C2          # DS:D7C2, the far pointer to the 62-byte club records (club 1 is at the pointer)
INIT_AT = 0xD7AA            # DS:D7AA, the far pointer to the initials (one byte for each player)
COUNTRY_AT = 0xD7AE         # DS:D7AE, the far pointer to the countries (one byte for each player)
REC_AT = 0xD7D2             # DS:D7D2, the far pointer to the week-state record
FIX_AT = 0xD7CA             # DS:D7CA, the far pointer to the calendar (3 bytes a week, 174 a club)
FORM_AT = 0xDCC0            # DS:DCC0, the far pointer to the 46-byte form entries
T12_AT = 0xD7C6             # DS:D7C6, the far pointer to the 12-byte league table rows
BUF = 0xDD5C                # DS:DD5C, the far pointer to the panel's buffer
POPS = {                    # the words each stubbed callee pops (its `ret n`: n / 2)
    '232A:052F': 4, '1B55:724A': 2, '26C9:0C6F': 1, '232A:041B': 7, '1B55:44DC': 1, '232A:039D': 6, '232A:07C9': 2, '1B55:483C': 1, '1B55:4DC2': 1, '232A:0283': 6, '24BC:04FA': 4, '1B55:4E0C': 1,
    '24BC:034B': 4, '26C9:0B53': 2, '26C9:0BD2': 2, '1998:0B9E': 5, '1B55:4C4A': 3, '1B55:4E81': 1, '1B55:4EBF': 1, '1B55:0EE3': 3, '1B55:485D': 1, '1B55:0F95': 2, '24BC:0259': 2, '1B55:5C6E': 3,
    '1B55:4D0C': 3, '0AB9:8B0B': 1, '1998:13F9': 1,
}
WORD, PRINT, PRINT_END, BAR, NUMBER, APPEND, COPY = '232A:052F', '232A:039D', '232A:0283', '24BC:034B', '232A:07C9', '26C9:0BD2', '26C9:0B53'
COLOUR_PRINT, BITS = '232A:041B', '24BC:0259'


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    ss = bytearray(st['ss'])
    regions = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []
    stack = []
    far = name == '15FA'
    bp = START - 2 * len(args) - (4 if far else 2) - 2          # the frame pointer of the routine (the call pushes the return address, `enter`/`push bp` the old bp)

    def word(at):
        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8

    def put(at, value):
        ss[at & 0xFFFF] = value & 0xFF
        ss[(at + 1) & 0xFFFF] = value >> 8 & 0xFF

    def stack_word(at):
        return ss[at & 0xFFFF] | ss[(at + 1) & 0xFFFF] << 8

    def arg(k):
        """The word the routine is pushed, counted from the last (k = 0) up."""
        return stack_word(bp + 4 + 2 * k)

    def signed(v):
        return (v & 0xFF) - ((v & 0x80) << 1)

    def region(at):
        """The bytes of the region the far pointer at `at` holds, and its offset."""
        return regions[SEGMENTS[word(at + 2)]], word(at)

    def push(*words):
        stack.extend(w & 0xFFFF for w in words)

    def call(callee):
        """A callee: it pops its words off the stack (they are recorded), its answer (AX) comes from the script; a long answer's DX is in `effects`."""
        count = POPS[callee]
        assert len(stack) >= count, callee          # a callee pops only the words the routine has pushed
        calls.append((callee, *stack[len(stack) - count:]))
        del stack[len(stack) - count:]
        answer = queue[callee].pop(0)
        if isinstance(answer, tuple):
            return answer[0] & 0xFFFF, answer[1]['dx'] & 0xFFFF
        return answer & 0xFFFF, None

    def table(base, index):
        """The byte of the table at `DS:base` (the index a 16-bit word, wrapped)."""
        return ds[(base + index) & 0xFFFF]

    def done(value):
        return value, calls, {'ds': ds, 'regions': regions, 'ss': ss}

    def panel(a):
        """`8D6F(id)`: the strings and bars the panel writes over the template, in the order of the code; the AX the routine leaves."""
        buffer1, buffer2 = bp - 0x10C, bp - 0x20C
        buf_seg, buf_off = word(BUF + 2), word(BUF)

        def text(fn, row, col):
            push(row, col, DS_SEG, BUF)
            call(fn)

        def number(hi, lo, fn, row, col):
            """`07C9(hi:lo)` writes the decimal number into the string at `ss:buffer1` (pushed before), `fn` prints that string at the cell."""
            push(hi, lo)
            call(NUMBER)
            text(fn, row, col)

        def drawn(base, colour, length):
            """A bar: `24BC:034B(the panel's segment, its offset + base, colour, length)`."""
            push(buf_seg, buf_off + base, colour, length)
            call(BAR)

        def half(value):
            """`(value + 1) / 2` as `cwd; idiv 2` does it: signed, truncated toward zero, a word."""
            return int((value + 1) / 2) & 0xFFFF

        def high(value):
            """`cwde; cdq`: the high word of a signed byte."""
            return 0xFFFF if value & 0x80 else 0

        def label(base, index, row, col):
            """The 16-byte word `DS:8A0C + 16 * (the table byte at DS:base + index)` printed at the cell."""
            push(DS_SEG, (table(base, index) << 4) + 0x8A0C)
            text(PRINT, row, col)

        def bit(number_, col):
            """`24BC:0259(bit, status byte)` and, when it answers a nonzero AL, the tick at the column."""
            push(number_, p15(0xB))
            answer = call(BITS)[0]
            if answer & 0xFF:
                push(CS_SEG, 0x8D6D)
                text(PRINT, col, 0x35)
            return answer

        push(DS_SEG, 0x6734, DS_SEG, BUF)
        ax = call(WORD)[0]
        if a == 0:
            return done([ax & 0xFF00 | 1])
        rows8, base8 = region(ROWS8_AT)
        off8 = (base8 + (a << 3)) & 0xFFFF
        rows15, base15 = region(ROWS15_AT)
        off15 = (base15 + 15 * a) & 0xFFFF
        put(bp - 8, off8)
        put(bp - 6, word(ROWS8_AT + 2))
        put(bp - 0xC, off15)
        put(bp - 0xA, word(ROWS15_AT + 2))

        def p8(k):
            return rows8[(off8 + k) & 0xFFFF]

        def p15(k):
            return rows15[(off15 + k) & 0xFFFF]

        def word15(k):
            return p15(k) | p15(k + 1) << 8

        initials, base_init = region(INIT_AT)
        countries, base_country = region(COUNTRY_AT)
        # the header: the initial and the surname (2, 3 and 2, 5), the position (3, 8), the country (4, 11), the age (2, 23), the wage (4, 47), the height (4, 34, 4, 37), the retirement (11, 32)
        push(a, p8(6))
        colour = call('1B55:724A')[0]
        push(colour, SS_SEG, buffer1, a & 0xFF00 | initials[(base_init + a) & 0xFFFF])
        call('26C9:0C6F')
        push(2, 3, DS_SEG, BUF)
        call(COLOUR_PRINT)
        push(SS_SEG, buffer1, a)
        call('1B55:44DC')
        text(PRINT, 2, 5)
        push(DS_SEG, 0x13 * p8(6) + 0x8724)
        text(PRINT, 3, 8)
        push(DS_SEG, (countries[(base_country + a) & 0xFFFF] << 4) + 0x9A2C)
        text(PRINT, 4, 0xB)
        push(SS_SEG, buffer1)
        number(0, p8(1), PRINT, 2, 0x17)
        push(SS_SEG, buffer1, p15(9))
        lo, hi = call('1B55:483C')
        number(hi, lo, PRINT, 4, 0x2F)
        push(SS_SEG, buffer1, a)
        height = call('1B55:4DC2')[0]
        number(0, height // 12, PRINT, 4, 0x22)
        push(SS_SEG, buffer1, a)
        height = call('1B55:4DC2')[0]
        number(0, height % 12, PRINT_END, 4, 0x25)
        if p8(1) >= p8(2) + 5:
            push(CS_SEG, 0x8D54)
            text(PRINT, 0xB, 0x20)
        # the four condition words: confidence (6), fitness (7), energy (8), hardness (9)
        push(high(p15(6)), signed(p15(6)) & 0xFFFF, 0, 0x20)
        index = call('24BC:04FA')[0]
        label(0x935B, index, 6, 0xE)
        label(0x93A0, 0 if p15(8) == 0 else signed(p15(7)), 7, 0xE)
        label(0x93C2, signed(p15(8)), 8, 0xE)
        push(a)
        label(0x937C, call('1B55:4E0C')[0] & 0xFF, 9, 0xE)
        # the bars of the four words
        if signed(p15(6)) < 0x20:
            drawn(0x33A, 0x70, half(signed(p15(6))))
        if p15(8) == 0:
            push(buf_seg, buf_off + 0x3DA, 0x40, high(p15(0xE)), signed(p15(0xE)) & 0xFFFF, 0, 0x10)
            length = call('24BC:04FA')[0]
            push(length)
            call(BAR)
        else:
            drawn(0x3DA, 0x70, half(signed(p15(7))))
        drawn(0x47A, 0x70, half(signed(p15(8))))
        push(buf_seg, buf_off + 0x51A, 0x70, a)
        length = call('1B55:4E0C')[0] & 0xFF
        push(length)
        call(BAR)
        # the contract (11, 19), the games remaining (12, 19), the first words of the row of the table (20, 19 and 21, 19)
        push(DS_SEG, p15(0xD) * 0xB + 0xBBC)
        text(PRINT, 0xB, 0x13)
        push(SS_SEG, buffer1)
        number(0, p15(0xC), PRINT, 0xC, 0x13)
        push(SS_SEG, buffer1)
        number(0, p15(4), PRINT_END, 0x14, 0x13)
        push(SS_SEG, buffer1)
        number(0, word15(0), PRINT_END, 0x15, 0x13)
        if p8(7) == 0:
            for row, lo in ((0x14, p15(5)), (0x15, word15(2))):
                push(SS_SEG, buffer2, CS_SEG, 0x8D69)
                call(COPY)
                push(SS_SEG, buffer1, 0, lo)
                call(NUMBER)
                call(APPEND)
                push(CS_SEG, 0x8D6B)
                call(APPEND)
                text(PRINT_END, row, 0x1B)
        else:
            push(SS_SEG, buffer1)
            number(0, p15(5), PRINT_END, 0x14, 0x1B)
            push(SS_SEG, buffer1)
            number(0, word15(2), PRINT_END, 0x15, 0x1B)
        push(p8(7), p15(5), p15(4), 0x14, 0x22)
        call('1998:0B9E')
        push(p8(7), word15(2), word15(0), 0x15, 0x22)
        call('1998:0B9E')
        push(a, 0x17, 0xA)
        call('1B55:4C4A')
        # the foot (6, 42) and the leadership (7, 42) and its bar
        push(a)
        foot = signed(call('1B55:4E81')[0])
        push(DS_SEG, 6 * foot + 0xBB0)
        text(PRINT_END, 6, 0x2A)
        push(a)
        label(0x93E4, call('1B55:4EBF')[0], 7, 0x2A)
        push(buf_seg, buf_off + 0x412, 0x70, a)
        leadership = call('1B55:4EBF')[0]
        push((leadership * 10 & 0xFFFF) >> 3)
        call(BAR)
        push(a)
        call('0AB9:8B0B')
        # the club's name (2, 32); the first position and the value of a player over 17
        push(p8(0), 2, 0x20)
        call('1B55:0EE3')
        if p8(1) > 0x11:
            push(a, p8(7))
            colour = call('1B55:724A')[0]
            push(colour, DS_SEG, 0x13 * p8(7) + 0x8724, 3, 0x23, DS_SEG, BUF)
            call(COLOUR_PRINT)
            push(a, p8(6))
            colour = call('1B55:724A')[0]
            push(colour, SS_SEG, buffer1, a)
            lo, hi = call('1B55:485D')
            push(hi, lo)
            call('1B55:0F95')
            push(0xC, 0x26, DS_SEG, BUF)
            call(COLOUR_PRINT)
        # the status ticks
        ds[0xDD64] = 0xE
        ds[0xDD65] = 0
        bit(4, 0xE)
        bit(8, 0xF)
        bit(2, 0x10)
        if p15(8) == 0:
            push(CS_SEG, 0x8D6D)
            text(PRINT, 0x11, 0x35)
        bit(3, 0x13)
        bit(5, 0x14)
        bit(6, 0x15)
        push(1, p15(0xB))
        ax = call(BITS)[0]
        if not ax & 0xFF:
            push(DS_SEG, 0x3EB0, DS_SEG, BUF)
            ax = call(WORD)[0]
        if ds[0xD18] == 0:
            return done([ax])
        shown = int(p8(0) == word(0xD6E6))
        ax = word(shown * 10 + 0xCF5E)
        if ax == a:
            push(DS_SEG, 0x1D38, DS_SEG, BUF)
            ax = call(WORD)[0]
        if ds[0xD075] != 0:
            return done([ax])
        push(a, word(CLUB62_AT + 2), word(CLUB62_AT) + 0x3E * p8(0) - 0x3E)
        count = call('1B55:5C6E')[0]
        put(bp - 4, count)
        if count >= 0xC:
            push(3, p15(0xB))
            ax = call(BITS)[0]
            if not ax & 0xFF:
                return done([ax])
        push(DS_SEG, 0x6358, DS_SEG, BUF)
        call(WORD)
        shown = int(p8(0) == word(0xD6E6))
        value = word(shown * 0x28 + 2 * count + 0xD146) - 0x37 & 0xFFFF
        if (value + 0x8000 & 0xFFFF) - 0x8000 > 0x1388:
            value = value - 0x2710 & 0xFFFF
        put(bp - 2, value)
        push(value, 0x17, 0x29)
        return done([call('1B55:4D0C')[0]])

    def loop():
        """`15FA()`: for the clubs 1 ... 176 with no fixture that week, for the slots 1 ... 20 of the squad: a player with `p15[8] = 0` for whom `13F9` answers a nonzero AL gets `p15[8] := p15[7]`."""
        rec, base_rec = region(REC_AT)
        calendar, base_calendar = region(FIX_AT)
        clubs, base_clubs = region(CLUB62_AT)
        rows15, base15 = region(ROWS15_AT)
        ax = 0
        week = 3 * rec[base_rec]
        for club in range(1, 0xB1):
            put(bp - 4, club)
            ax = club * 0xAE & 0xFFFF
            if calendar[(base_calendar + ax + week - 0xB0) & 0xFFFF] == 0:
                squad = (base_clubs + 0x3E * club - 0x3E) & 0xFFFF
                put(bp - 8, squad)
                put(bp - 6, word(CLUB62_AT + 2))
                for slot in range(1, 0x15):
                    put(bp - 2, slot)
                    ax = 2 * slot
                    player = clubs[(squad + ax - 2) & 0xFFFF] | clubs[(squad + ax - 1) & 0xFFFF] << 8
                    if player == 0:
                        continue
                    ax = player * 15 & 0xFFFF
                    row = (base15 + ax) & 0xFFFF
                    put(bp - 0xC, row)
                    put(bp - 0xA, word(ROWS15_AT + 2))
                    if rows15[(row + 8) & 0xFFFF] != 0:
                        continue
                    push(player)
                    ax = call('1998:13F9')[0]
                    if not ax & 0xFF:
                        continue
                    rows15[(row + 8) & 0xFFFF] = rows15[(row + 7) & 0xFFFF]
                    ax = ax & 0xFF00 | rows15[(row + 8) & 0xFFFF]
        return done([ax, week & 0xFFFF])

    def setter(frame, index, count):
        """`20B1(count, index, frame)`: the club number is the word at `ss:frame + 6` (the caller's argument); the state record's byte `+0x2F + 4 * level + index` gets its low byte and `+0x43 + ...` the count's."""
        club = stack_word(frame + 6)
        clubs, base_clubs = region(CLUB62_AT)
        record = (base_clubs + 0x3E * club - 0x3E) & 0xFFFF
        put(bp - 4, record)
        put(bp - 2, word(CLUB62_AT + 2))
        level = signed(clubs[(record + 0x37) & 0xFFFF]) << 2 & 0xFFFF
        rec, base_rec = region(REC_AT)
        rec[(base_rec + level + index + 0x2F) & 0xFFFF] = ss[(frame + 6) & 0xFFFF]
        rec[(base_rec + level + index + 0x43) & 0xFFFF] = count & 0xFF
        return done([level, index])

    def match(winner, loser, venue, loser_venue):
        """`223F(winner, loser, venue, loser_venue, _)`: the streak counters of the two clubs, the winner's row of the league table and the loser's, and the winner's club record."""
        form, base_form = region(FORM_AT)
        table12, base12 = region(T12_AT)
        clubs, base_clubs = region(CLUB62_AT)

        def counter(club, at, step):
            """`inc` or `mov 0` of the byte `at` of the 46-byte form entry of `club`."""
            cell = (base_form + 0x2E * club + at) & 0xFFFF
            form[cell] = (form[cell] + 1 & 0xFF) if step else 0

        counter(winner, -0x21, True)
        counter(winner, -0x1B, True)
        counter(winner, -0x1D, False)
        counter(winner, -0x1F, False)
        counter(loser, -0x1F, True)
        counter(loser, -0x1D, True)
        counter(loser, -0x21, False)
        counter(loser, -0x1B, False)
        cell = (base12 + 12 * winner + venue - 0xB) & 0xFFFF
        table12[cell] = table12[cell] + 1 & 0xFF
        cell = (base12 + 12 * winner - 0xB) & 0xFFFF
        table12[cell] = table12[cell] + ds[0xDCE0] & 0xFF
        cell = (base_clubs + 0x3E * winner - 9) & 0xFFFF
        clubs[cell] = clubs[cell] + 2 & 0xFF
        cell = (base12 + 12 * loser + loser_venue - 7) & 0xFFFF
        table12[cell] = table12[cell] + 1 & 0xFF
        return done([12 * loser & 0xFFFF, loser_venue])

    if name == '8D6F':
        return panel(arg(0))
    if name == '15FA':
        return loop()
    if name == '20B1':
        return setter(arg(0), arg(1), arg(2))
    if name == '223F':
        return match(arg(4), arg(3), arg(2), arg(1))
    raise KeyError(name)
