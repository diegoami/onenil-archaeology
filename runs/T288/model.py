"""T288: the rule of the routine `0AB9:B0F5` (a model, checked against the routine's machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed except the frame pointer (the player number), `st` the state {'ds': the 64 KiB data segment, 'regions': {'teams', 'players', 'p8': the bytes the far
pointers `DS:D7C2`, `D7BE`, `D7BA` point at}, 'frame': the 64 bytes around the caller's frame pointer (the byte at `bp + k` is `frame[32 + k]`), 'ax': AX at the entry}, `script` {stub: [answers]} for `24BC:0259` and
`1B55:4F89` (the low byte of the answer is tested). It returns (None, the calls made in order, the state after).
"""
TEAMS, PLAYERS, P8 = 0xD7C2, 0xD7BE, 0xD7BA     # the far pointers in the data segment (the offset word; the segment is the word after it)
SIDES = 0xD6E4                                  # the two clubs of the match: the words `D6E4` and `D6E6` (the second is the side of the flag)
BASES = 0x0D56                                  # two bytes: the first entry of each side
ENTRIES = 0xCCEF                                # the 25-byte entries
FRAME = 32


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, st, script):
    assert name == 'B0F5'
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    frame = bytearray(st['frame'])
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) & 0xFF if answers else 0

    p = args[0]
    rec = u16(ds, PLAYERS) + (p * 15 & 0xFFFF)                      # the 15-byte record
    rec8 = u16(ds, P8) + (p << 3 & 0xFFFF)                           # the 8-byte record
    seg = u16(ds, PLAYERS + 2)
    side = int(reg['p8'][rec8 & 0xFFFF] == u16(ds, SIDES + 2))         # 1: the player's byte +0 is the club of `D6E6`
    other = int(side == 0)

    def squad_word(count):                                           # the word `count` of the other side's club squad (the list at the record - 2)
        club = u16(ds, SIDES + 2 * other)
        return u16(reg['teams'], u16(ds, TEAMS) + (club * 0x3E & 0xFFFF) + 2 * count - 0x40)

    if reg['p8'][(rec8 + 6) & 0xFFFF] < 2:
        calls.append(('00F8', 7, seg, (rec + 0xB) & 0xFFFF))
    else:
        entry = (ds[BASES + side] + (frame[FRAME + 4] | frame[FRAME + 5] << 8)) * 0x19 + ENTRIES & 0xFFFF
        count = 0
        if ask('0259', 7, reg['players'][(rec + 0xB) & 0xFFFF]):
            count = 0xC
            seen = set()                                                    # a count that comes round again ends the loop (the routine's never does: a wrong reading must not loop)
            while count not in seen:
                seen.add(count)
                count -= 1
                if count == 1 or squad_word(count) == u16(ds, entry + 0x14):
                    break
        seen = set()
        while count not in seen:
            seen.add(count)
            count += 1
            if count > 0xB:
                count = 0
            if count < 2 or not ask('4F89', u16(ds, ((ds[BASES + other] + count) * 0x19 + ENTRIES + 0xE) & 0xFFFF)):
                break
        calls.append(('00F8' if count == 0 else '00D5', 7, seg, (rec + 0xB) & 0xFFFF))
        word = squad_word(count) if count > 1 else 0
        ds[(entry + 0x14) & 0xFFFF], ds[(entry + 0x15) & 0xFFFF] = word & 0xFF, word >> 8
    calls.append(('10B9',))
    return None, calls, {'ds': ds, 'regions': reg, 'frame': frame}
