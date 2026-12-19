"""T332: the rule of the match's end `0AB9:E008` (the result written, a drawn knockout tie decided on penalties, the tie-break flag put on the winner's calendar entry, the result screen's key loop), a model checked against the routine's machine code.

`rule(name, args, st, script)`: `st` {'ds': the 64 KiB data segment, 'regions': {'teams', 'res', 'cal': the bytes the far pointers `DS:D7C2`, `D7CE`, `D7CA` point at}, 'frame': the 64 bytes around the caller's frame pointer (the byte at `bp + k` is
`frame[32 + k]`: the week at `+4`, the club at `+6`), 'ax'}, `script` {stub: [answers]}: `0AB9:D904` the knockout test's answers (the low byte), `0AB9:8434` the penalty shoot-out's two goal bytes (`DS:D0C4`, `D0C5`),
`232A:099B` the keys (left in `DS:DE88`; the key 1 when none is left), `26C9:1986` the actions (0 when none is left). The other stubs answer 0. It returns (None, the calls made in order, the state after).
"""
TEAMS, RES, CAL = 0xD7C2, 0xD7CE, 0xD7CA        # the far pointers in the data segment (the offset word; the segment is the word after it)
DS_SEG = 0x2864
RES_SEG = 0x5401                                 # the results region's segment (the harness's)
FRAME = 32


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, st, script):
    if name != 'E008':
        raise KeyError(name)
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    frame = bytearray(st['frame'])
    queue = {k: list(v) for k, v in script.items()}
    calls = []
    week, club = u16(frame, FRAME + 4), u16(frame, FRAME + 6)

    def answer(stub, default=0):
        return queue[stub].pop(0) if queue.get(stub) else default

    def stub(stub_name, *words):
        calls.append((stub_name, *words))

    def result_pointer():                                 # the byte of the club's result in the week
        return (u16(ds, RES) + (club * 0x3A & 0xFFFF) + week - 0x3B) & 0xFFFF

    def venue_at(c):                                      # the offset of the calendar's third byte of the club `c` in the week
        return (u16(ds, CAL) + (c * 0xAE & 0xFFFF) + (week * 3 & 0xFFFF) - 0xAF) & 0xFFFF

    def store_result():                                   # `232A:01C5` stores the goals, `DS:D0C4` and `D0C5` swapped
        ds[0xD086], ds[0xD087] = ds[0xD0C5], ds[0xD0C4]
        stub('232A:01C5', u16(ds, 0xD086), RES_SEG, result_pointer())

    for team in (0, 1):                                   # the 11 players of each of the two teams
        record = (u16(ds, TEAMS) + (u16(ds, 0xD6E4 + 2 * team) * 0x3E & 0xFFFF) - 0x3E) & 0xFFFF
        for i in range(1, 12):
            stub('1998:186C', u16(reg['teams'], record + 2 * i - 2))
    for near in ('0AB9:7D86', '0AB9:7D53', '0AB9:7DD3', '232A:022E'):
        stub(near)
    store_result()
    if ds[0xD2A] and answer_d904(stub, answer, club, week):
        stub('0AB9:7E73')
        stub('0AB9:7EBE')
        store_result()
        ds[0xD0B6] = 0
        if answer_d904(stub, answer, club, week):
            stub('0AB9:8434')
            ds[0xD0C4], ds[0xD0C5] = answer('0AB9:8434') & 0xFF, answer('0AB9:8434') & 0xFF
            if ds[0xD0C5] > ds[0xD0C4]:                   # the club won the shoot-out: its own entry gets the flag
                target = venue_at(club)
            else:                                         # else its opponent's entry in the same week
                target = venue_at(reg['cal'][(venue_at(club) - 1) & 0xFFFF])
            reg['cal'][target] = (reg['cal'][target] & 0xF) + 0x80 & 0xFF
        stub('232A:022E')
    if not ds[0xD074]:
        if ds[0xD0C5] != ds[0xD0C4]:
            stub('0AB9:7CD4')
        stub('0AB9:7D53')
        stub('0AB9:B42E')
        ds[0xDD56] = 1
        while True:
            stub('232A:052F', DS_SEG, 0x4B12, DS_SEG, 0xDD58)
            stub('232A:099B')
            ds[0xDE88] = answer('232A:099B', 1) & 0xFF
            stub('26C9:1986', ds[0xDE88])
            action = answer('26C9:1986') & 0xFF
            if action == 0x50:
                stub('0AB9:0577')
            elif action == 0x20:
                stub('0AB9:0B53')
            elif action == 2:
                stub('0AB9:D5D6', 1)
            else:
                break
    return None, calls, {'ds': ds, 'regions': reg, 'frame': frame}


def answer_d904(stub, answer, club, week):                # the knockout test `D904(club, week)`
    stub('0AB9:D904', club, week)
    return answer('0AB9:D904') & 0xFF
