"""T508: the rules of seven routines of the library segment `24BC`: the string draw of the linear screen (`1C96`), the string draw that chooses between the linear and the planar screen (`1CEC`), the video refresh switch (`1D87`),
the processor and video test (`1DDA`), the shut-down screen (`1E4F`), the exit procedure (`1E8A`) and the library's initialisation (`1EEE`) (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed (`1C96(str, a, b, y, x, w)` with the string's far pointer (segment, offset) first, `1CEC(str, a, b, row, col)` likewise, `1D87(flag)`; the others have none); `st` {'ds': the
64 KiB data segment, 'regions': the regions the routine uses (oracle.ENTRIES), 'ss': the 64 KiB stack segment with the arguments pushed, 'regs': the registers at the entry (AX BX CX DX SI DI ES DS BP), 'cpu' and 'vga': the processor and the video
memory of `1DDA`}; `script` {the callee's name: the answers (AX, or a tuple: oracle.EFFECTS)}. A callee call is (its name, the words it reads in the order pushed; the record words it also reads, `SNAP`): the model keeps the stack of the
words the routine pushes, a callee takes the last words it pops (`POPS`). It returns (the registers [AX, BX, CX, DX, SI, DI, ES, DS, BP], the calls made in order, the state after). What the callees do is not modelled (but for the two words
`26C9:181A` stores and the zero flag `26C9:0C44` sets, which the routine reads).
"""
START = 0xFFF0
DS_SEG = 0x2864             # the data segment's paragraph
SS_SEG = 0x9000             # the stack segment's paragraph (`push ss`)
CS_SEG = 0x24BC             # the code segment of the routines (`push cs`)
SEGMENTS = {0x5000: 'str', 0xA000: 'screen'}
POPS = {                    # the words each stubbed callee pops (its `ret n`: n / 2)
    '26B8:0094': 3, '26B8:00B2': 3, '24BC:06BE': 2, '24BC:1BE8': 9, '24BC:1B83': 1, '24BC:1B97': 10, '24BC:1C96': 7, '24BC:1D87': 1, '24BC:19ED': 0, '24BC:1AB7': 0, '24BC:036D': 0, '24BC:0D5F': 2, '24BC:1991': 0,
    '24BC:1E4F': 0, '24BC:1485': 3, '24BC:141F': 0, '24BC:092B': 2, '24BC:0CA0': 0, '24BC:1A45': 0, '24BC:1DDA': 0, '26C9:0878': 3, '26C9:07E5': 2, '26C9:08A4': 1, '26C9:0C44': 4, '26C9:0B6D': 5, '26C9:0A12': 5, '26C9:181A': 0,
}
SNAP = {'26B8:00B2': 'rec'}     # what else a stub reads: the four first words of the register record
EFFECTS = {
    '26B8:00B2': ('R0', 'R1', 'R2', 'R3', 'FLAGS'), '26C9:0C44': ('ZF',), '26C9:181A': ('TC', 'TD'),
}
INTR, HALT, REFRESH, TEXT, PALETTE, CLEAR, CURSOR, TIMER, ALLOC, CURDIR, MOUSE, KEYS, SETUP, CHECK = ('26B8:00B2', '24BC:06BE', '24BC:1D87', '24BC:19ED', '24BC:1AB7', '24BC:036D', '24BC:0D5F', '24BC:1991', '24BC:1485',
                                                                                                     '24BC:141F', '24BC:092B', '24BC:0CA0', '24BC:1A45', '24BC:1DDA')
VECTOR, PARAM, SAME, EXITING, WRITE, WRITELN, STORE, MOVE, TIME = '26B8:0094', '26C9:08A4', '26C9:0C44', '24BC:1E4F', '26C9:0878', '26C9:07E5', '26C9:0B6D', '26C9:0A12', '26C9:181A'
DRAW, MODE, BLIT, LINEAR = '24BC:1BE8', '24BC:1B83', '24BC:1B97', '24BC:1C96'
REGISTERS = ('AX', 'BX', 'CX', 'DX', 'SI', 'DI', 'ES', 'DS', 'BP')
KINDS = {'1DDA': 'near'}


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    ss = bytearray(st['ss'])
    regions = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    reg = dict(st['regs'])
    calls = []
    stack = []
    zero = []
    bp = START - 2 * len(args) - (4 if KINDS.get(name) else 6)          # the frame pointer of the routine (the call pushes the return address, `enter` or `push bp` the old bp)

    def word(table, at):
        return table[at & 0xFFFF] | table[(at + 1) & 0xFFFF] << 8

    def setw(table, at, value):
        table[at & 0xFFFF] = value & 0xFF
        table[(at + 1) & 0xFFFF] = value >> 8 & 0xFF

    def memory(seg):
        return {DS_SEG: ds, SS_SEG: ss, **{s: regions[k] for s, k in SEGMENTS.items() if k in regions}}[seg]

    def push(*words):
        stack.extend(w & 0xFFFF for w in words)

    def call(callee):
        """A callee: it pops its words off the stack (they are recorded), its answer comes from the script (every call a case makes is scripted); a tuple answer also sets what `EFFECTS` names."""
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
        answer = queue[callee].pop(0)
        if isinstance(answer, tuple):
            ax = 0
            for target, value in zip(EFFECTS[callee], answer):
                if value is None:
                    continue
                if target == 'ZF':
                    zero[:] = [bool(value)]
                elif target == 'TC':
                    setw(ds, 0xA51C, value)
                elif target == 'TD':
                    setw(ds, 0xA51E, value)
                elif target == 'FLAGS':
                    setw(ss, base + 0x12, value)
                    ax = value
                else:
                    setw(ss, base + 2 * int(target[1]), value)
            answer = ax
        reg['AX'] = answer & 0xFFFF

    def done():
        return [reg[k] for k in REGISTERS], calls, {'ds': ds, 'regions': regions, 'ss': ss}

    def copy_string(seg, off):
        """`lds si, [far pointer]` ... `rep movsb`: the Pascal string at the far pointer is copied into the frame (`bp - 0x52`: the length byte, cut to 0x50, then the characters); ES is SS, BX holds the entry's DS, SI the
        offset past the characters, DI the frame past them, AX the entry's CX (the `xchg`) and CX 0. Returns the length."""
        source = memory(seg)
        n = min(source[off], 0x50)
        ss[bp - 0x52] = n
        for k in range(n):
            ss[bp - 0x51 + k] = source[off + 1 + k & 0xFFFF]
        reg['SI'] = off + 1 + n & 0xFFFF
        reg['DI'] = bp - 0x52 + 1 + n
        reg['ES'] = SS_SEG
        reg['BX'] = reg['DS']
        reg['AX'] = reg['CX']
        reg['CX'] = 0
        return n

    def draw_linear():
        """`1C96(str, a, b, y, x, w)` (`retf 0xe`): the string is copied (`copy_string`); when the far pointer `DS:E0EE` is not nil (`DS:E0EE` or `DS:E0F0` is not 0) `1BE8(DS:E0F0, DS:E0EE, ss:frame, a, b, w, DS:E0E2, DS:E0E0 + y * 320 + x)` is called: the two
        bytes a and b are pushed as words whose high byte is the high byte of AX (the or of the pointer's two words)."""
        seg, off, a, b, y, x, w = args
        copy_string(seg, off)
        reg['AX'] = word(ds, 0xE0EE) | word(ds, 0xE0F0)
        if reg['AX'] == 0:
            return done()
        high = reg['AX'] & 0xFF00
        reg['ES'], reg['DI'] = word(ds, 0xE0F0), word(ds, 0xE0EE)
        push(reg['ES'], reg['DI'])
        reg['DI'] = bp - 0x52
        push(SS_SEG, reg['DI'])
        reg['AX'] = high | a & 0xFF
        push(reg['AX'])
        reg['AX'] = high | b & 0xFF
        push(reg['AX'], w)
        reg['AX'] = y * 0x140 + x & 0xFFFF
        reg['ES'], reg['DI'] = word(ds, 0xE0E2), word(ds, 0xE0E0) + reg['AX'] & 0xFFFF
        push(reg['ES'], reg['DI'])
        call(DRAW)
        return done()

    def draw():
        """`1CEC(str, a, b, row, col)` (`retf 0xc`): the string is copied; nothing more when it is empty. When the byte `DS:E0DE` is not 0 (a linear screen): `1C96(ss:frame, a, b, row, col * 8, length * 8)`. Otherwise, when
        the far pointer `DS:E0EA` is not nil: `1B83(2)`, then `1B97(ss:frame, DS:E0EC, DS:E0EA, DS:E0E2, DS:E0E0 + width * row + col, width, DS:E0E8, a, b)` with the width `DS:E0DC`, then `1B83(0)`."""
        seg, off, a, b, row, col = args
        n = copy_string(seg, off)
        if n == 0:
            return done()
        if ds[0xE0DE]:
            reg['DI'] = bp - 0x52
            push(SS_SEG, reg['DI'])
            high = reg['AX'] & 0xFF00
            reg['AX'] = high | a & 0xFF
            push(reg['AX'])
            reg['AX'] = high | b & 0xFF
            push(reg['AX'], row)
            reg['AX'] = col << 3 & 0xFFFF
            push(reg['AX'])
            reg['AX'] = n << 3
            push(reg['AX'])
            call(LINEAR)
            return done()
        reg['AX'] = word(ds, 0xE0EA) | word(ds, 0xE0EC)
        if reg['AX'] == 0:
            return done()
        push(2)
        call(MODE)
        reg['DI'] = bp - 0x52
        push(SS_SEG, reg['DI'])
        reg['ES'], reg['DI'] = word(ds, 0xE0EC), word(ds, 0xE0EA)
        push(reg['ES'], reg['DI'])
        product = word(ds, 0xE0DC) * row
        reg['AX'], reg['DX'] = product & 0xFFFF, product >> 16
        reg['AX'] = reg['AX'] + col & 0xFFFF
        reg['ES'], reg['DI'] = word(ds, 0xE0E2), word(ds, 0xE0E0) + reg['AX'] & 0xFFFF
        push(reg['ES'], reg['DI'], word(ds, 0xE0DC))
        high = reg['AX'] & 0xFF00
        reg['AX'] = high | ds[0xE0E8]
        push(reg['AX'])
        reg['AX'] = high | a & 0xFF
        push(reg['AX'])
        reg['AX'] = high | b & 0xFF
        push(reg['AX'])
        call(BLIT)
        push(0)
        call(MODE)
        return done()

    def refresh():
        """`1D87(flag)` (`retf 2`): INT 10h with AH = 0x12, BL = 0x36 (the video refresh) and AL = 1 when the low byte of the flag is 0 (refresh off), else 0 (on)."""
        ss[bp - 0x13] = 0x12
        reg['AX'] = reg['AX'] & 0xFF00 | (1 if ss[bp + 6] == 0 else 0)
        ss[bp - 0x14] = reg['AX'] & 0xFF
        ss[bp - 0x12] = 0x36
        push(0x10, SS_SEG, bp - 0x14)
        reg['DI'] = bp - 0x14
        call(INTR)
        return done()

    def check():
        """`1DDA()` (near, `ret`): the flag `[bp - 0x15]` is 1 only for a processor that pushes SP unchanged (`push sp; pop ax; cmp ax, sp`) and keeps the flag bits 12 and 13 after `popf` (a 386 or better); otherwise `06BE('386 chip
        (or better) required')`. Then `1D87(0)`, INT 10h with AX = 0x13, a test of the video memory (the byte 0x7A stored at `DS:E0E0`'s far pointer less 0x100 and read back: when it differs `19ED()` and
        `06BE('VGA required')`), `1D87(1)` and `19ED()`."""
        ss[bp - 0x15] = 1 if st['cpu'] == '386' else 0
        if ss[bp - 0x15] == 0:
            reg['DI'] = 0x1DAF
            push(CS_SEG, reg['DI'])
            call(HALT)
        push(0)
        call(REFRESH)
        setw(ss, bp - 0x14, 0x13)
        push(0x10, SS_SEG, bp - 0x14)
        call(INTR)
        reg['ES'], reg['DI'] = word(ds, 0xE0E2), word(ds, 0xE0E0)
        cell = memory(reg['ES'])
        cell[reg['DI'] - 0x100 & 0xFFFF] = 0x7A if st['vga'] else 0x7A ^ 0xFF
        if not st['vga']:
            call(TEXT)
            reg['DI'] = 0x1DCD
            push(CS_SEG, reg['DI'])
            call(HALT)
        push(1)
        call(REFRESH)
        call(TEXT)
        return done()

    def shut_down():
        """`1E4F()` (`retf`): the palette default (`1AB7`), the text mode (`19ED`), the clear (`036D`) and the cursor (`0D5F(1, 1)`); when the string at `DS:DE30` is not empty (its length byte is not 0) it is written to the
        text file `DS:FA26` (`0878(file, string, 0)`) and the line ended (`07E5(file)`)."""
        call(PALETTE)
        call(TEXT)
        call(CLEAR)
        push(1, 1)
        call(CURSOR)
        if ds[0xDE30]:
            reg['DI'] = 0xFA26
            push(reg['DS'], reg['DI'])
            reg['DI'] = 0xDE30
            push(reg['DS'], reg['DI'], 0)
            call(WRITE)
            call(WRITELN)
        return done()

    def exiting():
        """`1E8A()` (`retf`, the exit procedure): the timer reset (`1991`) when the byte `DS:A44A` is not 0; `0094(9, DS:DEFC, DS:DEFA)` (the interrupt 9 vector back); `08A4(ss:frame, 1)` (parameter 1) and `0C44(ss:frame,
        cs:1E85)` (the string compare, the zero flag it sets); when they differ `1E4F()`; the saved exit procedure (`DS:F920`, `F922`) back into `DS:A50C`, `A50E`."""
        if ds[0xA44A]:
            call(TIMER)
        push(9, word(ds, 0xDEFC), word(ds, 0xDEFA))
        call(VECTOR)
        reg['DI'] = bp - 0x100
        push(SS_SEG, reg['DI'], 1)
        call(PARAM)
        reg['DI'] = 0x1E85
        push(CS_SEG, reg['DI'])
        call(SAME)
        assert zero
        if not zero[0]:
            call(EXITING)
        reg['AX'], reg['DX'] = word(ds, 0xF920), word(ds, 0xF922)
        setw(ds, 0xA50C, reg['AX'])
        setw(ds, 0xA50E, reg['DX'])
        return done()

    def start():
        """`1EEE()` (`retf`, the library's initialisation): `1485(DS:DE22, 0xFA0)` (the text buffer); `DS:E0E0` := `DS:A524:0` (the graphics buffer); `DS:DE26` := `DS:A522:0x6C` (the clock longword); `DS:E0DC` := 0x50; the seed
        pointer `DS:DE84` := `DS:A51C` (far); `181A()` (the clock: `DS:A51C`, `A51E`); the current directory (`141F`, `0B6D`): `DS:E080` (0x44), the default name `*.*` at `DS:E0C5` (0xC), a copy of `DS:E080` (0x52 bytes) at `DS:DFDC`
        (`0A12`), the copyright text at `DS:DE30` (0x50); the old exit procedure `DS:A50C` saved at `DS:F920` and `24BC:1E8A` installed; `1DDA()`, `092B(DS:F918)`, `0CA0()`, `1A45()`; the four words `DS:E0EA`, `E0EC`, `E0EE`, `E0F0` cleared and `DS:E0DA` := 1."""
        push(reg['DS'], 0xDE22, 0xFA0)
        call(ALLOC)
        reg['AX'], reg['DX'] = 0, word(ds, 0xA524)
        setw(ds, 0xE0E0, reg['AX'])
        setw(ds, 0xE0E2, reg['DX'])
        reg['AX'], reg['DX'] = 0x6C, word(ds, 0xA522)
        setw(ds, 0xDE26, reg['AX'])
        setw(ds, 0xDE28, reg['DX'])
        setw(ds, 0xE0DC, 0x50)
        reg['AX'], reg['DX'] = 0xA51C, reg['DS']
        setw(ds, 0xDE84, reg['AX'])
        setw(ds, 0xDE86, reg['DX'])
        call(TIME)
        reg['DI'] = bp - 0x100
        push(SS_SEG, reg['DI'])
        call(CURDIR)
        reg['DI'] = 0xE080
        push(reg['DS'], reg['DI'], 0x44)
        call(STORE)
        reg['DI'] = 0xE0C5
        push(CS_SEG, 0x1ED5, reg['DS'], reg['DI'], 0xC)
        call(STORE)
        reg['DI'] = 0xDFDC
        push(reg['DS'], 0xE080, reg['DS'], reg['DI'], 0x52)
        call(MOVE)
        reg['DI'] = 0xDE30
        push(CS_SEG, 0x1ED9, reg['DS'], reg['DI'], 0x50)
        call(STORE)
        reg['AX'], reg['DX'] = word(ds, 0xA50C), word(ds, 0xA50E)
        setw(ds, 0xF920, reg['AX'])
        setw(ds, 0xF922, reg['DX'])
        reg['AX'], reg['DX'] = 0x1E8A, CS_SEG
        setw(ds, 0xA50C, reg['AX'])
        setw(ds, 0xA50E, reg['DX'])
        call(CHECK)
        reg['DI'] = 0xF918
        push(reg['DS'], reg['DI'])
        call(MOUSE)
        call(KEYS)
        call(SETUP)
        reg['AX'] = 0
        setw(ds, 0xE0EA, reg['AX'])
        setw(ds, 0xE0EC, reg['AX'])
        setw(ds, 0xE0EE, reg['AX'])
        setw(ds, 0xE0F0, reg['AX'])
        ds[0xE0DA] = 1
        return done()

    return {'1C96': draw_linear, '1CEC': draw, '1D87': refresh, '1DDA': check, '1E4F': shut_down, '1E8A': exiting, '1EEE': start}[name]()
