"""T355: the rule of the European Cup's final draw and group payments `06E8:117C(arg)`: a model checked against its machine code (`final_oracle.py`).

`data` is the data segment's whole image (the committed bytes with the state's writes); the state holds `rows` ({position: the 12-byte group row}), `clubs` ({club: 62 bytes}) and `game` (the game record's bytes).
`final` returns (the events the stubs see, the club records afterwards, the game record afterwards, DS:D4FC, DS:D4FD).
"""


def final(state, data):
    data = bytearray(data)
    clubs = {k: bytearray(v) for k, v in state['clubs'].items()}
    game = bytearray(state['game'])
    events = []
    first = data[0xDCA5 + data[0xDCAE]]                                               # 1180-1199: the club of the first place of group A (`DS:DCA5 + DS:DCAE[0]`) ...
    second = data[0xDCA5 + data[0xDCB2]]                                              # ... and of the first place of group B (`DS:DCB2` is the first place of the second four)
    data[0xD4FC], data[0xD4FD] = first, second
    events.append(('pair', (1, 6, 0x39, second, first)))                              # 119C-11AA: `3B99(1, 6, 0x39, B, A)`: kind 6, week 57, the clubs of A then B
    game[9], game[10] = first, second                                                 # 11AF-11C0: `Move(DS:D4FC, game + 9, 2)`
    for i in range(1, 9):                                                             # 11C5-1205: the eight places
        position = data[0xDCAD + i]                                                   # 11CF-11D2: `DS:DCAE[i - 1]`
        club = data[0xDCA5 + position]
        points = state['rows'][position][1]                                           # 11E1-11F3: the group row's byte +1 (12 bytes a row, `[DS:DCB6] + 12 position - 11`)
        value = 2 * points                                                            # 11F9: doubled, as a word
        events.append(('raise', (value, club)))                                       # 4B1C's call `push cs; call 4A8F(v, club)` (4B3C-4B43)
        record = clubs[club]
        record[0x35] = (record[0x35] + value) & 0xFF                                  # 4B2E-4B31: the club's byte +0x35 gets the low byte of the amount
        record[0x34] = (record[0x34] + value) & 0xFF                                  # 4B35-4B38: and its byte +0x34
    return events, {k: bytes(v) for k, v in clubs.items()}, bytes(game), data[0xD4FC], data[0xD4FD]
