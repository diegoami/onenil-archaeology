"""T344: the rule of the player screen `0AB9:C4CD(p)` with its hotkey routine `C4B3` (a model, checked against the routine's machine code).

`rule(name, args, st, script)`: `args` (p,) the player, `st` {'ds': the 64 KiB data segment, 'regions': {'players', 'extra', 'names', 'lists': the bytes the far pointers `DS:D7BA` (8-byte player records), `D7BE` (0xF-byte records) and
`D7AA` (a byte a player) point at, and the lists the caller's frame points at}, 'frame': the 64 bytes around the caller's frame pointer `f` (the byte at `f + k` is `frame[32 + k]`), 'ax'}, `script` {stub: [answers]}: `232A:0F8B` the menu: pairs
(the key left in `DS:DE88`, the item left in `DS:0CD4`; the key 1 when none is left, the item unchanged), `26C9:1986` the action of a key (its low byte), `1B55:724A` a word, the others 0. The stubs' names are `SEG:ADDR`.
`24BC:0222` (a fill) runs as the listing has it. It returns (None, the calls made in order, the state after).
"""
DS_SEG, SS_SEG = 0x2864, 0x9000
BP = 0xFFE8                                          # the routine's frame pointer in the harness
BUFFER = 0xDD5C
KEY, LAST_KEY, ITEM = 0xDE88, 0xDE8A, 0xCD4          # the key, the key of the menu choice and the chosen item
PLAYERS, EXTRA, NAMES = 0xD7BA, 0xD7BE, 0xD7AA       # the far pointers in the data segment (the offset word; the segment is the word after it)
HOTKEYS = {0x52: 1, 0x43: 2, 0x53: 3, 0x55: 4, 0x54: 5, 0x4E: 6, 0x46: 7}      # the letters R C S U T N F choose the items 1 ... 7
FRAME = 32


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, st, script):
    if name != 'C4CD':
        raise KeyError(name)
    p = args[0] & 0xFFFF
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    frame = bytearray(st['frame'])
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def answer(stub):
        return queue[stub].pop(0) if queue.get(stub) else 0

    def stub(stub_name, *words):
        calls.append((stub_name, *words))

    record = (u16(ds, PLAYERS) + (p * 8 & 0xFFFF)) & 0xFFFF
    other = (u16(ds, EXTRA) + (p * 0xF & 0xFFFF)) & 0xFFFF
    ds[0x9A2A] = 0
    done = False
    while not done:
        flags = dict.fromkeys(range(1, 9), 1)                                          # `24BC:0222` fills the 8 bytes `bp - 0xA` ... `bp - 3` with 1: the item k is the byte `bp - 0xB + k`
        if ds[0xD18]:
            flags[4] = flags[6] = flags[7] = 0
        if not reg['players'][(record + 7) & 0xFFFF]:
            flags[1] = 0
        if reg['extra'][(other + 0xD) & 0xFFFF] == 2:
            flags[3] = 0
        else:
            flags[4] = 0
        if reg['players'][(record + 1) & 0xFFFF] < 0x12:
            flags[2] = flags[3] = flags[4] = flags[6] = 0
        if reg['extra'][(other + 0xD) & 0xFFFF] == 3:
            flags[7] = 0
        stub('232A:052F', DS_SEG, 0x6322, DS_SEG, BUFFER)
        stub('232A:052F', DS_SEG, 0x437A, DS_SEG, BUFFER)
        stub('0AB9:95B3', p)
        stub('1B55:724A', p, reg['players'][(record + 6) & 0xFFFF])
        name_word = answer('1B55:724A')
        stub('26C9:0C6F', reg['names'][(u16(ds, NAMES) + p) & 0xFFFF])
        stub('26C9:0BD2', 0x0AB9, 0xC4CB)
        stub('1B55:44DC', p)
        stub('26C9:0BD2', SS_SEG, (BP - 0x20C) & 0xFFFF)
        stub('232A:041B', name_word, SS_SEG, (BP - 0x10C) & 0xFFFF, 3, 0x3C, DS_SEG, BUFFER)
        stub('232A:0203', ds[(0xCCB + ds[ITEM]) & 0xFFFF], 0x3B, 0x11)
        for k in range(1, 9):
            stub('26C9:0C6F', ds[(0xA2EA + flags[k]) & 0xFFFF])
            stub('232A:041B', 0xE, SS_SEG, (BP - 0x10C) & 0xFFFF, ds[(0xCCB + k) & 0xFFFF], 0x4D, DS_SEG, BUFFER)
        stub('232A:0F8B', DS_SEG, ITEM, 8)
        if queue.get('232A:0F8B'):
            ds[KEY] = queue['232A:0F8B'].pop(0) & 0xFF
            if queue['232A:0F8B']:
                ds[ITEM] = queue['232A:0F8B'].pop(0) & 0xFF
        else:
            ds[KEY] = 1
        chosen = None
        if ds[KEY] == 0x72:
            chosen = 1
        else:
            stub('26C9:1986', ds[KEY])
            action = answer('26C9:1986') & 0xFF
            chosen = HOTKEYS.get(action)
            if chosen is None and ds[KEY] == 2 and ds[ITEM] == 1:
                ds[LAST_KEY] = 0x72
        if chosen is not None:                                                   # `C4B3(chosen)`: the key is kept, the item set, the key becomes 2
            ds[LAST_KEY] = ds[KEY]
            ds[ITEM] = chosen
            ds[KEY] = 2
        if ds[KEY] == 1:
            done = True
        elif ds[KEY] == 0xD:
            ds[0x9A2A] = 0 if ds[0x9A2A] else 1
        elif ds[KEY] == 2 and flags.get(ds[ITEM]):
            item = ds[ITEM]
            at = (FRAME + 4 * frame[FRAME - 9] - 0xC) & 0xFFFF
            handlers = {1: lambda: stub('0AB9:ABD9', p, 1 if ds[LAST_KEY] == 0x72 else 0), 2: lambda: stub('0AB9:AC52', p), 3: lambda: stub('1B55:66EE', p), 4: lambda: stub('0AB9:C358', p),
                        5: lambda: stub('0AB9:B271', p, ds[0x37E]), 6: lambda: stub('0AB9:C0A3', p, 0, 0), 7: lambda: stub('0AB9:A0A4', u16(frame, at + 2), u16(frame, at), ds[0x37E]), 8: lambda: None}
            handlers[item]()
            done = item in (7, 8)
    ds[KEY] = 0
    return None, calls, {'ds': ds, 'regions': reg, 'frame': frame}
