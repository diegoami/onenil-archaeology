"""T383: the list-screen loop `0AB9:0B53()` of the watched engine: a model checked against its machine code (`menu_oracle.py`).

`data` is the data segment's whole image. The function returns (the calls the stubs see, the data segment after it).
"""


def word(data, at):
    return data[at & 0xFFFF] | data[(at + 1) & 0xFFFF] << 8


def menu(data, values):
    """The screen of the list at `DS:A52A` (6-byte entries, the first byte `0xFF` for an empty one) as it is drawn and moved by the keys: with `DS:0380` the entry the list starts at (0: nothing is done), the screen
    behind it is saved (`26C9:0A12`), the word `DS:1A1C` is set from `DS:0976[DS:CF47 < 0]`; each pass draws 17 rows (`232A:0507` for an empty entry, else `09BD` and a step `24BC:042B(-1)` of the index) and reads a key
    (`232A:099B`, into `DS:DE88`): 5/0xB step the cursor back `DS:0974[key == 0xB]` times (not when the last row drawn was empty), 6/0xC forward that many times (never past `DS:0380`), 9 back to the first filled entry then
    17 forward, 0xA to `DS:0380`; the keys 1 and 2 end the loop with the screen restored and `DS:DE88 = 0`."""
    data = bytearray(data)
    events = []
    start = word(data, 0x380)
    if start == 0:
        return events, bytes(data)
    events.append(('move', (0xFA0, word(data, 0xD096), word(data, 0xD08A))))        # 0B70: `26C9:0A12(DS:D08A, DS:D096, 0x0FA0)`: the first word of the pointers
    data[0x1A1C:0x1A1E] = bytes(data[(0x976 + 2 * int(data[0xCF47] >= 0x80)) & 0xFFFF:][:2])
    wide = word(data, 0x1A1C)
    events.append(('copy', (0xDD58, 0x1A1C)))                                        # 0BA9: `232A:052F(DS:1A1C, DS:DD58)`
    events.append(('copy', (0xDD58, 0x1A82)))                                        # 0BB8
    cur = start

    def step(direction):
        events.append(('step', (direction,)))
        return values['step'].pop(0) & 0xFFFF

    def empty(index):
        return data[(0xA52A + 6 * index) & 0xFFFF] == 0xFF

    while True:
        index = cur
        for row in range(0x11, 0, -1):
            last_empty = empty(index)
            if last_empty:
                events.append(('fill', (row + 6, row + 6, (wide - 0x16F) & 0xFFFF, (wide - 0x18F) & 0xFFFF, 0)))
            else:
                events.append(('item', ((wide - 0x18F) & 0xFFFF, row + 6, index)))
                index = step(0xFFFF)
        events.append(('key', ()))
        data[0xDE88] = values['key'].pop(0) & 0xFF
        key = data[0xDE88]
        if key in (5, 0xB):
            if not last_empty:
                for _ in range(data[0x974 + int(key == 0xB)]):
                    cur = step(0xFFFF)
        elif key in (6, 0xC):
            for _ in range(data[0x974 + int(key == 0xC)]):
                if cur != word(data, 0x380):
                    cur = step(1)
        elif key == 9:
            while not empty(cur):
                cur = step(0xFFFF)
            for j in range(1, 0x12):
                if cur != word(data, 0x380):
                    cur = step(1)
        elif key == 0xA:
            cur = word(data, 0x380)
        if 1 <= data[0xDE88] <= 2:
            break
    events.append(('move', (0xFA0, word(data, 0xD08A), word(data, 0xD096))))         # 0D72: `26C9:0A12(DS:D096, DS:D08A, 0x0FA0)`
    data[0xDE88] = 0
    return events, bytes(data)
