"""T387: the marking assignment `0AB9:10B9()` of the watched engine: a model checked against its machine code (`mark_oracle.py`).

`data` is the data segment's whole image; the state holds `p8`, `p15` ({id: bytes}) and `clubs` ({club: 62 bytes}). The function returns (the calls the stubs see, the data segment after it).
"""
ENTRY = 0xCCEF


def word(data, at):
    return data[at & 0xFFFF] | data[(at + 1) & 0xFFFF] << 8


def mark(state, data, values):
    """For each side `s` (0, 1) with `entries(s, j) = DS:CCEF + 25 (DS:0D56[s] + j)` (the player: its word +0xE; the mark: its word +0x14):
    the marks of the entries 1 and 2 are cleared (the 2 only for a player whose `p8[6]` is 1); the frame array `theirs[j]` (`p8[6]` of the other side's player `j` = 2..11, 0 when it is absent, `1CA1` non-zero; the side's own array is written and never read here: only its tests are made) is filled; a side's player with `0259(...) != 0` clears `theirs` of each opponent it marks;
    `1000` then pairs the byte classes (12-13, 9-11, 5-8, 1, 2-4) and the marks are rewritten: 0 when the player may not mark (`0259(p15[+0xB], 7) == 0`), else (when `0259(club byte 57, 8) != 0`) the opponent's id chosen
    in `placed[j]`, or 0."""
    data = bytearray(data)
    events = []

    def pid_of(record):
        return word(data, record + 0xE)

    def entry(side, j):
        return (ENTRY + 0x19 * (data[0xD56 + side] + j)) & 0xFFFF

    def put(record, value):
        data[(record + 0x14) & 0xFFFF:(record + 0x16) & 0xFFFF] = (value & 0xFFFF).to_bytes(2, 'little')

    def club_word(side, m):
        club = data[0xD6E4 + 2 * side]
        rec = state['clubs'][club]
        return rec[2 * m - 2] | rec[2 * m - 1] << 8

    def count(pid, number):
        events.append(('count', (state['p15'][pid][0xB], number)))
        return values['count'].pop(0) & 0xFF

    def present(record):
        events.append(('present', (record,)))
        return values['present'].pop(0) & 0xFF

    for side in range(2):
        other = int(side == 0)
        put(entry(side, 1), 0)
        if state['p8'][pid_of(entry(side, 2))][6] == 1:
            put(entry(side, 2), 0)
        theirs, placed = {}, {}
        for j in range(2, 12):
            record = entry(side, j)
            pid = pid_of(record)
            if state['p8'][pid][6] != 1 and count(pid, 7) == 0:
                present(record)                                                      # the frame array of the side's own players (written, never read here) is not modelled
            record2 = entry(other, j)
            if present(record2) != 0:
                theirs[j] = 0
            else:
                theirs[j] = state['p8'][pid_of(record2)][6]
        for j in range(2, 12):
            record = entry(side, j)
            if count(pid_of(record), 7) != 0:
                for m in range(2, 12):
                    if club_word(other, m) == word(data, record + 0x14):
                        theirs[m] = 0
        for lo, hi in ((0xC, 0xD), (9, 0xB), (5, 8), (1, 1), (2, 4)):               # 12AD-12CD: `1000(frame, hi, lo)`
            for i in range(1, 5):
                for j in range(11, 1, -1):
                    v = theirs[j]
                    if v < lo or v > hi:
                        continue
                    events.append(('char', (data[(0x9B0 + 14 * i + v) & 0xFFFF],)))
                    events.append(('pos', ()))
                    k = (values['pos'].pop(0) + 1) & 0xFFFF
                    if k <= 1:
                        continue
                    theirs[j] = 0
                    placed[k] = j
        for j in range(2, 12):
            record = entry(side, j)
            pid = pid_of(record)
            if count(pid, 7) == 0:
                put(record, 0)
            if count(pid, 7) != 0:
                continue
            club = data[0xD6E4 + 2 * side]
            events.append(('count', (state['clubs'][club][57], 8)))
            if values['count'].pop(0) & 0xFF == 0:
                continue
            if j in placed:
                put(record, club_word(other, placed[j]))
            else:
                put(record, 0)
    return events, bytes(data)
