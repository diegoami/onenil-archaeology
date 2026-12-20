"""T363: the sent-off handler `0AB9:6589(entry)` of the watched engine: a model checked against its machine code (`sent_oracle.py`).

`data` is the data segment's whole image (the committed bytes with the state's writes); the state holds `p8` ({id: bytes}) and `clubs` ({club: 62 bytes}). The function returns (the calls the stubs see, the data
segment, the 8-byte records it changed); a pointer argument is dropped from an event.
"""
ENTRY = 0xCCEF


def word(data, at):
    return data[at & 0xFFFF] | data[(at + 1) & 0xFFFF] << 8


def is_human(data, club):
    """`1B55:0E7A`: the club is the byte `DS:DCBA` or `DS:DCBB`."""
    return club in (data[0xDCBA], data[0xDCBB])


def sent_off(state, data, index, values):
    data = bytearray(data)
    p8 = {k: bytearray(v) for k, v in state['p8'].items()}
    events = []
    record = ENTRY + 0x19 * index
    pid = word(data, record + 0xE)                                                   # 6590, 665D: the entry's player (word +0xE)
    given = data[record + 7]                                                         # 659C..: the byte +7 of the entry
    side = values['side'].pop(0) & 0xFF
    events.append(('side', ()))                                                      # 65A1: `1CBB(entry)`
    events.append(('may_lose', (side,)))                                             # 65A5: `6489(side)`
    if values['may_lose'].pop(0) & 0xFF == 0:
        return events, bytes(data), p8                                               # 65A8-65AC: no one may leave
    events.append(('event', (0x33,)))                                                # 65AF: `1DE2(0x33)`: numeric event 51
    events.append(('sound', (word(data, 0xCF3C), 0xCFE)))                            # 65B4-65C0: `1998:09A3(DS:CF56, DS:CF3C, 0x0CFE)`
    side = values['side'].pop(0) & 0xFFFF
    events.append(('side', ()))                                                      # 65CB: `1CBB(entry)`
    events.append(('flags', (pid, side)))                                            # 65D6: `6549(player, side)`
    events.append(('remove', (given,)))                                              # 65E3: `6305(entry byte +7)`
    if word(data, 0xD0B4) < 5:
        data[0xD0B4:0xD0B6] = (word(data, 0xD0B4) + 1).to_bytes(2, 'little')         # 65E6-65ED: the word `DS:D0B4`, below 5
    events.append(('show', ()))                                                      # 65F6: `1998:093F(DS:CF56)`
    events.append(('morale', (record, 1, 0xFFFE)))                                           # 6605: `67D0(entry, 1, -2)`
    for i in range(1, 12):                                                           # 660F-6658: the 11 entries of the other side
        events.append(('side', ()))                                                  # 6618
        other = int(values['side'].pop(0) & 0xFF == 0)                               # 661B-6621: 1 when the side is 0
        rec = ENTRY + 0x19 * (data[0xD56 + other] + i)
        events.append(('present', (rec,)))                                           # 6640: `1CA1(rec)`
        if values['present'].pop(0) & 0xFF == 0:
            events.append(('morale', (rec, 0, 2)))                                        # 6647-6651: `67D0(rec, 0, 2)`
    club = p8[pid][0]
    if is_human(data, club):
        if p8[pid][6] == 0:
            data[0xD6E2] = 1                                                         # 67BD-67C7
        return events, bytes(data), p8
    events.append(('notice', (given, club)))                                              # 66A3: `A837(club record, entry byte +7)`
    i = 1
    while True:                                                                      # 66AD-676B: the first fit replacement
        events.append(('side', ()))                                                  # 66B6
        rec_side = values['side'].pop(0) & 0xFF
        rec = ENTRY + 0x19 * (data[0xD56 + rec_side] + i)
        events.append(('present', (rec,)))                                           # 66D7: `1CA1(rec)`
        if values['present'].pop(0) & 0xFF == 0:
            other = word(data, rec + 0xE)
            if p8[other][6] != p8[other][7] and p8[other][6] == p8[pid][6]:          # 66F1-6728
                events.append(('side', ()))                                          # 6744
                s2 = values['side'].pop(0) & 0xFF
                events.append(('side', ()))                                          # 675A
                s3 = values['side'].pop(0) & 0xFFFF
                events.append(('replace', (1, s3, (data[0xD56 + s2] + i) & 0xFFFF, club)))  # 6760: `A94B(1, side, index, club record)`
                break
        if i == 11:
            break
        i += 1
    for i in range(12, 21):                                                          # 6775-67B9: the bench slots 12..20 of the club's squad
        q = state['clubs'][club][2 * i - 2] | state['clubs'][club][2 * i - 1] << 8
        if p8[q][6] == 0 and p8[q][7] != 0:
            p8[q][6] = p8[q][7]
    return events, bytes(data), p8
