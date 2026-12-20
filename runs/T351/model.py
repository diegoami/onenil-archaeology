"""T351: the rule of the substitution routine `0AB9:A94B(flag, side, index, list)`: a model checked against its machine code (`swap_oracle.py`).

`data` is the data segment's whole image (the committed bytes with the state's writes); the state holds `clubs` ({club: 62 bytes}), `p8` ({id: bytes}), `p15` ({id: bytes}) and `scene` (the list's words: the far
pointer argument); `values` the stubs' answers. `substitute` returns (the events the stubs see, the club's record, the byte +6 of each 8-byte record, the data segment's whole image).
"""


def word(data, at):
    return data[at & 0xFFFF] | data[(at + 1) & 0xFFFF] << 8


def signed(b):
    return (b ^ 0x80) - 0x80


def substitute(state, data, flag, side, index, values):
    data = bytearray(data)
    p8 = {k: bytearray(v) for k, v in state['p8'].items()}
    events = []
    club = data[0xD6E4 + 2 * side]                                                    # the word `DS:D6E4 + 2 side` (a club number)
    record = bytearray(state['clubs'][club])
    listing = state['scene']
    base = data[0xD56 + side]                                                         # A9A3: the byte `DS:0D56[side]`
    slot = (index - base) & 0xFFFF                                                    # the squad slot of this entry (1 ...), A9AB-A9B0
    player = word(data, 0xCCFD + 0x19 * index)                                        # A956, AA05: the word `DS:CCFD + 25 index`: the entry's player
    in_play = p8[player][6]                                                           # his byte +6 (A967, AA36)
    on = data[0xD6E0 + side]                                                          # `DS:D6E0[side]` (A991)
    marked = bool(data[0xD6DD] and in_play == 0 and data[0xD6DE + side] == 0)        # A94F-A981: the byte [bp - 3]
    if on + marked == 0:                                                              # A99B
        listed = word(listing, 2 * slot - 2)
        if signed(state['p15'][listed][8]) < 1:                                       # A9C2-A9C7: a signed byte against 1
            events.append(('notice', (index,)))                                       # A9D1: `A837(list, index)`
        return events, bytes(record), {k: v[6] for k, v in p8.items()}, bytes(data)  # A9D4, A9D7-A9F0: no more than the first
    for i in range(0xE):
        data[0xD076 + i] = 0                                                          # A9F3-A9FC: `24BC:0222(DS:D076, 14, 0)`
    events.append(('frame', ()))                                                      # AA01: `A8A0(bp)`
    events.append(('choose', (player,)))                                              # AA05-AA13: `9882(player, list)`
    chosen = values['choose'].pop(0) & 0xFFFF
    if chosen == 0:
        if flag != 0 or (in_play == 0 and on > 0):                                    # AA1F-AA48: the flag, else the entry not in play and a non-zero `DS:D6E0[side]`
            events.append(('pick', ()))                                               # AA4F
            pick = values['pick'].pop(0) & 0xFFFF
            events.append(('find', (in_play, pick)))                                  # AA6D: `500B(list, 0B76's answer, byte +6)`
            chosen = values['find'].pop(0) & 0xFFFF
    if chosen == 0:
        if in_play == 0:
            events.append(('notice', (index,)))                                       # AA9B: `A837(list, index)`
        return events, bytes(record), {k: v[6] for k, v in p8.items()}, bytes(data)
    other = word(record, 2 * chosen - 2)
    p8[other][6] = in_play                                                            # AAE4-AAEA: the slot's player takes the entry's byte +6
    swap_a = 2 * chosen - 2
    swap_b = 2 * slot - 2
    record[swap_a:swap_a + 2], record[swap_b:swap_b + 2] = record[swap_b:swap_b + 2], record[swap_a:swap_a + 2]       # AB20: `Swap(record + 2 slot - 2, record + 2 chosen - 2, 2)`
    for a, b, n in ((0xD146 + 0x28 * side + 2 * chosen, 0xD146 + 0x28 * side + 2 * slot, 2), (0xD197 + 0x14 * side + chosen, 0xD197 + 0x14 * side + slot, 1)):
        data[a:a + n], data[b:b + n] = data[b:b + n], data[a:a + n]                  # AB63, ABA0: the score words, then the flag bytes
    events.append(('after', (chosen, index, side)))                                   # ABAF: `AEB8(side, index, slot)`
    return events, bytes(record), {k: v[6] for k, v in p8.items()}, bytes(data)
