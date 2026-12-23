"""T500: the rules of nine routines of the library segment `24BC`: the mouse (`092B` sets the driver up and the record, `098F` polls it and turns it into a key code), the BIOS cursor (`0D5F`), the printer test (`126D`), the file
create/open by name (`12CD` create with a retry, `1304` create and test, `1389` open with a loading note), the current-drive test (`13FA`) and the allocator (`1485`) (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed (`092B(rec)`, `098F(rec)`: a far pointer each (segment, offset); `0D5F(row, column)`; `126D()`; `12CD(name)`, `1304(name)`: a far pointer to a Pascal string;
`1389(name, ptr, word)`; `13FA()`; `1485(var ptr, size)`); `st` {'ds': the 64 KiB data segment, 'regions': the regions the routine uses (oracle.ENTRIES), 'ss': the 64 KiB stack segment with the arguments pushed,
'regs': the registers at the entry (AX BX CX DX SI DI ES)}; `script` {the callee's name: the answers (AX, or a tuple: oracle.EFFECTS)}. A callee call is (its name, the words it reads in the order pushed; the record words or AX it
also reads, `SNAP`): the model keeps the stack of the words the routine pushes, a callee takes the last words it pops (`POPS`). It returns (the registers [AX, BX, CX, DX, SI, DI, ES]; None when it never returns, the calls made in
order, the state after). What the callees do is not modelled.
"""
START = 0xFFF0
DS_SEG = 0x2864             # the data segment's paragraph (`mov bx, ds`)
SS_SEG = 0x9000             # the stack segment's paragraph (`push ss`, `mov bx, ss`)
CS_SEG = 0x24BC             # the code segment of the routines (`push cs`: the strings in the code segment)
SEGMENTS = {0x4000: 'rec', 0x5000: 'tick', 0x6000: 'src'}
TICK_AT = 0xDE26            # DS:DE26, the far pointer to the clock longword
KEY_AT = 0xDE8C             # DS:DE8C, the key code a click or a pointer position gives (a word)
DELAY_AT = 0xE0DA           # DS:E0DA, the byte that scales the repeat delay
IOERR_AT = 0xDF02           # DS:DF02, the word the file calls leave (0 = done, 0x98 = drive not ready)
VERBOSE_AT = 0xA3F1         # DS:A3F1, the byte that turns the loading note on
POPS = {                    # the words each stubbed callee pops (its `ret n`: n / 2)
    '26B8:00B2': 3, '26B8:00A7': 2, '24BC:08E5': 4, '24BC:08C0': 4, '24BC:0259': 2, '24BC:066F': 2, '24BC:10A4': 3, '24BC:12CD': 2, '24BC:1341': 2, '26C9:0B53': 2, '26C9:0BD2': 2, '24BC:0637': 2,
    '24BC:11E1': 3, '24BC:1054': 0, '26C9:0303': 0, '24BC:039D': 3, '26C9:0116': 0, '26C9:028A': 1, '24BC:0222': 4,
}
SNAP = {'26B8:00B2': 'rec', '26B8:00A7': 'rec', '26C9:0116': 'ax'}     # what else a stub reads: the four first words of the register record, AX
EFFECTS = {
    '26B8:00B2': ('R0', 'R1', 'R2', 'R3', 'FLAGS'), '26B8:00A7': ('R0', 'R1', 'R2', 'R3', 'FLAGS'), '24BC:10A4': ('AX', 0xDF02), '24BC:12CD': ('AX', 0xDF02), '26C9:0303': ('AX', 'DX'), '26C9:028A': ('AX', 'DX'),
}
INTR, DOS, RANGE, MOVE, BIT, MESSAGE, CREATE, MAKE, OPEN = '26B8:00B2', '26B8:00A7', '24BC:08E5', '24BC:08C0', '24BC:0259', '24BC:066F', '24BC:10A4', '24BC:12CD', '24BC:1341'
ASSIGN, APPEND, SHOW, SEEK, FLUSH = '26C9:0B53', '26C9:0BD2', '24BC:0637', '24BC:11E1', '24BC:1054'
AVAIL, ASK, HALT, GETMEM, FILL = '26C9:0303', '24BC:039D', '26C9:0116', '26C9:028A', '24BC:0222'
REGISTERS = ('AX', 'BX', 'CX', 'DX', 'SI', 'DI', 'ES')


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    ss = bytearray(st['ss'])
    regions = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    reg = dict(st['regs'])
    calls = []
    stack = []
    bp = START - 2 * len(args) - 6          # the frame pointer of the routine (the far call pushes the return address, `enter` or `push bp` the old bp)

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
        if SNAP.get(callee) == 'ax':
            words = words + [reg['AX']]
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
                elif target == 'DX':
                    reg['DX'] = value & 0xFFFF
                elif target == 'FLAGS':
                    setw(ss, base + 0x12, value)
                    ax = value
                elif isinstance(target, int):
                    setw(ds, target, value)
                else:
                    setw(ss, base + 2 * int(target[1]), value)
            answer = ax
        reg['AX'] = answer & 0xFFFF
        return reg['AX']

    def done():
        return [reg[k] for k in REGISTERS], calls, {'ds': ds, 'regions': regions, 'ss': ss}

    def never():
        return None, calls, {'ds': ds, 'regions': regions, 'ss': ss}

    def record():
        """The table and the offset of the far pointer pushed last (offset: `bp + 6`, segment: `bp + 8`)."""
        reg['ES'] = arg(1)
        return regions[SEGMENTS[arg(1)]], arg(0)

    def tick():
        """`les di, [DE26]; mov ax, es:[di]; mov dx, es:[di + 2]`: the clock longword: AX is the low word, DX the high."""
        table, at = regions[SEGMENTS[word(ds, TICK_AT + 2)]], word(ds, TICK_AT)
        reg['AX'], reg['DX'] = word(table, at), word(table, at + 2)

    def copy_string(seg, off, buf):
        """The Pascal string at the far pointer, cut to 0x50 bytes, into the frame at `buf`: the length byte and the bytes; BX takes the data segment, CX is spent, SI ends after the bytes read (AX takes CX, which the next call overwrites)."""
        src = regions[SEGMENTS[seg]]
        n = min(src[off & 0xFFFF], 0x50)
        ss[buf & 0xFFFF] = n
        for k in range(n):
            ss[buf + 1 + k & 0xFFFF] = src[off + 1 + k & 0xFFFF]
        reg['BX'], reg['CX'], reg['ES'] = DS_SEG, 0, SS_SEG
        reg['SI'] = off + 1 + n & 0xFFFF

    def init_mouse():
        """`092B(rec)`: the driver's reset (INT 33h, AX = 0); the record's byte 7 says it is installed (AX came back 0xFFFF), byte 4 the button count (BX), the pointer range and position are set, the clock is stamped in bytes 0 to 3
        and the state byte 5 is cleared."""
        local = bp - 0x14
        setw(ss, local, 0)
        push(0x33, SS_SEG, local)
        call(INTR)
        table, at = record()
        table[at + 7 & 0xFFFF] = 1 if word(ss, local) == 0xFFFF else 0
        table[at + 4 & 0xFFFF] = ss[local + 2]
        push(0, 0x1DF, 0, 0x27F)
        call(RANGE)
        push(0x64, 0x64, arg(1), arg(0))
        call(MOVE)
        tick()
        setw(table, at, reg['AX'])
        setw(table, at + 2, reg['DX'])
        table[at + 5 & 0xFFFF] = 0
        reg['DI'] = at
        return done()

    def poll_mouse():
        """`098F(rec)`: nothing unless byte 7 says the driver is there; INT 33h AX = 3 gives BX buttons, CX x, DX y. A new button state is a fresh press (byte 5 := buttons, byte 6 := 5); the same state is a repeat once
        the clock is more than byte 6 * DS:E0DA past the stamp (the product is a 16-bit signed number); a repeat resets byte 6 to 1. A pressed button 1, 2 or 3 that is fresh or repeated gives the key code 2, 1 or 0x20 in
        DS:DE8C; else the position gives 7 (x < 0x46), 8 (x > 0x82), 5 (y < 0x50) or 6 (y > 0x78); a key code resets the pointer to (0x64, 0x64) and stamps the clock."""
        table, at = record()
        reg['DI'] = at
        if table[at + 7 & 0xFFFF] == 0:
            return done()
        local = bp - 0x14
        setw(ss, local, 3)
        push(0x33, SS_SEG, local)
        call(INTR)
        buttons, x, y = word(ss, local + 2), word(ss, local + 4), word(ss, local + 6)
        if table[at + 5 & 0xFFFF] == buttons:
            reg['AX'] = ds[DELAY_AT] * table[at + 6 & 0xFFFF]
            reg['DX'] = 0xFFFF if reg['AX'] & 0x8000 else 0
            reg['CX'], reg['BX'] = reg['AX'], reg['DX']
            tick()
            low = reg['AX'] - word(table, at)
            reg['AX'] = low & 0xFFFF
            reg['DX'] = reg['DX'] - word(table, at + 2) - (low < 0) & 0xFFFF
            fresh = 1 if above(reg['DX'], reg['AX'], reg['BX'], reg['CX']) else 0
            ss[bp - 0x17] = fresh
            if fresh:
                table[at + 6 & 0xFFFF] = 1
        else:
            fresh = ss[bp - 0x17] = 1
            table[at + 5 & 0xFFFF] = buttons & 0xFF
            table[at + 6 & 0xFFFF] = 5
        for button, key in ((1, 2), (2, 1), (3, 0x20)):
            push(button, buttons)
            if call(BIT) & 0xFF and fresh:
                code = key
                break
        else:
            if x < 0x46:
                code = 7
            elif x > 0x82:
                code = 8
            elif y < 0x50:
                code = 5
            elif y > 0x78:
                code = 6
            else:
                return done()
        setw(ds, KEY_AT, code)
        push(0x64, 0x64, arg(1), arg(0))
        call(MOVE)
        tick()
        setw(table, at, reg['AX'])
        setw(table, at + 2, reg['DX'])
        return done()

    def cursor():
        """`0D5F(row, column)`: INT 10h, AH = 2, BH = 0, DH = the low byte of the first word pushed, DL = that of the last."""
        local = bp - 0x14
        ss[bp - 0x13] = 2
        ss[bp - 0x11] = 0
        ss[bp - 0xD] = arg(1) & 0xFF
        ss[bp - 0xE] = arg(0) & 0xFF
        push(0x10, SS_SEG, local)
        call(INTR)
        reg['DI'] = local
        return done()

    def printer():
        """`126D()`: INT 17h, AH = 2, DX = 0 (the first printer): the status byte (AH) says not ready ("printer not ready") when bit 7 is clear or bit 6 or bit 5 is set, else off line (bit 3: "printer off line"), else the answer is 1."""
        ss[bp - 1] = 0
        ss[bp - 0x15] = 2
        setw(ss, bp - 0x10, 0)
        push(0x17, SS_SEG, bp - 0x16)
        call(INTR)
        reg['DI'] = bp - 0x16
        status = ss[bp - 0x15]
        if not status & 0x80 or status & 0x40 or status & 0x20:
            reg['DI'] = 0x124A
            push(CS_SEG, reg['DI'])
            call(MESSAGE)
        elif status & 8:
            reg['DI'] = 0x125C
            push(CS_SEG, reg['DI'])
            call(MESSAGE)
        else:
            ss[bp - 1] = 1
        set_al(ss[bp - 1])
        return done()

    def create():
        """`12CD(name)`: the name (a Pascal string, cut to 0x50) is passed to `10A4` with AX = 0x3C00 (DOS create); while `DS:DF02` is 0x98 (drive not ready) the call is made again."""
        buf = bp - 0x52
        copy_string(arg(1), arg(0), buf)
        reg['DI'] = buf
        while True:
            push(SS_SEG, buf, 0x3C00)
            call(CREATE)
            if word(ds, IOERR_AT) != 0x98:
                return done()
            if not queue.get(CREATE):
                return never()

    def make():
        """`1304(name)`: `12CD` on the cut name; the answer is 1 when `DS:DF02` is 0, else 0."""
        buf = bp - 0x52
        copy_string(arg(1), arg(0), buf)
        reg['DI'] = buf
        push(SS_SEG, buf)
        call(MAKE)
        ss[bp - 1] = 1 if word(ds, IOERR_AT) == 0 else 0
        set_al(ss[bp - 1])
        return done()

    def open_file():
        """`1389(name, ptr, word)`: the name (cut to 0x50) is opened by `1341` (DOS open for read and write); when it fails the answer is 0; else, when `DS:A3F1` is not 0, the note 'loading ' + the name is shown, then `11E1(ptr, word)`
        and `1054()` are called and the answer is 1."""
        buf = bp - 0x52
        copy_string(arg(4), arg(3), buf)
        ss[bp - 1] = 0
        reg['DI'] = buf
        push(SS_SEG, buf)
        if call(OPEN) & 0xFF:
            if ds[VERBOSE_AT]:
                push(SS_SEG, bp - 0x152, CS_SEG, 0x1380)
                call(ASSIGN)
                push(SS_SEG, buf)
                call(APPEND)
                call(SHOW)
            reg['ES'], reg['DI'] = arg(2), arg(1)
            push(arg(2), arg(1), arg(0))
            call(SEEK)
            ss[bp - 1] = 1
            call(FLUSH)
        set_al(ss[bp - 1])
        return done()

    def drive():
        """`13FA()`: DOS function 0x19 (the current drive): the answer is 1 when the drive number (AL) is below 2 (A: or B:)."""
        ss[bp - 0x15] = 0x19
        push(SS_SEG, bp - 0x16)
        call(DOS)
        reg['DI'] = bp - 0x16
        ss[bp - 1] = 1 if ss[bp - 0x16] < 2 else 0
        set_al(ss[bp - 1])
        return done()

    def allocate():
        """`1485(var ptr, size)`: `0303()` (the largest free block) against the size: the word (the size's high byte with 1 in the low byte when the size is larger, taking the block's high word as signed) goes with the message 'Out of memory'
        to `039D`; when that answers non-zero `0116` (the stop, AX = 0) is called; `028A(size)` gives the block, its address is stored in the variable and the block is cleared by `0222(address, size, 0)`."""
        call(AVAIL)
        reg['CX'], reg['BX'] = reg['AX'], reg['DX']
        size = arg(0)
        reg['DX'] = 0
        reg['AX'] = size
        set_al(1 if above(reg['DX'], reg['AX'], reg['BX'], reg['CX']) else 0)
        push(reg['AX'], CS_SEG, 0x1477)
        if call(ASK) & 0xFF:
            reg['AX'] = 0
            call(HALT)
        push(size)
        call(GETMEM)
        table, at = regions[SEGMENTS[arg(2)]], arg(1)
        setw(table, at, reg['AX'])
        setw(table, at + 2, reg['DX'])
        reg['ES'], reg['DI'] = reg['DX'], reg['AX']
        push(reg['ES'], reg['DI'], size, 0)
        call(FILL)
        return done()

    return {'092B': init_mouse, '098F': poll_mouse, '0D5F': cursor, '126D': printer, '12CD': create, '1304': make, '1389': open_file, '13FA': drive, '1485': allocate}[name]()
