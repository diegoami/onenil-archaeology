"""T276: the rule of the career routines `01EF:3622`, `3930`, `39F7`, `3A21` (a model, checked against the routines' machine code).

A routine is `rule(name, args, st, script)`: `args` the words in the order pushed (a far pointer as the pair (segment, offset)), `st` the state {'ds': the 64 KiB data segment, 'regions': {'table': the bytes `DS:D7D2` points at,
'teams': those `DS:D7C2` points at}}, `script` {stub: [answers]} for what the routines call and the model does not compute: `24BC:0D01(n)` (the draw), `1B55:6C6B`, `0EA2`, `1EF4`, `0EE3`, `232A:052F`, `26C9:0A12`, `0D94`,
`232A:0795` and `099B` (a key: the next scripted byte goes to `DS:DE88`). It returns (the value or None, the calls made in order, the state after); the value is `'loops'` when the routine never returns.
"""
TABLE, TEAMS = 0xD7D2, 0xD7C2                 # the far pointers in the data segment (the offset word)
SPECIAL = ('ds', 0x2B28)                      # the message the window gives a second colour (`3930`)
DS_SEG = 0x2864                               # the data segment's paragraph: a far pointer into it is `('ds', offset)`
KEY = 0xDE88
SCREEN = 0xFA0                                # the bytes `26C9:0A12` is given: 80 x 25 x 2


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def table_word(w):
        return u16(reg['table'], u16(ds, TABLE) + 2 * w + 3)

    def c3622(w):
        start = ask('0D01', 0x50)
        cur, seen = start, set()
        while True:
            k = ds[(cur + 0xD7D5) & 0xFFFF]
            if ask('6C6B', table_word(w), k) & 0xFF:
                return k
            cur = cur + 1 if cur < 0x50 else 1
            if cur == start:
                return 0
            if cur in seen:
                return 'loops'
            seen.add(cur)

    def c3930(w4, w6, msg, wc):
        calls.append(('052F', ('ds', 0xDD5C), msg))
        ds[0xDD64], ds[0xDD65] = 0x0F, 0
        cell = u16(ds, TABLE) + wc
        ask('1EF4', table_word(wc), 0x19, 4)
        b = reg['table'][cell + 0x18]
        calls.append(('0EE3', b, 0x19, (w6 + 4) & 0xFFFF))
        if msg == SPECIAL:
            v = (ask('0EA2', b) & 0xFF) + 0x80
            ds[0xDD64], ds[0xDD65] = v & 0xFF, v >> 8
            ask('1EF4', u16(reg['teams'], u16(ds, TEAMS) + b * 0x3E - 0xE), 0x19, 0x13)
        calls.append(('0A12', (u16(ds, 0xDD5E), u16(ds, 0xDD5C)), (u16(ds, 0xDD5A), u16(ds, 0xDD58)), SCREEN))

    def c39f7(w6, w4):
        c3930(w4, 0x30, SPECIAL, w6)
        calls.append(('0D94', 2))
        calls.append(('0795',))

    def c3a21(w6, w4):
        c3930(w4, 0x23, ('ds', 0x1468), w6)
        keys = list(queue.get('099B', []))
        while True:
            calls.append(('099B',))
            if keys:
                ds[KEY] = keys.pop(0)
            if ds[KEY] in (0x4E, 0x6E, 0x59, 0x79):                      # `26C9:1986` lowers `a` ... `z` by 0x20: only `N`, `n`, `Y`, `y` end the loop
                return int(ds[KEY] in (0x59, 0x79))
            if not keys:
                return 'loops'

    value = None
    if name == '3622':
        value = c3622(args[0])
    elif name == '3930':
        seg, off = args[1]
        c3930(args[3], args[2], ('ds', off) if seg == DS_SEG else ('?', seg, off), args[0])
    elif name == '39F7':
        c39f7(*args)
    elif name == '3A21':
        value = c3a21(*args)
    else:
        raise KeyError(name)
    return value, calls, {'ds': ds, 'regions': reg}
