"""T319: the rule of the competitions' and squad's leaves `1B55:678A` (the clearing of a player's rows), `06E8:08A3` (the pairing of a cup's entrants) and `1B55:3C82` (the swap of club blocks) (a model, checked against the
routines' machine code).

`rule(name, args, ds, rows, rows15, script)`: `args` the words the routine takes (`678A`: [id]; `08A3`: [n, c, b, a] (the first pushed first); `3C82`: none), `ds` the 64 KiB data segment (changed on a copy), `rows` the 8-byte
rows `DS:D7BA` points at, `rows15` the 15-byte rows `DS:D7BE` points at, `script` {stub: [answers]} for what the routines call and the model does not compute: `24BC:0D01(n)` (the library's `random(n)`) and the recorded
`1B55:3B99(...)`. It returns (the calls made in order, ds, rows, rows15).

`24BC:0222` (a fill) and `24BC:0203` (a swap of two byte runs) are the library's, run with the routines.
"""
SLOTS = 0xD4FB                               # DS:D4FB + k: the club numbers of the entrants (a byte each; k from 1)
BLOCKS = 0xD7D5                              # DS:D7D5 + k: the 8-byte blocks of a list that `3C82` swaps
BLOCK = 8
ROW8, ROW15 = 8, 15
SWAP_TABLES = (0x1139, 0x114B)               # DS:1139 + 6 a + i, DS:114B + 6 a + i: the offsets (from DS:D7D5) of the two blocks swapped
CHOICES = 3                                  # `3C82`: a := random(3)
SWAPS = 6                                    # `3C82`: i = 1 ... 6
PAIRS_PER_STEP = 2                           # `08A3`: two picks for each pair


def rule(name, args, ds, rows, rows15, script):
    ds, rows, rows15 = bytearray(ds), bytearray(rows), bytearray(rows15)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def swap(first, second, count):           # `24BC:0203`: the two runs of bytes exchange
        for i in range(count):
            a, b = (first + i) & 0xFFFF, (second + i) & 0xFFFF
            ds[a], ds[b] = ds[b], ds[a]

    if name == '678A':
        who = args[0]
        for i in range(ROW8):
            rows[who * ROW8 + i] = 0
        for i in range(ROW15):
            rows15[who * ROW15 + i] = 0
    elif name == '08A3':
        n, c, b, a = args
        for _ in range(n // 2):
            for _ in range(PAIRS_PER_STEP):
                pick = ask('0D01', n)
                swap(SLOTS + pick, SLOTS + n, 1)
                n -= 1
            calls.append(('3B99', a & 0xFF, b & 0xFF, c & 0xFF, ds[(SLOTS + n + 2) & 0xFFFF], ds[(SLOTS + n + 1) & 0xFFFF]))
    elif name == '3C82':
        which = ask('0D01', CHOICES)
        for i in range(1, SWAPS + 1):
            swap(BLOCKS + ds[SWAP_TABLES[0] + 6 * which + i], BLOCKS + ds[SWAP_TABLES[1] + 6 * which + i], BLOCK)
    else:
        raise ValueError(name)
    return calls, ds, bytes(rows), bytes(rows15)
