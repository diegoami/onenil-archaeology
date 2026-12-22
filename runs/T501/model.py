"""T501: the rule of the record finder `1B55:5C6E(list, id)` (a model, checked against the routine's machine code).

`rule(name, args, ds, regions, script)` returns (the answer: AX, the calls (none), ds, regions). `args` in the order pushed: (id, segment, offset); `regions['memory']` is the memory at segment 0x6000, where the club's twenty words
(its squad list, 2 bytes a place from the offset) are read. The answer is the first place from 1 to 20 whose word equals the id, 0 when none does (an id of 0 finds the first empty place).
"""
SIZES = {'memory': 0x400}
PLACES = 20


def rule(name, args, ds, regions, script):
    if name != '5C6E':
        raise ValueError(name)
    memory = bytes(regions.get('memory', b'')).ljust(SIZES['memory'], b'\0')
    ident, segment, offset = args
    place = 0
    for k in range(1, PLACES + 1):
        if int.from_bytes(memory[offset + 2 * k - 2:offset + 2 * k], 'little') == ident & 0xFFFF:
            place = k
            break
    return place, [], bytearray(ds), {'memory': memory}
