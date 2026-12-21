"""T364: the rule of the player's seasonal value `1B55:4E0C`, the signed long maximum `24BC:04C0` and the manager's squad's daily step `1998:16B1` (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed (`04C0`: the high and low words of the first long, then of the second), `st` {'ds': the 64 KiB data segment, 'regions': {'players', 'extra', 'table', 'cal': the bytes the far pointers
`DS:D7BA`, `D7BE`, `D7D2`, `D7CA` point at}, 'frame', 'ax'}, `script` {'232A:076D': [the answers of the random number: the low word]}. The stubs' names are `SEG:ADDR`; they answer 0. `1998:0DAE` (a clamp), `1B55:4E0C` and `24BC:04C0` run as the listing has them.
It returns (the value: `4E0C` the byte AL, `04C0` the long (DX << 16 | AX), None for `16B1`; the calls made in order; the state after).
"""
PLAYERS, EXTRA, GAME, CAL = 0xD7BA, 0xD7BE, 0xD7D2, 0xD7CA      # the far pointers in the data segment (the offset word; the segment is the word after it)
MANAGER_CLUB = 0xDCB9                                              # the club of the manager m is the byte `DCB9 + m`


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def signed(value, size):                                # the value read as a signed number of `size` bytes
    return int.from_bytes((value & (1 << 8 * size) - 1).to_bytes(size, 'little'), 'little', signed=True)


def clamp(value):                                       # `1998:0DAE`: a byte compared as signed, clamped to 1 ... 0x20
    return min(max(signed(value, 1), 1), 0x20)


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def answer(stub):
        return queue[stub].pop(0) if queue.get(stub) else 0

    def stub(stub_name, *words):
        calls.append((stub_name, *words))

    def player(word):                                   # the offset of the 8-byte record of the player `word`
        return (u16(ds, PLAYERS) + (word * 8 & 0xFFFF)) & 0xFFFF

    value = None
    if name == '04C0':
        first = signed(args[0] << 16 | args[1], 4)
        second = signed(args[2] << 16 | args[3], 4)
        value = max(first, second) & 0xFFFFFFFF
    elif name == '4E0C':
        record = player(args[0])
        age = reg['players'][(record + 1) & 0xFFFF]
        if age < 0x12:
            value = max(reg['players'][(record + 5) & 0xFFFF] - 1 - 3 * (0x12 - age), 0) & 0xFF
        else:
            value = (reg['players'][(record + 5) & 0xFFFF] - (reg['players'][(record + 3) & 0xFFFF] & 1)) & 0xFF
    elif name == '16B1':
        m = args[0]
        club = ds[(MANAGER_CLUB + m) & 0xFFFF]
        if club:
            game = u16(ds, GAME)
            week = reg['table'][game & 0xFFFF]
            opponent = reg['cal'][(u16(ds, CAL) + (club * 0xAE & 0xFFFF) + (week * 3 & 0xFFFF) - 0xB0) & 0xFFFF]
            match = 1 if opponent else 0
            for k in range(1, 0x15):
                word = u16(reg['table'], game + (m * 0x28 & 0xFFFF) + 2 * k + 0x2E)
                if not word:
                    continue
                other = (u16(ds, EXTRA) + (word * 0xF & 0xFFFF)) & 0xFFFF
                record = player(word)
                young = 1 if reg['players'][(record + 1) & 0xFFFF] < 0x12 else 0
                form = reg['extra'][(other + 6) & 0xFFFF]                 # only the low byte of the sum is clamped, so the sign of the byte does not matter
                if reg['extra'][(other + 8) & 0xFFFF] == 0:
                    reg['extra'][(other + 6) & 0xFFFF] = clamp(form - 1)
                else:
                    table = ds[(0xD74 + young) & 0xFFFF]
                    stub('232A:076D', table)
                    drawn = answer('232A:076D') & 0xFFFF
                    stub('232A:076D', 2)
                    second = answer('232A:076D') & 0xFFFF
                    reg['extra'][(other + 6) & 0xFFFF] = clamp(form + second - drawn)
                if young:
                    stub('1998:14A5', word, match)
                else:
                    stub('1998:14A5', word, 0 if match else 1)
                if match:
                    stub('1998:154E', word, young)
                    stub('1998:12BE', word)
    else:
        raise KeyError(name)
    return value, calls, {'ds': ds, 'regions': reg, 'frame': bytearray(st['frame'])}
