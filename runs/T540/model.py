"""T540: the rules of six helper routines of the library segment `24BC`: the attribute painter (`034B`), the save and the restore of the 25th screen row (`0568`, `0598`), the message on the bottom row with a key wait (`0702`), the
keypress test (`0C58`) and the close of the current file (`1054`) (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed (`034B(cell, attribute, n)` with the cell's far pointer (segment, offset) first; `0702(message)` the string's far pointer (segment, offset); the others have
none); `st` {'ds': the 64 KiB data segment, 'regions': the regions the routine uses (oracle.ENTRIES), 'ss': the 64 KiB stack segment with the arguments pushed, 'regs': the registers at the entry (AX BX CX DX SI DI ES DS BP DF)};
`script` {the callee's name: the answers (AX, or a tuple: oracle.EFFECTS)}. It returns (the registers [AX, BX, CX, DX, SI, DI, ES, DS, BP, DF], the calls made in order, the state after). The frame's own bytes are not modelled (the
checker does not compare the stack). What the callees do is not modelled, but for the block move `24BC:01C2` and the runtime's string routines `26C9:0B53`, `0BD2`, `0B6D`, which run as machine code.
"""
START = 0xFFF0
DS_SEG = 0x2864             # the data segment's paragraph
SS_SEG = 0x9000             # the stack segment's paragraph (`push ss`)
SEGMENTS = {0x5000: 'buf', 0xB800: 'screen'}
REGISTERS = ('AX', 'BX', 'CX', 'DX', 'SI', 'DI', 'ES', 'DS', 'BP', 'DF')
ROW_BYTES = 0xA0            # 80 cells of 2 bytes
ROW_SAVE = 0xF878           # DS: the 160 bytes the row is saved in
SEPARATOR, PROMPT = b' : ', b'hit any key'


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    regions = {k: bytearray(v) for k, v in st['regions'].items()}
    ss = bytes(st['ss'])
    queue = {k: list(v) for k, v in script.items()}
    reg = dict(st['regs'])
    calls = []

    def word(table, at):
        return table[at & 0xFFFF] | table[(at + 1) & 0xFFFF] << 8

    def memory(seg):
        if seg == DS_SEG:
            return ds
        if seg == SS_SEG:
            return ss
        return regions[SEGMENTS[seg]]

    def call(callee, *words):
        """A stubbed callee: it is recorded with what it reads; its answer comes from the script (every call a case makes is scripted), a tuple answer sets AX and the two words DS:DE8C, DS:DE8E."""
        calls.append((callee, *words))
        answer = queue[callee].pop(0)
        if isinstance(answer, tuple):
            ax, w8c, w8e = answer
            for at, value in ((0xDE8C, w8c), (0xDE8E, w8e)):
                ds[at] = value & 0xFF
                ds[at + 1] = value >> 8
            answer = ax
        reg['AX'] = answer

    if name == '034B':
        seg, off, attribute, n = args
        if n != 0:
            target = memory(seg)
            for k in range(n):
                target[(off + 1 + 2 * k) & 0xFFFF] = attribute & 0xFF
            reg['AX'] = reg['AX'] & 0xFF00 | attribute & 0xFF
            reg['CX'] = 0
            reg['ES'] = seg
            reg['DI'] = (off + 2 * n) & 0xFFFF
            reg['DF'] = 0
    elif name in ('0568', '0598'):
        if ds[0xA336] != 0 and word(ds, 0xF872) == 0x19:
            screen_off = (word(ds, 0xDE1E) + word(ds, 0xDE82) * 2 - 2) & 0xFFFF         # the 25th row: cell number DS:DE82 (1-based) of the screen block at DS:DE1E
            screen_seg = word(ds, 0xDE20)
            if name == '0568':
                source, source_off, dest, dest_off, dest_seg = memory(screen_seg), screen_off, ds, ROW_SAVE, DS_SEG
            else:
                source, source_off, dest, dest_off, dest_seg = ds, ROW_SAVE, memory(screen_seg), screen_off, screen_seg
            data = bytes(source[(source_off + k) & 0xFFFF] for k in range(ROW_BYTES))
            for k, v in enumerate(data):
                dest[(dest_off + k) & 0xFFFF] = v
            forward = source_off > dest_off                                             # `24BC:01C2`: forward when the source's offset is above the destination's (unsigned), else backward with DF left set
            step = ROW_BYTES if forward else -2
            reg.update(AX=ROW_BYTES, BX=2, CX=0, DX=0, SI=(source_off + step) & 0xFFFF, DI=(dest_off + step) & 0xFFFF, ES=dest_seg, DF=0 if forward else 1)
    elif name == '0702':
        seg, off = args
        source = memory(seg)
        text = bytes(source[(off + 1 + k) & 0xFFFF] for k in range(source[off]))        # the routine copies at most 0x50 of them; the cut of `message : ` below hides that first cut
        frame = START - 2 * len(args) - 4 - 2                   # bp: the far call pushes 4 bytes, `enter` the old bp
        call('24BC:0568')
        if len(text) != 0:
            text = (text + SEPARATOR)[:0x50]
        text += PROMPT
        call('24BC:0637', bytes([len(text)]) + text)
        call('24BC:0C17')
        call('24BC:0598')
        reg.update(BX=frame - 0x15E, CX=0, DX=DS_SEG, SI=0x6F6 + 1 + len(PROMPT), DI=frame - 0x151 + len(text), ES=SS_SEG, DF=0)
    elif name == '0C58':
        reg['DI'] = 0xF918
        call('24BC:098F', DS_SEG, 0xF918)
        waiting = word(ds, 0xDE8C) != 0 or word(ds, 0xDE8E) != 0
        reg['AX'] = reg['AX'] & 0xFF00 | (1 if waiting else 0)
    elif name == '1054':
        handle = word(ds, 0xDF04)
        if handle != 0:
            record = START - 4 - 2 - 0x14                        # ss: the register record at bp - 0x14 (AL junk, AH 0x3E, BX the handle, CX and DX junk)
            reg['DI'] = record
            call('26B8:00A7', SS_SEG, record, ss[record] | 0x3E << 8, handle, word(ss, record + 4), word(ss, record + 6))
    else:
        raise ValueError(name)
    return [reg[r] for r in REGISTERS], calls, {'ds': ds, 'regions': regions}
