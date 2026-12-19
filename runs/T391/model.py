"""T391: the lineup sort `0AB9:164F()` of the watched engine: a model checked against its machine code (`sort_oracle.py`).

`data` is the data segment's whole image; the state holds `p8` ({id: bytes}) and `clubs` ({club: 62 bytes}). The function returns (the calls the stubs see, the data segment after it, the club records after it).
"""
ENTRY = 0xCCEF


def sort_squads(state, data, values):
    """For each side `s` (0, 1) with its club's record of 20 squad words: (1) the sum of `p8[4]` of the available players (`1B55:4F89` = 0) among the first 11, divided by 22 (the runtime's long division), plus 1, is
    stored in the word `DS:D12A + 2 (s == 0)` (the other side's slot); (2) a key per squad slot 1..11: `p8[6]` of its player, or 14 when not available; (3) a selection sort of the slots 1..11 by that key (a slot
    `j > i` with a smaller key swaps with `i`): the squad words, the keys, the scene entries `DS:CCEF + 25 (DS:0D56[s] + slot)`, the score words `DS:D146 + 0x28 s + 2 slot` and the flag bytes `DS:D197 + 0x14 s + slot`
    are swapped, and `DS:D09F` and `DS:D0A0` follow a swapped entry; (4) `8599(index, entry)` for the 11 entries. After the second side: `10B9`, `03BB`, `1539`, `3155`, `21D7`, and `DS:CD14`, `DS:CE27` := 0."""
    data = bytearray(data)
    clubs = {k: bytearray(v) for k, v in state['clubs'].items()}
    events = []
    for side in range(2):
        club = data[0xD6E4 + 2 * side]
        rec = clubs[club]

        def squad(k):
            return rec[2 * k - 2] | rec[2 * k - 1] << 8

        total = 0
        for k in range(1, 12):
            pid = squad(k)
            events.append(('avail', (pid,)))
            if values['avail'].pop(0) & 0xFF == 0:
                total += state['p8'][pid][4]
        at = (0xD12A + 2 * int(side == 0)) & 0xFFFF
        data[at:at + 2] = (((total // 22) + 1) & 0xFFFF).to_bytes(2, 'little')
        key = {}
        for k in range(1, 12):
            pid = squad(k)
            events.append(('avail', (pid,)))
            key[k] = 0xE if values['avail'].pop(0) & 0xFF else state['p8'][pid][6]
        base = data[0xD56 + side]
        for i in range(1, 11):
            for j in range(i + 1, 12):
                if key[j] >= key[i]:
                    continue
                rec[2 * i - 2:2 * i], rec[2 * j - 2:2 * j] = bytes(rec[2 * j - 2:2 * j]), bytes(rec[2 * i - 2:2 * i])
                key[i], key[j] = key[j], key[i]
                a, b = (ENTRY + 0x19 * (base + i)) & 0xFFFF, (ENTRY + 0x19 * (base + j)) & 0xFFFF
                data[a:a + 0x19], data[b:b + 0x19] = bytes(data[b:b + 0x19]), bytes(data[a:a + 0x19])
                a, b = (0xD146 + 0x28 * side + 2 * i) & 0xFFFF, (0xD146 + 0x28 * side + 2 * j) & 0xFFFF
                data[a:a + 2], data[b:b + 2] = bytes(data[b:b + 2]), bytes(data[a:a + 2])
                a, b = (0xD197 + 0x14 * side + i) & 0xFFFF, (0xD197 + 0x14 * side + j) & 0xFFFF
                data[a], data[b] = data[b], data[a]
                for cell in (0xD09F, 0xD0A0):
                    if data[cell] == (base + j) & 0xFF:
                        data[cell] = (base + i) & 0xFF
                    elif data[cell] == (base + i) & 0xFF:
                        data[cell] = (base + j) & 0xFF
        for k in range(base + 1, base + 12):
            events.append(('place', (k, (ENTRY + 0x19 * k) & 0xFFFF)))
    events += [('marks', ()), ('call3bb', ()), ('call1539', ()), ('call3155', ()), ('call21d7', ())]
    data[0xCD14:0xCD16] = bytes(2)
    data[0xCE27:0xCE29] = bytes(2)
    return events, bytes(data), {k: bytes(v) for k, v in clubs.items()}
