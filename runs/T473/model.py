"""T473: the rule of the player-name printer `1B55:1FF1(player, row, column)` (a model, checked against the routine's machine code).

`rule(name, args, ds, regions, script)` returns (None, the calls to the stubs in order, ds, regions). `args` = (player, row, column) in the order pushed. `regions` holds the 8-byte player records (`records`: byte +6 is the player's class) and the table of first letters (`initials`, one byte a player).
`script` gives `1B55:724A(player, class)` (a word) and `1B55:44DC` (the player's name, a byte string). `232A:041B(screen, column, row, string, word)` and `232A:039D(screen, column, row, string)` draw. The pushes of a byte carry the stale high byte the machine had: it is modelled.
"""
DS_SEG, SS_SEG, BUFFER = 0x2864, 0x9000, 0xFEE0        # the data segment, the stack segment and the routine's string (bp - 0x104)
SCREEN = 0xDD5C                                        # DS:DD5C: the screen buffer the text goes to
SIZES = {'records': 0x2000, 'initials': 0x400}
MARKS, LETTERS = 0x8708, 0x8716                        # DS:8708 + class, DS:8716 + class: two bytes of the class's mark


def rule(name, args, ds, regions, script):
    if name != '1FF1':
        raise ValueError(name)
    ds = bytearray(ds)
    regions = {k: bytearray(bytes(regions.get(k, b'')).ljust(size, b'\0')) for k, size in SIZES.items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub):
        answers = queue.get(stub, [])
        if not answers:
            raise ValueError('the script is exhausted')
        return answers.pop(0)

    player, row, column = args
    if player == 0:
        return None, calls, ds, {k: bytes(v) for k, v in regions.items()}
    kind = regions['records'][(player * 8 + 6) & 0xFFFF]
    value = ask('724A') & 0xFFFF
    calls.append(('724A', kind, player))                                  # the words, the last pushed first
    letter = regions['initials'][player & 0xFFFF]
    stale = (player >> 8) << 8                                            # AH after `mov ax, [player]`: the pushes of the next two bytes carry it
    calls.append(('041B', SCREEN, DS_SEG, stale | (column & 0xFF), stale | (row & 0xFF), BUFFER, SS_SEG, value, (1, letter)))
    name_bytes = bytes(ask('44DC'))
    calls.append(('44DC', player, BUFFER, SS_SEG))
    calls.append(('039D', SCREEN, DS_SEG, (column + 2) & 0xFFFF, row & 0xFF, BUFFER, SS_SEG, (len(name_bytes), *name_bytes)))
    calls.append(('041B', SCREEN, DS_SEG, (column + 0xE) & 0xFFFF, row & 0xFF, BUFFER, SS_SEG, ds[(MARKS + kind) & 0xFFFF], (1, ds[(LETTERS + kind) & 0xFFFF])))
    return None, calls, ds, {k: bytes(v) for k, v in regions.items()}
