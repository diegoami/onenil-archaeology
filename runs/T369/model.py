"""T369: the rule of the match engine's match driver `0AB9:7C3F` (a model, checked against the routine's machine code).

`rule(name, args, ds, script)`: no arguments, `ds` the 64 KiB data segment (changed on a copy), `script` {stub: [answers]} for what the routine calls and the model does not compute: the near `0AB9:6B2F()` (T349), `1D3A()`, `1C7E(w)`,
`75E5()`, `DD02()`, `7A02()`, `033E()`, `760C()`, `770E(0, DS:CF3C)`, the nested `7B7B(link)` (the low byte of its answer ends the loop when non-zero: the only answer the rule uses), `1998:093F(ptr)` and `232A:022E()`. The stubs do not change the data segment (the
original's callees do: the checker's `DS:D074` is as given). It returns (the calls made in order, ds).
"""
DS_SEG = 0x2864
KEYS, FROZEN_ALL, FROZEN = 0xD0BA, 0xD0A1, 0xD074     # bytes: DS:D0BA and D0A1 are cleared; DS:D074 non-zero: the screens are not drawn
BUSY, HOLD = 0xCF53, 0xD0B8                           # DS:CF53 := 0 before the loop; DS:D0B8 := 0 at the end
LINES = 0xCF2E                                        # DS:CF2E + 7 k (k = 0, 1): two line records; DS:CF3C a third (7 bytes each)
LINE_SIZE, LINE_LAST = 7, 0xCF3C
SECOND_LINE = 1                                       # the last k of the first two


def rule(name, args, ds, script):
    if name != '7C3F':
        raise ValueError(name)
    ds = bytearray(ds)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))

    def done():                                # `7B7B(link)`: the answer ends the loop (a script that never ends it fails here, as the routine never returns)
        calls.append(('7B7B', 'link'))
        return queue['7B7B'].pop(0) & 0xFF

    ds[KEYS] = ds[FROZEN_ALL] = 0
    ask('6B2F')
    ask('1D3A')
    if ds[FROZEN] == 0:
        ask('1C7E', 1)
        ask('75E5')
    ds[BUSY] = 0
    while True:
        if ds[FROZEN]:
            ask('DD02')
        else:
            ask('7A02')
            if ds[FROZEN] == 0:
                ask('033E')
                ask('760C')
                ask('770E', 0, DS_SEG, LINE_LAST)
        if done():
            break
    if ds[FROZEN] == 0:
        for k in range(SECOND_LINE + 1):
            ask('093F', DS_SEG, LINES + LINE_SIZE * k)
        ask('093F', DS_SEG, LINE_LAST)
    ds[HOLD] = 0
    ask('022E')
    return calls, ds
