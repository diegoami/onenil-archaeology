"""T376: the rule of the runtime's exit routine `26C9:0116` (Halt) and its entry `011A` (an error address in CX:BX), with the closing of the two text files, the exit procedures, the restoring of the interrupt vectors and the message (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `st` {'ds': the 64 KiB data segment, 'regions': ov1, ov2, 'frame', 'ax', 'regs': the registers set at the entry, 'cs': the bytes of the code segment's table and texts from 0x239 (a dict offset: byte)}, `script` {'FNA', 'FNB': the AX the file records' stubs answer, 'exitp': the pointers the exit procedure's stub writes}.
An interrupt is ('int', n, ax, bx, cx, dx, bp, si, di, ds, es) (the registers at the interrupt); a stub is (its name, the far pointer pushed: segment, offset), the exit procedure's stub ('EXITP',).
It returns (None, the calls made in order, the state after); the run ends at the interrupt 21h with AH 0x4C.
"""
EXIT_CODE = 0xA510          # DS:A510, Halt's argument (ExitCode)
ERROR_OFF = 0xA512          # DS:A512 and A514, the error address (ErrorAddr)
ERROR_SEG = 0xA514
EXIT_PROC = 0xA50C          # DS:A50C, A50E, the far pointer of the exit procedure
IO_RESULT = 0xA51A          # DS:A51A
OVERLAYS = 0xA4EE           # DS:A4EE, the segment of the first node of the list
PREFIX = 0xA516             # DS:A516, the program's segment prefix
INPUT_FILE, OUTPUT_FILE = 0xF926, 0xFA26        # the two text file records
VECTORS = 0xFB26            # DS:FB26, 19 saved far pointers
TABLE = 0x239               # cs:0239, the 19 interrupt numbers
COUNT = 19
MESSAGE, AT, STOP = 0x24C, 0x25B, 0x260         # cs:024C, 025B, 0260: the texts (ends with a 0 byte)
OPEN_IN, OPEN_OUT, CLOSED = 0xD7B1, 0xD7B2, 0xD7B0          # the modes of a text file record (DS:record + 2)
FLUSH, CLOSE = 0x14, 0x1C                       # the offsets of the record's function pointers
NOT_OPEN = 0x67             # the I/O result of closing a file that is not open
STUBS = {(0x4D01, 0x0000): 'FNA', (0x4E02, 0x0100): 'FNB', (0x4F03, 0x0010): 'EXITP'}
NODES = {0xD200: 'ov1', 0xD300: 'ov2'}
DATA_SEG = 0x2864
INIT = {'bp': 0}      # the registers the harness sets at an entry that the routine does not set itself (BX and CX come with the entry, DX, SI and DI are set before they are read)
ORDER = ('ax', 'bx', 'cx', 'dx', 'bp', 'si', 'di', 'ds', 'es')


def digit(n):
    """`26C9:022A`: the character of a nibble: '0' ... '9', then 'A' ... 'F'."""
    c = n + 0x30
    return c + 7 if c >= 0x3A else c


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    nodes = {k: bytes(v) for k, v in st['regions'].items()}
    cs = st['cs']
    r = {'es': DATA_SEG, 'ds': DATA_SEG, **INIT, 'ax': st['ax'], **st.get('regs', {})}
    calls = []
    queue = {k: list(v) for k, v in script.items()}

    def word(at):
        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8

    def store(at, value):
        ds[at], ds[at + 1] = value & 0xFF, value >> 8 & 0xFF

    def interrupt(number):
        calls.append(('int', number) + tuple(r[k] for k in ORDER))
        return {}                       # the interrupts leave the registers as they are (the script `intout` is not used here)

    def putc(c):
        r['ax'] = 0x0600 | c
        r['dx'] = (r['dx'] & 0xFF00) | c
        r.update(interrupt(0x21))

    def put_byte(byte):
        r['cx'] = 4
        putc(digit(byte >> 4))
        putc(digit(byte & 0xF))

    def call_pointer(at):
        """`0602`: the far pointer at ES:[BX + DI]: a stub; its AX is kept as the I/O result when it is not 0."""
        stub = STUBS[(word(at + 2), word(at))]
        calls.append((stub, r['es'], r['di']))
        answered = (queue.get(stub) or [0]).pop(0)
        if answered:
            store(IO_RESULT, answered)

    def close(record):
        """`05C6`: close a text file record."""
        r['es'], r['di'] = DATA_SEG, record
        mode = word(record + 2)
        if mode == OPEN_OUT:
            call_pointer(record + FLUSH)
        if mode == OPEN_IN or mode == OPEN_OUT:
            r['bx'] = CLOSE
            call_pointer(record + CLOSE)
            store(record + 2, CLOSED)
        else:
            store(IO_RESULT, NOT_OPEN)

    if name == 'HALT':
        r['cx'], r['bx'] = 0, 0
    r['dx'], r['ds'] = DATA_SEG, DATA_SEG
    store(EXIT_CODE, r['ax'])
    if r['cx'] | r['bx']:
        node = word(OVERLAYS)
        found = False
        while node and not found:
            data = nodes[NODES[node]]
            base = data[0x10] | data[0x11] << 8
            size = data[8] | data[9] << 8
            if base and base <= r['bx'] and (r['bx'] - base) * 16 + r['cx'] < size:
                r['cx'], r['bx'] = (r['bx'] - base) * 16 + r['cx'], node
                found = True
            else:
                node = data[0x14] | data[0x15] << 8
        r['bx'] = r['bx'] - word(PREFIX) - 0x10
    store(ERROR_OFF, r['cx'])
    store(ERROR_SEG, r['bx'])
    while word(EXIT_PROC) | word(EXIT_PROC + 2):
        assert (word(EXIT_PROC + 2), word(EXIT_PROC)) in STUBS
        store(EXIT_PROC, 0)
        store(EXIT_PROC + 2, 0)
        store(IO_RESULT, 0)
        calls.append(('EXITP',))
        pointer = queue['exitp'].pop(0) if queue.get('exitp') else (0, 0)
        if pointer is not None:          # None: the stub installs nothing
            store(EXIT_PROC, pointer[0])
            store(EXIT_PROC + 2, pointer[1])
    r['bx'] = 0
    close(INPUT_FILE)
    close(OUTPUT_FILE)
    r['di'], r['si'], r['cx'] = VECTORS, TABLE, COUNT
    while True:
        r['ax'] = 0x2500 | cs[r['si']]
        r['si'] += 1
        r['dx'], keep = word(r['di']), r['ds']
        r['ds'] = word(r['di'] + 2)
        r.update(interrupt(0x21))
        r['ds'] = keep
        r['di'] += 4
        r['cx'] = (r['cx'] - 1) & 0xFFFF
        if not r['cx']:
            break
    if word(ERROR_OFF) | word(ERROR_SEG):
        def text(start):
            r['bx'] = start
            while cs[r['bx']]:
                putc(cs[r['bx']])
                r['bx'] += 1
        text(MESSAGE)
        code = word(EXIT_CODE) & 0xFF
        for divisor, shown, low in ((100, code, 100), (10, code % 100, 10), (1, code % 10, 10)):
            r['cx'] = low
            putc(shown // divisor + 0x30)
        text(AT)
        put_byte(word(ERROR_SEG) >> 8)
        put_byte(word(ERROR_SEG) & 0xFF)
        putc(0x3A)
        put_byte(word(ERROR_OFF) >> 8)
        put_byte(word(ERROR_OFF) & 0xFF)
        text(STOP)
    r['ax'] = 0x4C00 | (word(EXIT_CODE) & 0xFF)
    interrupt(0x21)
    return None, calls, {'ds': ds, 'regions': {k: bytes(v) for k, v in nodes.items()}, 'frame': bytearray(st['frame'])}
