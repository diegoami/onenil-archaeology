"""T504: the rules of twelve routines of the library segment `24BC`: the timer-tick handler (`18FF`: it counts down the delay word `DS:E0D8` and the BIOS clock longword, entered at its register saves `18F7`), the interrupt vector set or
restore (`194F`), the timer-rate set (`197C`), the timer reset (`1991`), the wait (`19A6`), the text mode (`19ED`), the palette set-up (`1A45`, `1AB7`, `1AD5`) and the VGA graphics-controller writes (`1B08`, `1B1C`, `1B30`) (a model,
checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed (`194F(flag)`, `197C(rate)`, `19A6(count)`, `1AD5(ptr)`: a far pointer (segment, offset), `1B08(v)`, `1B1C(v)`, `1B30(row, rows, fill)`; the handler `18FF` is given the three
words an interrupt pushes: flags, cs, ip); `st` {'ds': the 64 KiB data segment, 'regions': the regions the routine uses (oracle.ENTRIES), 'ss': the 64 KiB stack segment with the arguments pushed, 'regs': the registers at the entry
(AX BX CX DX SI DI ES DS BP)}; `script` {the callee's name: the answers (AX, or a tuple: oracle.EFFECTS)}. A callee call is (its name, the words it reads in the order pushed; the record words it also reads, `SNAP`), a port
write is ('OUT', port, value): the model keeps the stack of the words the routine pushes, a callee takes the last words it pops (`POPS`). It returns (the registers [AX, BX, CX, DX, SI, DI, ES, DS, BP] and, for the handler, the flags;
None when it never returns, the calls made in order, the state after). What the callees do is not modelled.
"""
START = 0xFFF0
DS_SEG = 0x2864             # the data segment's paragraph (`mov ax, 0x2864; mov ds, ax` in the handler)
SS_SEG = 0x9000             # the stack segment's paragraph (`push ss`)
CS_SEG = 0x24BC             # the code segment of the routines (`mov ax, 0x24bc`: the handler's address `24BC:18F7`)
SEGMENTS = {0x5000: 'tick'}
TICK_AT = 0xDE26            # DS:DE26, the far pointer to the clock longword
VEC_OFF_AT, VEC_SEG_AT = 0xE0D4, 0xE0D6         # the saved timer vector (the offset, the segment)
COUNT_AT = 0xE0D8           # the word the handler counts down
PHASE_AT = 0xA4CC           # the word the handler counts the ticks in (1 to 0x40)
DELAY_AT = 0xE0DA           # the byte that scales the wait
VIDEO_AT = 0xA528           # the word that holds the video segment (it is stored twice, as the segment of two far pointers)
MODE_AT = 0xE0DE            # the byte that says the screen is a linear 320-byte-line one
BUFFER_AT = 0xE0E0          # the far pointer to the screen buffer (the offset, the segment at +2)
WIDTH_AT = 0xE0DC           # the planar line width
POPS = {                    # the words each stubbed callee pops (its `ret n`: n / 2)
    '26B8:0094': 3, '26B8:00B2': 3, '24BC:0C58': 0, '24BC:0D5F': 2, '24BC:01C2': 5, '24BC:1AD5': 2, '24BC:0222': 4,
}
SNAP = {'26B8:00B2': 'rec'}     # what else a stub reads: the four first words of the register record
EFFECTS = {
    '26B8:00B2': ('R0', 'R1', 'R2', 'R3', 'FLAGS'), '24BC:0C58': ('AX', 'TICK'),
}
SETVEC, INTR, KEY, CURSOR, MOVE, PALETTE, FILL = '26B8:0094', '26B8:00B2', '24BC:0C58', '24BC:0D5F', '24BC:01C2', '24BC:1AD5', '24BC:0222'
REGISTERS = ('AX', 'BX', 'CX', 'DX', 'SI', 'DI', 'ES', 'DS', 'BP')
KINDS = {'18FF': 'handler', '194F': 'near'}


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    ss = bytearray(st['ss'])
    regions = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    reg = dict(st['regs'])
    calls = []
    stack = []
    kind = KINDS.get(name, 'far')
    bp = START - 2 * len(args) - (4 if kind == 'near' else 6)          # the frame pointer of the routine (the call pushes the return address, `enter` or `push bp` the old bp)
    if kind == 'handler':
        bp = START - 6 - 18                                           # the interrupt pushes 3 words, the handler 8 saves and bp

    def word(table, at):
        return table[at & 0xFFFF] | table[(at + 1) & 0xFFFF] << 8

    def setw(table, at, value):
        table[at & 0xFFFF] = value & 0xFF
        table[(at + 1) & 0xFFFF] = value >> 8 & 0xFF

    def arg(k):
        """The word the far routine is pushed, counted from the last (k = 0) up (the return address is 4 bytes)."""
        return word(ss, bp + 6 + 2 * k)

    def above(hi, lo, other_hi, other_lo):
        """`cmp hi, other_hi` signed, then `cmp lo, other_lo` unsigned when the high words are equal: the 32-bit signed order."""
        return ((hi ^ 0x8000, lo) > (other_hi ^ 0x8000, other_lo))

    def set_al(value):
        reg['AX'] = reg['AX'] >> 8 << 8 | value

    def push(*words):
        stack.extend(w & 0xFFFF for w in words)

    def out(port, value):
        calls.append(('OUT', port, value))

    def clock():
        """`les di, [DE26]`: the table and the offset of the clock longword."""
        return regions[SEGMENTS[word(ds, TICK_AT + 2)]], word(ds, TICK_AT)

    def call(callee):
        """A callee: it pops its words off the stack (they are recorded), its answer comes from the script (0 when the script has no more); a tuple answer also sets what `EFFECTS` names."""
        n = POPS[callee]
        assert len(stack) >= n, callee          # a callee pops only the words the routine has pushed
        words = stack[len(stack) - n:]
        del stack[len(stack) - n:]
        if SNAP.get(callee) == 'rec':
            base = words[-1]
            assert words[-2] == SS_SEG
            words = words + [word(ss, base + 2 * i) for i in range(4)]
        calls.append((callee, *words))
        if len(calls) // len(ds):
            raise OverflowError('a loop that does not end')
        answer = queue[callee].pop(0) if queue.get(callee) else 0
        if isinstance(answer, tuple):
            ax = 0
            for target, value in zip(EFFECTS[callee], answer):
                if value is None:
                    continue
                if target == 'AX':
                    ax = value
                elif target == 'TICK':
                    table, at = clock()
                    total = word(table, at + 2) << 16 | word(table, at)
                    total += value
                    setw(table, at, total)
                    setw(table, at + 2, total >> 16)
                elif target == 'FLAGS':
                    setw(ss, base + 0x12, value)
                    ax = value
                else:
                    setw(ss, base + 2 * int(target[1]), value)
            answer = ax
        reg['AX'] = answer & 0xFFFF
        return reg['AX']

    def done():
        regs = [reg[k] for k in REGISTERS]
        if kind == 'handler':
            regs.append(word(ss, START - 2))          # the flags the interrupt pushed (`iret` pops them)
        return regs, calls, {'ds': ds, 'regions': regions, 'ss': ss}

    def never():
        return None, calls, {'ds': ds, 'regions': regions, 'ss': ss}

    def handler():
        """`18FF` (entered at `18F7`): the registers are saved on the stack (AX BX CX DX SI DI DS ES, then bp) and restored, `iret` returns with the flags the interrupt pushed. The word `DS:E0D8` counts down to 0. The word
        `DS:A4CC` counts 1 to 0x40: at 0x40 it is set back to 1 and nothing else is done; otherwise it is incremented and the clock longword (`DS:DE26` points at it) is decremented when it is positive as a signed 32-bit number."""
        for k, r in enumerate(('AX', 'BX', 'CX', 'DX', 'SI', 'DI', 'DS')):
            setw(ss, START - 6 - 2 - 2 * k, reg[r])
        setw(ss, START - 6 - 16, reg['ES'])
        setw(ss, bp, reg['BP'])
        count = word(ds, COUNT_AT)
        if count != 0:
            setw(ds, COUNT_AT, count - 1)
        phase = word(ds, PHASE_AT)
        if phase == 0x40:
            setw(ds, PHASE_AT, 1)
            return done()
        setw(ds, PHASE_AT, phase + 1)
        table, at = clock()
        low, high = word(table, at), word(table, at + 2)
        if high != 0 and high < 0x8000 or high == 0 and low != 0:
            total = (high << 16 | low) - 1
            setw(table, at, total)
            setw(table, at + 2, total >> 16)
        return done()

    def vector():
        """`194F(flag)` (near, `ret 2`): `26B8:0094(0x1C, far pointer)` sets the timer interrupt (INT 1Ch) vector: the handler `24BC:18F7` when the low byte of the word is not 0, else the saved vector (`DS:E0D6:E0D4`)."""
        if ss[bp + 4]:
            reg['DI'] = 0x18F7
            push(0x1C, CS_SEG, 0x18F7)
        else:
            push(0x1C, word(ds, VEC_SEG_AT), word(ds, VEC_OFF_AT))
        call(SETVEC)
        return done()

    def rate():
        """`197C(w)`: port 0x43 := 0x36 (the timer's channel 0, mode 3), then the low byte and the high byte of the word to port 0x40; AL is left with the high byte."""
        out(0x43, 0x36)
        out(0x40, ss[bp + 6])
        out(0x40, ss[bp + 7])
        set_al(ss[bp + 7])
        return done()

    def reset():
        """`1991()`: `197C(0xFFFF)` (the slowest rate, 18.2 ticks a second), `194F(0)` (the saved vector back), `DS:E0DA := 1`."""
        out(0x43, 0x36)
        out(0x40, 0xFF)
        out(0x40, 0xFF)
        push(0x1C, word(ds, VEC_SEG_AT), word(ds, VEC_OFF_AT))
        call(SETVEC)
        ds[DELAY_AT] = 1
        return done()

    def wait():
        """`19A6(n)`: the target is the clock longword plus (n * 18 * the byte DS:E0DA, cut to a word), kept in the frame (the 32-bit sum, the high word 0 added with the carry); the loop calls `0C58` (a key or a click): a non-zero
        AL ends it; else it ends when the clock is above the target as a signed 32-bit number."""
        scaled = arg(0) * 0x12 * ds[DELAY_AT] & 0xFFFF          # the word the `imul` leaves times the byte, the low word of the `mul` (the same number as the whole product modulo 0x10000)
        table, at = clock()
        reg['ES'], reg['DI'] = word(ds, TICK_AT + 2), at
        total = scaled + word(table, at)
        target_low, target_high = total & 0xFFFF, word(table, at + 2) + (total >> 16) & 0xFFFF
        reg['DX'] = target_high
        setw(ss, bp - 4, target_low)
        setw(ss, bp - 2, target_high)
        while True:
            if call(KEY) & 0xFF:
                return done()
            reg['AX'], reg['DX'] = word(table, at), word(table, at + 2)
            if above(reg['DX'], reg['AX'], target_high, target_low):
                return done()
            if not queue.get(KEY):
                return never()

    def text_mode():
        """`19ED()`: INT 10h with AX = 3 (80 by 25 text); `DS:DE1A` := 0 and `DS:DE1C` := `DS:A528` (a far pointer's offset and segment), the same pair into `DS:DE1E`/`DE20`; `0D5F(0x1A, 1)` (the cursor off the screen); the screen's
        geometry: `F872` := 0x19 (rows), `DE82` := 0x781, `E0DC` := 0x50 (the width), `F874` := 0x19, `F876` := 0x50."""
        local = bp - 0x14
        setw(ss, local, 3)
        push(0x10, SS_SEG, local)
        call(INTR)
        reg['DX'] = word(ds, VIDEO_AT)
        reg['DI'] = local
        setw(ds, 0xDE1A, 0)
        setw(ds, 0xDE1C, reg['DX'])
        setw(ds, 0xDE1E, 0)
        setw(ds, 0xDE20, reg['DX'])
        push(0x1A, 1)
        call(CURSOR)
        setw(ds, 0xF872, 0x19)
        setw(ds, 0xDE82, 0x781)
        setw(ds, WIDTH_AT, 0x50)
        setw(ds, 0xF874, 0x19)
        setw(ds, 0xF876, 0x50)
        return done()

    def palette_setup():
        """`1A45()`: three INT 10h calls (AX = 0x1002 with ES:DX = `DS:A4CE`: the 16 palette registers and the overscan; AX = 0x1201 with BL = 0x31: the default palette loading off; AX = 0x1013 with BX = 1: the colour page),
        `01C2(DS:A47C, DS:F575, 0x30)` (a copy of 0x30 bytes) and `1AD5(DS:F575)` (the 16 colour registers)."""
        local = bp - 0x14
        ss[bp - 0x13] = 0x10
        ss[local] = 2
        setw(ss, bp - 4, DS_SEG)
        setw(ss, bp - 0xE, 0xA4CE)
        push(0x10, SS_SEG, local)
        call(INTR)
        ss[bp - 0x13] = 0x12
        ss[bp - 0x12] = 0x31
        ss[local] = 1
        push(0x10, SS_SEG, local)
        call(INTR)
        ss[bp - 0x13] = 0x10
        ss[local] = 0x13
        ss[bp - 0x12] = 1
        ss[bp - 0x11] = 0
        push(0x10, SS_SEG, local)
        call(INTR)
        push(DS_SEG, 0xA47C, DS_SEG, 0xF575, 0x30)
        call(MOVE)
        reg['DI'] = 0xF575
        push(DS_SEG, 0xF575)
        call(PALETTE)
        return done()

    def palette_default():
        """`1AB7()`: INT 10h with AX = 0x1200, BL = 0x31 (default palette loading on)."""
        ss[bp - 0x13] = 0x12
        ss[bp - 0x12] = 0x31
        ss[bp - 0x14] = 0
        push(0x10, SS_SEG, bp - 0x14)
        reg['DI'] = bp - 0x14
        call(INTR)
        return done()

    def palette_set():
        """`1AD5(ptr)`: INT 10h with AX = 0x1012 (set a block of colour registers), BX = 0 (the first), CX = 0x10 (the count), ES:DX = the far pointer (the offset is the last word pushed); ES takes the pointer's segment."""
        ss[bp - 0x13] = 0x10
        ss[bp - 0x14] = 0x12
        reg['ES'] = arg(1)
        setw(ss, bp - 4, arg(1))
        setw(ss, bp - 0xE, arg(0))
        setw(ss, bp - 0x10, 0x10)
        setw(ss, bp - 0x12, 0)
        push(0x10, SS_SEG, bp - 0x14)
        reg['DI'] = bp - 0x14
        call(INTR)
        return done()

    def graphics(index):
        """`1B08(v)` and `1B1C(v)`: the VGA graphics controller (port 0x3CE takes the register's index: 0 the set/reset, 8 the bit mask) gets the low byte of the word at port 0x3CF; AL is that byte and DX 0x3CF."""
        out(0x3CE, index)
        out(0x3CF, ss[bp + 6])
        set_al(ss[bp + 6])
        reg['DX'] = 0x3CF
        return done()

    def fill_rows():
        """`1B30(row, rows, fill)`: the screen buffer (`DS:E0E0` far pointer) is filled by `0222(es, di, count, fill)`: when the byte `DS:E0DE` is not 0 (a linear screen of 320 bytes a line) from row * 320 for rows * 320 bytes
        with the word `fill`; else (a planar screen) the controller's bit mask is set to 0xFF and its set/reset to the low byte of `fill`, and the bytes are from row * `DS:E0DC` for rows * `DS:E0DC` bytes, the fill word 0."""
        if ds[MODE_AT]:
            offset = word(ds, BUFFER_AT) + arg(2) * 0x140 & 0xFFFF
            count = arg(1) * 0x140 & 0xFFFF
            fill = arg(0)
        else:
            out(0x3CE, 8)
            out(0x3CF, 0xFF)
            out(0x3CE, 0)
            out(0x3CF, ss[bp + 6])
            offset = word(ds, BUFFER_AT) + word(ds, WIDTH_AT) * arg(2) & 0xFFFF
            product = word(ds, WIDTH_AT) * arg(1)
            reg['DX'] = product >> 16
            count = product & 0xFFFF
            fill = 0
        reg['ES'], reg['DI'] = word(ds, BUFFER_AT + 2), offset
        push(reg['ES'], reg['DI'], count, fill)
        call(FILL)
        return done()

    return {'18FF': handler, '194F': vector, '197C': rate, '1991': reset, '19A6': wait, '19ED': text_mode, '1A45': palette_setup, '1AB7': palette_default, '1AD5': palette_set,
            '1B08': lambda: graphics(0), '1B1C': lambda: graphics(8), '1B30': fill_rows}[name]()
