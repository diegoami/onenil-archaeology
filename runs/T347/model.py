"""T347: the rule of the entity's step `0AB9:7423(record)`: a model checked against its machine code (`step_oracle.py`).

`rec` is the 0x30-byte record; `data` the data segment's whole image (the committed bytes with the state's writes); `values` the stubs' answers by name. `step` returns (the events the stubs see,
the record afterwards, the data segment's bytes `DS:D0A0`, `D09E`, `D0B8` and `D0BB` afterwards).
"""


def signed(b):
    return (b ^ 0x80) - 0x80


def step(rec, data, values):
    rec = bytearray(rec)
    ds = {0xD0A0: data[0xD0A0], 0xD09E: data[0xD09E], 0xD0B8: data[0xD0B8], 0xD0BB: data[0xD0BB]}
    events = []

    def ask(name):
        return values[name].pop(0)

    def tail():
        rec[0xB:0xD] = bytes(2)                                                        # 7588-758D: the timer word is cleared
        ds[0xD0BB] = 0                                                                 # 7591
        return events, bytes(rec), ds

    def product_below_zero():
        """`1ECC(DS:CCEF + 25 * DS:D09F)` as a signed byte, times the record's byte +1 as a signed byte: is the low word negative (`jge` not taken)."""
        events.append(('facing', ()))
        facing = ask('facing') & 0xFF
        word = (signed(facing) * signed(rec[1])) & 0xFFFF
        return bool(word & 0x8000)

    x = (rec[0] + rec[7]) & 0xFF                                                       # 742A-7434: the position word's low byte plus byte +7
    y = (rec[1] + rec[9]) & 0xFF                                                       # 7437-743B: its high byte plus byte +9
    timer = rec[0xB] | rec[0xC] << 8
    if timer:
        timer -= 1                                                                     # 743E-7445: the word +0xB counts down to 0
        rec[0xB:0xD] = timer.to_bytes(2, 'little')
    if rec[0xE]:
        events.append(('speed', ()))                                                   # 7449-7455: `1998:0B3F(record)`
        rec[0xE] = 1 if ask('speed') & 0xFFFF > 2 else 0                               # 745A-7468: the byte +0xE is 1 while the answer is above 2
    else:
        rec[0xE] = 0
    events.append(('inside', (x | y << 8,)))                                           # 746C-746F: `1998:081B(the new position)`
    if ask('inside') & 0xFF:
        rec[0], rec[1] = x, y                                                          # 7478-747E: the word +0 := the new position
    events.append(('place', ()))                                                       # 7486: `1998:0A16(record)`
    events.append(('edge', (rec[0] | rec[1] << 8,)))                                   # 748E-7491: `1998:084B(the word +0)`
    if ask('edge') & 0xFF:
        return events, bytes(rec), ds                                                  # 7496-749A: past the edge: the step ends here, the timer word stays
    events.append(('mark', (2,)))                                                      # 749D-749F: `1998:01E0(2)`
    recover = False
    if data[0xD0A1] > 0:                                                               # 74A4-74A9
        if abs(signed(rec[0])) > 1:
            recover = True                                                             # 74B7-74BA
        elif product_below_zero():
            recover = True                                                             # 74DB-74DD
        if recover:
            events.append(('cond', ()))                                                # 74DF: `6D83()`
            if not ask('cond') & 0xFF:
                events.append(('recover', ()))                                         # 74E6: `6DC0()`, then the step ends (the timer word and DS:D0BB stay)
                return events, bytes(rec), ds
    ds[0xD0A0] = ds[0xD09E] = ds[0xD0B8] = 0                                           # 74EC-74FB
    if abs(signed(rec[0])) <= 1:
        events.append(('a55ef' if product_below_zero() else 'a54e2', ()))              # 7507-7534
    elif abs(signed(rec[1])) < 0x26:
        events.append(('a59b7', ()))                                                   # 7539-754B
    elif product_below_zero():
        events.append(('a5a06', ()))                                                   # 7550-7573
    else:
        events.append(('side', ()))                                                    # 7578: `1CD6()`
        events.append(('a5a81', (0, 1 if not ask('side') & 0xFF else 0)))              # 757B-7585: `5A81(1 if the side is 0, else 0; 0)`, top of the stack first
    return tail()
