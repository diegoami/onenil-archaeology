"""T260: the rule of the job application `0006:01D0(club)` and of what it calls (`1B55:6C6B`, `01EF:38C0`, `368A`, `27E1`): a model, checked against the routines' machine code.

A state is a dict as in `oracle.py`: `game` (the game record's bytes), `dcb9` ({m: club}), `clubs` ({club: the 62 bytes of its record}),
`names` ({club: name}), `managers` ({index: the 4 bytes of its entry}), `players` ({id: 15 bytes}), `human` ({m: 94 bytes}).
Each function returns what the routine does: the events the stubs would see (messages, the question, the calls of the routines under it) and the changed bytes.
"""


def word(data, at):
    return data[at] | data[at + 1] << 8


def is_human(state, club):
    """`1B55:0E7A`: the club is the byte `DS:DCBA` or `DS:DCBB`."""
    return club in (state['dcb9'][1], state['dcb9'][2])


def accepts(state, applicant, club):
    """`1B55:6C6B(applicant, club)`: does the club take the manager whose entry of the managers table is `applicant`."""
    entry = state['managers'][applicant]
    record = state['clubs'][club]
    if entry[1] == club:
        return False                                            # 6C98-6CA1: his entry already names the club
    if record[0x36] <= 3:
        return False                                            # 6CA6-6CAB: the club's byte +0x36 must be above 3
    limit = max(entry[2], 32)                                   # 6CB0-6CC3: `24BC:04C0` the signed maximum of his byte +2 and 32
    current = state['managers'][word(record, 0x28)]
    if current[2] >= limit:
        return False                                            # 6CC7-6CE7: the club's present manager's byte +2 must be below it
    return not is_human(state, club)                            # 6CE9-6CF8: and no human manager's club (`0E7A`)


def apply(state, club, answers):
    """`0006:01D0(club)`: (the events, the result byte, the game record afterwards)."""
    game = bytearray(state['game'])
    events = []
    m = game[4]
    name = state['names'][club]
    if game[0x18 + m] == club:
        interested = True                                       # 01E2-01F3: the club is the byte `+0x18 + m` of the game record
    else:
        interested = accepts(state, word(game, 3 + 2 * m), club)
    if not interested:
        events.append(('notice', name + ' are not interested'))  # 0218-0247: `232A:0098` shows the message when its flag is set
        return events, 0, game
    events.append(('ask', name + ' agree to employ you - ok'))   # 0249-0277: the question `232A:06E5`
    if not answers[0]:
        return events, 0, game
    for i in (1, 2):                                            # 027B-02A9: the byte `+0x18 + i` that names the club is cleared
        if game[0x18 + i] == club:
            game[0x18 + i] = 0
    events.append(('take', m, club))                            # 02AB-02B8: `01EF:38C0(m, club)`
    return events, 1, game


def take(state, m, club):
    """`01EF:38C0(m, club)`: (the events, the bytes `DS:DCB9 + m` afterwards)."""
    old = state['dcb9'][m]
    game, record = state['game'], state['clubs'][club]
    events = []
    if old != 0:
        events.append(('leave', m))                              # 38DA-38E4: `368A(m)`
    events.append(('fire', club, word(record, 0x28)))            # 38E7-38F8: `2DDA(club, the word +0x28 of the club's record)`
    events.append(('hire', club, word(game, 3 + 2 * m)))         # 38FB-390C: `2E1C(club, the word +3 + 2 m of the game record)`
    dcb9 = {**state['dcb9'], m: club}                      # 390F-3915
    if old != 0:
        events.append(('fill', old))                             # 3919-3922: `23B9(old club)`
    events.append(('setup', m))                                  # 3925-3929: `27E1(m)`
    return events, dcb9


def leave(state, m, pick):
    """`01EF:368A(m)`: the events (the manager's old club loses him and takes a replacement)."""
    old = state['dcb9'][m]
    return [('staff68', m), ('fire', old, word(state['game'], 3 + 2 * m)), ('pick', 0), ('hire', old, pick)]


def setup(state, m, value, tag):
    """`01EF:27E1(m)`: (the events, the players afterwards, the human manager's record, the game record) for the club `DS:DCB9 + m`."""
    club = state['dcb9'][m]
    record = state['clubs'][club]
    players = {pid: bytearray(rec) for pid, rec in state['players'].items()}
    for slot in range(1, 21):                                    # 2801-2859
        pid = word(record, 2 * (slot - 1))
        if pid == 0:
            continue
        byte = players[pid][6]                                   # 2837-2851: `mov al`, then opcode 0x98 (CBW in 16-bit code; the listing prints it `cwde`): a byte of 128 or more is negative,
        players[pid][6] = 1 if byte >= 128 else max(byte // 2, 1)  # its half is below 1 and `24BC:04C0` (the signed maximum with 1) gives 1; else half of it, at least 1
    human = bytearray(state['human'][m])
    human[:] = bytes(94)                                         # 285B-286F: the record of 0x5E bytes is cleared (`24BC:0222`)
    human[82:86] = (value & 0xFFFFFFFF).to_bytes(4, 'little')    # 287E-2895: the club's value `1B55:357B` at +0x52
    game = bytearray(state['game'])
    base = 0x18 + 3 * m
    game[base + 2] = (game[0] + 1) & 0xFF                        # 28B2-28BF: the week + 1
    game[base + 1] = 0                                           # 28C3
    game[base] = tag                                             # 28C8-28DA: `1B55:26BD(club)`
    return [('value', club), ('tag', club)], players, human, game
