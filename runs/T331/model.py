"""T331: the rule of the offers for a human club's players: the squad pass `01EF:0000`, the week's list `01EF:01B2` (its human managers' block) and the pass `06E8:3A1D` that calls `06E8:36EA`.

A state is a dict as in `offer_oracle.py`: `game` (the game record's bytes: +0 the week, +3 the number of human managers, +4 the current manager), `dcb9` ({m: club}), `clubs` ({club: 62 bytes}), `p8`, `p15`
({id: bytes}), `d142` ({m: id}), `list` (the week's list), `attempts` (the two bytes `DS:0378`). Each function returns (the events the stubs would see, the changes): events are tuples whose first item is the stub's name.
"""
SENTINEL_AGE = 0x12              # a player of 17 or less is young (`012C`, `0178`)
SIGNED = 0x80


def is_human(state, club):
    """`1B55:0E7A`: the club is the byte `DS:DCBA` or `DS:DCBB` (so club 0 counts while the second manager's byte is 0)."""
    return club in (state['dcb9'].get(1, 0), state['dcb9'].get(2, 0))


def squad_pass(state, ids, answers):
    """`01EF:0000(list, bp)` over 20 slots (an empty slot is skipped: `001F` jumps to the loop's end). `ids` the 20 words, `answers` {'notice': [...], 'young': [...], 'renew': [...]}.
    Returns (events, the p15 records after, the club's byte +0x32 decrements)."""
    events, p15, released = [], {k: bytearray(v) for k, v in state['p15'].items()}, 0
    answers = {k: list(v) for k, v in answers.items()}
    game = state['game']
    for slot, pid in enumerate(ids, 1):
        if pid == 0:
            continue
        rec, p8 = p15[pid], state['p8'][pid]
        if rec[0xD] == 2:                                                            # 005D
            if (game[0] & 1) == (p8[5] & 1):                                         # 0064-0084: the parity of the week and of the player's byte +5
                k = 1 if p8[0] == state['dcb9'].get(1, 0) else 2                     # 0086-0094: the manager's number from the club byte against `DS:DCBA`
                if pid != state['d142'].get(k, 0) and rec[8] < SIGNED and rec[8] > 0:    # 00AB-00B7: not the player already listed, `+8` above 0 as a signed byte
                    events.append(('append', pid))                                   # 00C7: `1B55:453D(pid)`
        if rec[0xC] == 0:
            continue                                                                 # 00CC-00D6
        rec[0xC] -= 1                                                                # 00D9
        if rec[0xC] == 10:                                                           # 00DD
            events.append(('notice', pid))                                           # 00FC: `06E8:3082`
            if answers['notice'].pop(0) & 0xFF:
                events.append(('renew', pid))                                        # 0117: `0AB9:C0A3(pid, 0, 0)`; its answer is not read
                answers['renew'].pop(0)
            continue
        if rec[0xC] != 0:
            continue                                                                 # 011F-0127
        if p8[1] < SENTINEL_AGE:                                                     # 012C
            events.append(('young', pid))                                            # 0141: `06E8:3B6B`
            if (answers['young'].pop(0) & 0xFF) == 0:
                events.append(('release', slot))                                     # 0152: `1B55:67BD(list, slot)`
                released += 1                                                        # 0172: byte +0x32 of the current manager's club record
                continue
        if p8[1] <= 0x11:
            continue                                                                 # 0178-0180
        events.append(('renew', pid))                                                # 0194
        if (answers['renew'].pop(0) & 0xFF) == 0:
            rec[0xD] = 2                                                             # 01A0: the player goes on the list
    return events, p15, released


def week_list(state, answers):
    """`01EF:01B2()` for a state whose computer clubs are all human: the list is reset and each human manager with a club (`DS:DCB9 + m`, `m` up to the game record's byte +3) gets the byte +4 := m, the word
    `DS:D142[m]` appended when not 0 (`021C`-`022C`) and `0000` run over his club's first 20 words, then over the game record's `0x28 m + 0x30`. Returns (events, the byte +4)."""
    events, current = [], state['game'][4]
    for m in range(1, state['game'][3] + 1):
        club = state['dcb9'].get(m, 0)
        if club == 0:
            continue                                                                 # 020A
        current = m                                                                  # 0213
        if state['d142'].get(m, 0):
            events.append(('append', state['d142'][m]))                              # 022C
        events.append(('squad', 'club', club))                                       # 024A
        events.append(('squad', 'second', m))                                        # 025E
    return events, current


def offers(state, buyers, flag=()):
    """`06E8:3A1D()`: for each entry of the week's list in turn: `0E7A(club of the player)` (9 attempts for a human club, else `DS:0378[week < 5]`, at least one: the loop is a do-while), the buyer from `2BA1(pid)`
    (`buyers`, a queue); with a buyer, `36EA(pid, bp)` for a human club's player, else the computer clubs' transfer (`6447`, `3576`, `2DC6`, then the player's byte +6 := +7). `flag`: whether a later routine raised
    the notice flag `[bp - 0xe]` (the key wait at the end)."""
    events, buyers, flag = [], list(buyers), list(flag)
    shown = 0
    for pid in state['list']:
        club = state['p8'][pid][0]
        human = is_human(state, club)
        attempts = 9 if human else state['attempts'][1 if state['game'][0] < 5 else 0]
        tries, buyer = 0, 0
        while True:
            buyer = buyers.pop(0)
            events.append(('buyer', pid))                                            # 3A9D
            tries += 1
            if buyer != 0 or tries >= attempts:
                break
        if buyer == 0:
            continue
        if human:
            events.append(('offer', pid))                                            # 3ACA
            shown += flag.pop(0)
        else:
            events.append(('enter6447', pid, club))                                  # 3AF6
            events.append(('arrive', pid))                                           # 3B05
            shown += flag.pop(0)
            events.append(('leave', pid))                                            # 3B15
            state['p8'][pid][6] = state['p8'][pid][7]                                # 3B2A-3B2E
    if state['list'] and shown:
        events += [('flush',), ('key',)]                                             # 3B45-3B59
    return events


def match_best(state):
    """`0AB9:B42E()`, the end of a match: the scores `DS:D146 + 0x28 side + 2 slot` (a word per slot of the two sides' squads, side 0 and 1; the club of a side is the word `DS:D6E4 + 2 side`) are read in the
    order side 0 slots 1 ... 20, side 1 slots 1 ... 20: a score above 0x1388 (a signed word) first loses 0x2710 (stored back), then a score above the best so far (60 to start, signed) makes its slot's player the new `DS:D142` and the best.
    A `DS:D142` that is not 0 (a stale one from before the match counts) goes to `DS:D142[k]` when the player's club is a human club and his age is above 17; `k` is 1 for the first human manager's club, else 2.
    Returns the three words `DS:D142`, `D144`, `D146`."""
    d142 = dict(state['d142'])
    best, scores = 0x3C, dict(state['scores'])
    for side in (0, 1):
        club = state['sides'][side]
        for slot in range(1, 21):
            score = scores.get((side, slot), 0)
            signed = score - 0x10000 if score & 0x8000 else score                   # the compares are signed words (`jle`)
            if signed > 0x1388:
                score = (score - 0x2710) & 0xFFFF                                    # B45A-B472
                scores[(side, slot)] = score
                signed = score - 0x10000 if score & 0x8000 else score
            if signed > best:                                                        # B488-B48F: signed
                squad = state['clubs'][club]
                d142[0] = squad[2 * (slot - 1)] | squad[2 * (slot - 1) + 1] << 8    # B4AD-B4B1
                best = signed
    if d142.get(0, 0):
        p8 = state['p8'][d142[0]]
        if is_human(state, p8[0]) and p8[1] > 0x11:                                  # B4F6-B50D
            d142[1 if p8[0] == state['dcb9'].get(1, 0) else 2] = d142[0]             # B50F-B526
    return [d142.get(k, 0) for k in (0, 1, 2)], scores
