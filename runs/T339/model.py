"""T339: the rule of three small routines of the watched engine, as a model checked against their machine code (`watch_oracle.py`).

`table_lookup(state, data, pid, k)` is `0AB9:9F6E(pid, k)`, `scene_fill(state, data, role, values)` is `0AB9:8599(record, role)` and `half_time(state, values)` is `0AB9:7D86()`. A state is a dict: `p8`, `p15` ({id: bytes}),
`clubs` ({club: 62 bytes}), `scene` (the 0x30-byte record); `data` is the data segment's whole image (the committed initial bytes with the state's writes).
"""




def table_lookup(state, data, pid, k):
    """`9F6E`: `p8 = [D7BA] + 8 id`; `v = p8[4] + 1`; `t1 = data[957D + 22 p8[7] + k]`; `t2 = data[96B1 + 22 p8[5] + t1]`; the answer `(t2 * v) >> 5` (a 16-bit multiply)."""
    p8 = state['p8'][pid]
    first = data[(0x957D + 0x16 * p8[7] + k) & 0xFFFF]                         # 9F90-9F9E
    second = data[(0x96B1 + 0x16 * p8[5] + first) & 0xFFFF]                    # 9FA9-9FB4
    return ((second * (p8[4] + 1)) & 0xFFFF) >> 5                              # 9F8D, 9FC0-9FC3: `mul` and `shr 5`


def scene_fill(state, data, role, values):
    """`8599(record, role)` on the 0x30-byte record: the byte +7 := role; the slot (`1E9F`) and the side (`1CBB`, a signed byte) of the record choose the player from the club of the side
    (`DS:D6E4 + 2 side`); his id is the record's word +0xE; the byte +0x12 is the smaller of his word `p15[0]` and the club-count routine `4A37(p8[0])` (the routine's low byte), plus 0x20 above age 18 or 0x10 at 18;
    the byte +0x16 is `4F05(id)`. Returns (the events, the record's bytes)."""
    rec = bytearray(state['scene'])
    events = []
    rec[7] = role & 0xFF                                                       # 859D-85A3
    slot = values['slot'].pop(0) & 0xFF
    events.append(('slot',))                                                   # 85AA
    side = values['side'].pop(0) & 0xFF
    side = side - 256 if side & 0x80 else side                                 # 85BB: `cwde`
    events.append(('side',))                                                   # 85B8
    club = data[(0xD6E4 + 2 * side) & 0xFFFF]                                   # 85BE-85C0: the word `DS:D6E4 + 2 side`, a club number (below 256: its high byte is not used here)
    squad = state['clubs'][club]
    pid = squad[2 * slot - 2] | squad[2 * slot - 1] << 8                       # 85C0-85CE: the word `2 * slot` bytes into the club's record, less 0x40 from the next club's base
    rec[0xE:0x10] = pid.to_bytes(2, 'little')                                  # 85D5
    p8, p15 = state['p8'][pid], state['p15'][pid]
    rating = values['rating'].pop(0) & 0xFFFF
    events.append(('rating',))                                                 # 85EC
    rec[0x12] = min(p15[0] | p15[1] << 8, rating) & 0xFF                       # 85F8-8612: the signed 32-bit minimum `24BC:04FA`
    if p8[1] > 0x12:
        rec[0x12] = (rec[0x12] + 0x20) & 0xFF                                  # 8629-8633
    elif p8[1] > 0x11:
        rec[0x12] = (rec[0x12] + 0x10) & 0xFF                                  # 863D-8647
    rec[0x16] = values['form'].pop(0) & 0xFF                                   # 864F-865B
    events.append(('form',))
    return events, bytes(rec)


def half_time(state, data, values):
    """`7D86`: `DS:D09F := DS:0D56[DS:D0AD] + 10`; three calls of `1CD6` (the side in play: a1, a2, a3), `577F(a3, 1)` answers r, `0F94(a2, r, 0, 0x3B)`, `7C3F()`; then `DS:D0C6 := DS:D0C4`.
    Returns (the events, the bytes DS:D09F, DS:D0C6 and DS:D0C7)."""
    events = []
    a = [values['sidenow'].pop(0) & 0xFFFF for _ in range(3)]
    events += [('sidenow', ())] * 3
    r = values['place'].pop(0) & 0xFFFF
    events.append(('place', (1, a[2])))                                        # 7DB7-7DBD: top of the stack first
    events.append(('draw', (0x3B, 0, r, a[1])))                                # 7DC0-7DC5
    events.append(('show', ()))
    d09f = (data[(0xD56 + data[0xD0AD]) & 0xFFFF] + 10) & 0xFF                # 7D8A-7D99: byte `DS:0D56 + DS:D0AD`
    return events, d09f, data[0xD0C4], data[0xD0C5]
