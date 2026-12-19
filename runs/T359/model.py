"""T359: the rule of four quick-event routines, `0AB9:63E3`, `6489`, `6549` and `6305`: a model checked against their machine code (`effect_oracle.py`).

`data` is the data segment's whole image (the committed bytes with the state's writes); the state holds `p8`, `p15` ({id: bytes}) and `game` (the game record's bytes). Each function returns (the events the stubs see,
the data segment's bytes it changed, the 15-byte records it changed); a pointer argument is dropped from an event.
"""
ENTRY = 0xCCEF


def word(data, at):
    return data[at & 0xFFFF] | data[(at + 1) & 0xFFFF] << 8


def signed_byte(b):
    return (b ^ 0x80) - 0x80


def is_human(data, club):
    """`1B55:0E7A`: the club is the byte `DS:DCBA` or `DS:DCBB`."""
    return club in (data[0xDCBA], data[0xDCBB])


def fire(state, data, index, values):
    """`63E3(record)`: the caution's quick effect on the scene entry `index`."""
    data = bytearray(data)
    p15 = {k: bytearray(v) for k, v in state['p15'].items()}
    record = ENTRY + 0x19 * index
    pid = word(data, record + 0xE)                                                   # 63E7-63F5: the entry's player (word +0xE)
    events = [('event', (0x32,))]                                                    # 63FB-63FD: `1DE2(0x32)`: numeric event 50
    events.append(('sound', (word(data, 0xCF3C), 0xEFE)))                            # 6400-640C: `1998:09A3(DS:CF56, DS:CF3C, 0x0EFE)`
    events.append(('wait', ((state['game'][2] * 0x28) & 0xFFFF,)))                   # 6411-641F: `1998:00D6(game[2] * 40)`
    events.append(('show', ()))                                                      # 6424-6429: `1998:093F(DS:CF56)`
    p15[pid][0xB] |= 1 << 4                                                          # 642E-6439: `Include(p15[+0xB], 5)`: the flag bit 5 (the caution)
    events.append(('side', ()))                                                      # 643E-6444: `1CBB(record)`
    side = signed_byte(values['side'].pop(0) & 0xFF)                                 # 6447: `cwde` of its AL
    at = (0xD0D9 + 10 * side) & 0xFFFF
    data[at] = (data[at] + 1) & 0xFF                                                 # 6448-644B: the byte `DS:D0D9 + 10 side` += 1
    if word(data, 0xD0B4) < 5:
        data[0xD0B4:0xD0B6] = (word(data, 0xD0B4) + 1).to_bytes(2, 'little')         # 644F-6456: the word `DS:D0B4`, below 5
    club = state['p8'][pid][0]
    if not is_human(data, club):
        events.append(('raise', (pid,)))                                             # 645D-6480: `1B55:53C6(player)` for a club that is not a human club
    return events, bytes(data), {k: bytes(v) for k, v in p15.items()}


def may_lose(state, data, side, values):
    """`6489(side)`: 1 when the side may lose a player (a human club: fewer than 3 dismissals plus injuries; another club: also more than 11 of its 20 players available), else 0."""
    events = []
    club = data[0xD6E4 + 2 * side]                                                   # the word `DS:D6E4 + 2 side`, a club number
    taken = data[0xD0DA + 10 * side] + data[0xD0DB + 10 * side]                      # 64A9-64BE: the two counters `DS:D0DA`, `D0DB` of the side
    if is_human(data, club):
        return events, int(taken < 3)                                                # 6499-64CB
    available = 0
    for slot in range(1, 21):                                                        # 64CD-650E: the 20 squad words
        pid = state['clubs'][club][2 * slot - 2] | state['clubs'][club][2 * slot - 1] << 8
        events.append(('available', (pid,)))                                         # 64FA-64FE: `1B55:4F89(player)`: 0 = available
        if values['available'].pop(0) & 0xFF == 0:
            available += 1
    if available > 11:
        return events, int(taken < 3)                                                # 6510-653D
    return events, 0


def swap_flags(state, data, pid, side):
    """`6549(player, side)`: the flag bit 6 of `p15[+0xB]` is set, the bit 5 cleared, and the byte `DS:D0DA + 10 side` incremented."""
    data = bytearray(data)
    rec = bytearray(state['p15'][pid])
    rec[0xB] |= 1 << 5                                                               # 655D-6565: `Include(+0xB, 6)`
    rec[0xB] &= ~(1 << 4) & 0xFF                                                     # 656A-6575: `Exclude(+0xB, 5)`
    at = (0xD0DA + 10 * side) & 0xFFFF
    data[at] = (data[at] + 1) & 0xFF                                                 # 657A-6581
    return [], bytes(data), {pid: bytes(rec)}


def remove(state, data, index, values):
    """`6305(index)`: move the scene entry `index` to its place (the word +0 := `DS:0D2E`); in quick mode (`DS:D074` not 0) nothing is drawn."""
    data = bytearray(data)
    events = []
    record = ENTRY + 0x19 * index
    if word(data, record) == word(data, 0xD2E):
        return events, bytes(data)                                                   # 6319-6322: already there
    data[0xCF53] = 1                                                                 # 6325
    data[record + 0x13] = 0xC                                                        # 632A
    data[record + 0x14:record + 0x16] = bytes(2)                                     # 632F-6331
    data[record + 8:record + 10] = bytes(data[0xD30:0xD32])                          # 6335-6338: the word +8 := `DS:0D30`
    saved = (data[0xD0B8], data[0xD0BA])                                             # 633C-634D: `DS:D0B8` and `DS:D0BA` kept and cleared
    data[0xD0B8] = data[0xD0BA] = 0
    if data[0xD074] == 0:                                                            # 6352: not the quick mode: the animation loop
        while True:
            events.append(('draw', ()))                                              # 6359-635F: `72BB(record)`
            for i in range(1, 0x17):                                                 # 6362-639F: the 22 entries
                events.append(('tick', ()))                                          # 636C: `79ED()`
                events.append(('wait', (state['game'][2],)))                       # 636F-637A: `1998:00D6(game[2])`
                events.append(('poll', ()))                                          # 637F: `24BC:0C58()`
                if values['poll'].pop(0) & 0xFF:
                    events.append(('key', ()))                                       # 6388: `232A:099B()`
                events.append(('scene', ()))                                         # 638D-6398: `6E28(entry i)`
            events.append(('finished', ()))                                          # 63A1-63A7: `1F99(record)`
            if values['finished'].pop(0) & 0xFF or data[0xD074] != 0:
                break                                                                # 63AA-63B3
    data[0xD0BA], data[0xD0B8] = saved[1], saved[0]                                  # 63B5-63BE: restored
    data[record:record + 2] = bytes(data[0xD2E:0xD30])                               # 63C1-63C7: the word +0 := `DS:0D2E`
    if data[0xD074] == 0:
        events.append(('scene', ()))                                                 # 63CA-63D4: `6E28(record)`
    data[record + 0x13] = 0                                                          # 63DA
    return events, bytes(data)
