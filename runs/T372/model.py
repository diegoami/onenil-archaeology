"""T372: the rule of the runtime's DOS boundaries: the character and hex output `26C9:0232`, `021F`, `0218`, the call through a file record's pointer `26C9:0602` and the interrupt call with a register record `26B8:00A7`, `00B2` (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` as the oracle's entries push them (a far pointer is (segment, offset)), `st` {'ds': the 64 KiB data segment, 'regions': rec, rb, 'frame', 'ax', 'regs': the registers set at the entry}, `script` {'intout': the registers and flags the interrupts leave, 'FNA', 'FNB': the AX the stubs answer}.
An interrupt is ('int', n, ax, bx, cx, dx, bp, si, di, ds, es) (the registers at the interrupt); a call through a pointer is (the stub's name, the far pointer pushed: segment, offset).
It returns (the value, the calls made in order, the state after).
"""
DOS = 0x21
CONSOLE = 0x06              # DOS direct console output: DL is the character
IO_RESULT = 0xA51A          # DS:A51A, the word that holds the last error (InOutRes)
STUBS = {(0x4D01, 0x0000): 'FNA', (0x4E02, 0x0100): 'FNB'}
DATA_SEG = 0x2864           # the data segment (DS and ES at an entry)
INIT = {'bx': 0xB0B0, 'cx': 0xC0C0, 'dx': 0xDE << 8, 'bp': 0, 'si': 0x5151, 'di': 0xD1D1}      # the registers the harness sets at an entry (the low byte of DX is not seen: the routines replace it)
FLAGS = 0x0ED5              # the flags the harness sets after an interrupt (the others stay 0, bit 1 is 1)


ORDER = ('ax', 'bx', 'cx', 'dx', 'bp', 'si', 'di', 'ds', 'es')


def digit(n):
    """`26C9:022A`: the character of a nibble: '0' ... '9', then 'A' ... 'F'."""
    c = n + 0x30
    return c + 7 if c >= 0x3A else c


def interrupt(queue, calls, number, r):
    """An interrupt: the registers `r` at it are recorded, the script's registers and flags are what it leaves (its flags are the second return value)."""
    calls.append(('int', number) + tuple(r[k] for k in ORDER))
    out = tuple(queue['intout'].pop(0)) if queue.get('intout') else tuple(r[k] for k in ORDER) + (2,)
    return {k: v & 0xFFFF for k, v in zip(ORDER, out)}, (out[9] & FLAGS) | 2


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    regions = {k: bytearray(v) for k, v in st['regions'].items()}
    r = {'es': DATA_SEG, 'ds': DATA_SEG, **INIT, 'ax': st['ax'], **st.get('regs', {})}
    calls = []
    queue = {k: list(v) for k, v in script.items()}
    if name in ('PUTC', 'HEX2', 'HEX4'):
        ax = r['ax']
        groups = {'PUTC': [[ax & 0xFF]], 'HEX2': [[ax & 0xFF]], 'HEX4': [[ax >> 8], [ax & 0xFF]]}[name]      # the bytes: `021F` prints one as two digits
        for group in groups:
            for byte in group:
                chars = [byte] if name == 'PUTC' else [digit(byte >> 4), digit(byte & 0xF)]
                if name != 'PUTC':
                    r['cx'] = (r['cx'] & 0xFF00) | 4        # `mov cl, 4` of 021F
                for c in chars:
                    r['ax'] = CONSOLE << 8 | c
                    r['dx'] = (r['dx'] & 0xFF00) | c
                    out, _ = interrupt(queue, calls, DOS, r)
                    r.update(out)
        value = r['ax']
    elif name == 'CALLFN':
        rec = regions['rec']
        at = (r['bx'] + r['di']) & 0xFFFF
        target = (int.from_bytes(rec[at + 2:at + 4], 'little'), int.from_bytes(rec[at:at + 2], 'little'))
        stub = STUBS[target]
        calls.append((stub, r['es'], r['di']))
        value = (queue.get(stub) or [0])[0]
        if value:
            ds[IO_RESULT:IO_RESULT + 2] = value.to_bytes(2, 'little')
    elif name in ('INTR', 'MSDOS'):
        number, (seg, off) = (args[0], args[1]) if name == 'INTR' else (DOS, args[0])
        rr = regions['rb']
        words = [int.from_bytes(rr[off + 2 * i:off + 2 * i + 2], 'little') for i in range(len(ORDER))]
        out, flags = interrupt(queue, calls, number & 0xFF, dict(zip(ORDER, words)))
        new = [out[k] for k in ORDER] + [flags]
        for i, w in enumerate(new):
            rr[off + 2 * i:off + 2 * i + 2] = w.to_bytes(2, 'little')
        value = flags
    else:
        raise KeyError(name)
    return value, calls, {'ds': ds, 'regions': {k: bytes(v) for k, v in regions.items()}, 'frame': bytearray(st['frame'])}
