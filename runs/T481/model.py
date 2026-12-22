"""T481: the rules of the player-club gate `1B55:7B19(player, club)` and of the message routine `232A:0098(flag, message)` (a model, checked against the routines' machine code).

`rule(name, args, ds, regions, script)` returns (the answer: AX of `7B19`, AL of `0098`, the calls to the stubs in order, ds, regions). `args` in the order pushed: (player, club) and (flag, segment, offset).
`regions['players']` holds the 8-byte player records (`DS:D7BA`); `regions['message']` is the memory at segment 0x6000 the message string is read from.
`script['265B']` gives `1B55:265B(club)`, the club's rank (a word, read as signed by the routine). `24BC:0702(message)` shows a Pascal string: the stub records its far pointer and the string.
"""
SS_SEG = 0x9000
LOCAL = 0xFF92                  # the offset of the routine's copy of the message on the stack (bp - 0x52)
SIZES = {'players': 0x2000, 'message': 0x400}
LIMIT = 0x50                    # a message is cut to 80 characters


def rule(name, args, ds, regions, script):
    ds = bytearray(ds)
    regions = {k: bytearray(bytes(regions.get(k, b'')).ljust(size, b'\0')) for k, size in SIZES.items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []
    if name == '7B19':
        player, club = args
        if not queue.get('265B'):
            raise ValueError('the script is exhausted')
        rank = queue['265B'].pop(0) & 0xFFFF
        calls.append(('265B', club))
        level = (regions['players'][(player * 8 + 4) & 0xFFFF] - LIMIT)       # a word: the byte less 0x50, from -80 to 175; AH is left as its high byte: 0xFF below 0x50, else 0
        rank = rank - 0x10000 if rank >= 0x8000 else rank                     # the compare is signed (jle)
        return (0xFF00 if level < 0 else 0) | int(level > rank), calls, ds, {k: bytes(v) for k, v in regions.items()}
    if name == '0098':
        flag, segment, offset = args
        if flag & 0xFF:
            n = min(regions['message'][offset], LIMIT)
            calls.append(('0702', LOCAL, SS_SEG, (n, *regions['message'][offset + 1:offset + 1 + n])))
        return flag & 0xFF, calls, ds, {k: bytes(v) for k, v in regions.items()}
    raise ValueError(name)
