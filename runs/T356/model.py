"""T356: the rule of the league file's loader `1B55:0730(mode)`: the order and sizes of the file's reads, and the 3920 player pairs that become the bytes `+1` and `+3` of the 8-byte player records (a model, checked against the routine's machine code).

`rule(name, args, st, script)`: `args` (mode,), `st` {'ds': the 64 KiB data segment, 'regions': {'players', 'table': the bytes the far pointers `DS:D7BA` (the player records) and `DS:D7D2` (the game record) point at}, 'frame', 'ax'},
`script` {'R20': the bytes the harness gives the reads whose destination is the player records' region, in order}. The stubs' names are `SEG:ADDR`; each file read `232A:1208(dest, count)` is recorded (a destination in the player records' region gets
`count` scripted bytes; the others only record). `24BC:0222` (a fill) runs as the listing has it. It returns (None, the calls made in order, the state after).
"""
DS_SEG = 0x2864
PLAYERS, TABLE = 0xD7BA, 0xD7D2                  # the far pointers in the data segment (the offset word; the segment is the word after it)
PLAYERS_SEG = 0x6000                             # the player records' region's segment (the harness's)
BP = 0xFFE8
PLAYER_COUNT = 0xF50                             # 3920 players


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, st, script):
    if name != '0730':
        raise KeyError(name)
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    stream = list(script.get('R20', []))
    calls = []

    def pointer(at):                                  # the far pointer stored at `DS:at`: (segment, offset)
        return u16(ds, at + 2), u16(ds, at)

    def read(segment, offset, count):                 # `232A:1208(destination, count)`
        calls.append(('232A:1208', segment, offset, count))
        if segment == PLAYERS_SEG:
            for i in range(count):
                reg['players'][(offset + i) & 0xFFFF] = (stream.pop(0) if stream else 0) & 0xFF

    calls.append(('232A:0507', 0x10, 1, 0x50, 0x19, 0x19, DS_SEG, 0xDD5C))
    if args[0] & 0xFF:
        calls.append(('1B55:05D8', BP))
    calls.append(('1B55:013C',))
    calls.append(('1B55:0055', DS_SEG, 0xD68C))
    for at, count in ((0xDCD8, 1), (0xDCDA, 2), (0xDCE0, 1), (0xD790, 2), (0xDCE6, 0x70)):       # the header: R01 ... R05
        read(DS_SEG, at, count)
    for at, count in ((0xD7B2, 0xB00), (0xD7B6, 0xB0)):                                            # R06, R07: far destinations
        read(*pointer(at), count)
    read(DS_SEG, 0xD7D6, 0xB0)                                                                     # R08
    for at, count in ((0xDCD4, 0x3E9), (0xDCCC, 0x2B03), (0xDCD0, 0x3E9)):                         # R09 ... R11
        read(*pointer(at), count)
    pool = (u16(ds, 0xD790) + 1) & 0xFFFF                                                          # R12: the pool is allocated, then read: N + 1 bytes
    calls.append(('24BC:1485', DS_SEG, 0xD7A2, pool))
    read(*pointer(0xD7A2), pool)
    for at, count in ((0xD7A6, 0x1EA4), (0xD7AA, 0xF51), (0xD7AE, 0xF51)):                         # R13 ... R15
        read(*pointer(at), count)
    for at, count in ((0xD886, 0xB0), (0xD936, 0xB0), (0xDA96, 0x210), (0xD9E6, 0xB0)):            # R16 ... R19
        read(DS_SEG, at, count)
    segment, offset = pointer(PLAYERS)
    for k in range(1, PLAYER_COUNT + 1):                                                           # R20: player k's byte +1, then its byte +3
        read(segment, (offset + 8 * k + 1) & 0xFFFF, 1)
        read(segment, (offset + 8 * k + 3) & 0xFFFF, 1)
    calls.append(('24BC:1054',))
    fill = (u16(ds, TABLE) + 0xF2) & 0xFFFF                    # `24BC:0222(game + 0xF2, 5, 1)`: five bytes := 1
    for i in range(5):
        reg['table'][(fill + i) & 0xFFFF] = 1
    calls.append(('232A:0507', 0x10, 0x1A, 0x3F, 0xE, 0x19, DS_SEG, 0xDD5C))
    return None, calls, {'ds': ds, 'regions': reg, 'frame': bytearray(st['frame'])}
