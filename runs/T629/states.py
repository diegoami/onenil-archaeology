"""T629 (F624): the made-up world the screens are drawn in, and the named states of each screen.

No name or byte of the original's data files is used: the player, his club and the manager are invented here.
"""
import struct

HUMAN, OTHER, MANAGER, PID = 3, 5, 1, 7
PLAYER = b'BOB TESTER'
CLUBS = {HUMAN: b'MADE UP TOWN', OTHER: b'NOWHERE CITY'}
# the squads of the team screens: the current position of each place
POSITIONS = (0, 3, 2, 2, 4, 7, 6, 6, 8, 12, 13, 0, 2, 6, 10, 12)
RIVALS = 20                  # the opponent's players are RIVALS + 1 ...


def world(oracle, *, owner=OTHER, age=25, skill=100, second=0, position=6, weeks=20, code=100, clause=0,
          funds=50_000_000, confidence=14, standing=0, squad=0, marks=(), seller=None, own_list=0, rival_human=False):
    ds = bytearray(oracle.LISTING.data_bytes(0, 0x10000))
    for _, (at, seg) in oracle.REGIONS.items():
        ds[at:at + 4] = struct.pack('<HH', 0, seg)
    reg = {name: bytearray(oracle.SIZE) for name in oracle.REGIONS}
    # the message line: the video pointer `DS:DE1E` is the same buffer as the screen's, its message cell `DS:DE82` is
    # row 25, column 1, the text mode is 25 rows (`DS:F872`) of 80 columns (`DS:E0DC`)
    ds[0xDE1E:0xDE22] = struct.pack('<HH', 0, oracle.REGIONS['screen'][1])
    ds[0xDE82:0xDE84] = struct.pack('<H', 24 * 80 + 1)
    ds[0xE0DC:0xE0DE] = struct.pack('<H', 80)
    ds[0xF872:0xF874] = struct.pack('<H', 25)
    ds[0xDCB9 + MANAGER] = HUMAN
    reg['game'][4] = MANAGER
    reg['p8'][8 * PID:8 * PID + 8] = bytes([owner, age, 30, 5, skill, second, position, position])
    p15 = bytearray(15)
    p15[6], p15[7], p15[8], p15[9], p15[0x0B], p15[0x0C] = confidence, 20, 20, code, clause, weeks
    reg['p15'][15 * PID:15 * PID + 15] = p15
    reg['names'][0:len(PLAYER)] = PLAYER
    reg['clubs'][62 * (HUMAN - 1) + 0x33] = standing      # 0xB1: a weak club, which a good player wants to leave
    reg['offsets'][2 * PID:2 * PID + 4] = struct.pack('<HH', 0, len(PLAYER))
    for club, name in CLUBS.items():
        reg['clubnames'][16 * (club - 1):16 * (club - 1) + len(name) + 1] = bytes([len(name)]) + name
    ds[0xD6E6:0xD6E8] = struct.pack('<H', HUMAN)
    ds[0xD6E4:0xD6E6] = struct.pack('<H', OTHER)
    if squad:
        ds[0xDCBA] = HUMAN
        ds[0x037E] = 1                                      # the list's cursor as the caller leaves it
        pool, at = bytearray(), 0
        for club, base, tag in ((HUMAN, 0, 'PLAYER'), (OTHER, RIVALS, 'RIVAL')):
            record = 62 * (club - 1)
            for place in range(1, squad + 1):
                pid = base + place
                label = f'{tag} {chr(64 + place)}'.encode()
                reg['offsets'][2 * pid:2 * pid + 4] = struct.pack('<HH', at, at + len(label))
                reg['names'][at:at + len(label)] = label
                at += len(label)
                reg['p8'][8 * pid:8 * pid + 8] = bytes([club, 19 + place % 10, 30, 5, 100 + place, 0, POSITIONS[(place - 1) % 16], POSITIONS[(place - 1) % 16]])
                row = bytearray(15)
                row[6], row[7], row[8], row[9], row[0x0C] = confidence, 20, 20, 100, 20
                reg['p15'][15 * pid:15 * pid + 15] = row
                reg['clubs'][record + 2 * (place - 1):record + 2 * place] = struct.pack('<H', pid)
            reg['clubs'][record + 0x32] = squad
    if seller is not None:
        reg['clubs'][62 * (OTHER - 1) + 0x32] = seller          # the size of the other club's squad
    for place in range(own_list):                               # the manager's own list, after the club's squad
        pid = 2 * RIVALS + 1 + place
        reg['game'][40 * MANAGER + 0x30 + 2 * place:40 * MANAGER + 0x30 + 2 * place + 2] = struct.pack('<H', pid)
        reg['p8'][8 * pid:8 * pid + 3] = bytes([HUMAN, 20, 30])
        reg['p15'][15 * pid + 0x0C] = 20
    if rival_human:                                          # the other club has a manager at the same keyboard
        other = ds[0x011F + MANAGER]
        ds[0xDCB9 + other] = OTHER
        ds[0xDCBB] = OTHER
        name = b'SAM SAMPLE'
        reg['game'][3 + 2 * other] = 1
        reg['managers'][11 * 1:11 * 1 + len(name) + 1] = bytes([len(name)]) + name
    # changed bytes of the players' rows: (table 'p8' or 'p15', player, byte, value)
    for table, pid, offset, value in marks:
        width = 8 if table == 'p8' else 15
        reg[table][width * pid + offset] = value
    money = 0x5E * (MANAGER - 1)
    reg['money'][money + 0x52:money + 0x56] = struct.pack('<i', funds)
    return bytes(ds), {name: bytes(data) for name, data in reg.items()}


# name -> (world arguments, the keys given, one a capture)
# Keys (the queue's codes, F582): 2 next step (Return), 1 the step back, on the first step the end (Esc), 13 the player
# panel's other page (INS), 5 and 6 change the value: in the wage field (the second) 5 raises and 6 lowers, in the
# others 5 lowers and 6 raises. In the wage field 9 sets 1; in the fee field 10 takes a step off.
NEXT, BACK, PAGE, FIVE, SIX = 2, 1, 13, 5, 6
CONTRACT = {
    'steps': ({}, [NEXT] * 4 + [BACK] * 4 + [BACK]),
    'change each value': ({}, [SIX, NEXT, FIVE, FIVE, NEXT, SIX, NEXT, SIX, NEXT]),
    'the other page of the player': ({}, [PAGE, PAGE, BACK]),
    'accepted': ({}, [NEXT] * 5 + [NEXT] * 3),
    'refused, not enough money': ({}, [NEXT, 9, NEXT, NEXT, 10, NEXT, NEXT, NEXT, BACK]),
    'refused, internationals demanded': ({'skill': 200, 'code': 200, 'weeks': 5}, [NEXT] + [FIVE] * 3 + [NEXT] * 4 + [NEXT] * 2 + [BACK]),
    'refused, the money is not there': ({'funds': -5_000_000}, [NEXT] * 5 + [NEXT] * 2 + [BACK]),
    # every offer refused until the player gives up
    'rounds used up': ({'skill': 200, 'code': 200, 'weeks': 5}, ([NEXT] * 6) * 6),
    'under 18': ({'age': 17}, [NEXT, NEXT]),
    'own player': ({'owner': HUMAN}, [NEXT] * 5 + [NEXT] * 3 + [BACK]),
    'own player who wants to leave': ({'owner': HUMAN, 'skill': 170, 'standing': 0xB1}, [NEXT] * 5 + [NEXT] * 3 + [BACK]),
}


# ---- team selection -----------------------------------------------------------------------------------------------
RETURN, SPACE, INS, DOWN_ROW, UP_ROW = 2, 0x20, 13, 6, 5
# one status on each of the places 2 to 11: (table, player, byte, value)
STATUS = {'injured': ('p15', 8, 0), 'suspended': ('p15', 0x0B, 0x80), 'sent off': ('p15', 0x0B, 0x20),
          'booked': ('p15', 0x0B, 0x10), 'previous y/c': ('p15', 0x0B, 0x08), 'substituted': ('p15', 0x0B, 0x04),
          'bit 1 of byte 11': ('p15', 0x0B, 0x02), 'no contract status': ('p15', 0x0D, 1), 'listed': ('p15', 0x0D, 2),
          'on trial': ('p15', 0x0D, 3), 'under 18': ('p8', 1, 17)}


def mark(name, pid):
    table, offset, value = STATUS[name]
    return (table, pid, offset, value)


MARKED = {'squad': 16, 'marks': [mark(name, pid) for pid, name in enumerate(STATUS, start=2)]}
SQUAD = {'squad': 16}
KEY = {letter: ord(letter) for letter in 'RrCTHFSUNY'}
LIST = {
    'the marks and the cursor': (MARKED, [DOWN_ROW] * 3 + [UP_ROW, INS, INS, BACK]),
    'pick and place': (SQUAD, [RETURN] + [DOWN_ROW] * 11 + [RETURN, BACK]),
    'the player screen, its eight items': (SQUAD, [SPACE] + [DOWN_ROW] * 8 + [BACK, BACK]),
    **{f'the player screen, {name}': ({'squad': 16, 'marks': [mark(name, 1)]}, [SPACE, BACK, BACK]) for name in STATUS},
    'the player screen, an outfield player': (SQUAD, [DOWN_ROW, SPACE, BACK, BACK]),
    'r, an outfield player': (SQUAD, [DOWN_ROW, KEY['r'], BACK, BACK]),
    'U, a listed player': ({'squad': 16, 'marks': [mark('listed', 1)]}, [KEY['U'], BACK, BACK]),
    'U, a listed player, the chairman refuses': ({'squad': 16, 'marks': [mark('listed', 1)], 'funds': -5_000_000},
                                                 [KEY['U'], BACK, BACK]),
    'N, a player under 18': ({'squad': 16, 'marks': [mark('under 18', 1)]}, [KEY['N'], BACK, BACK]),
    'r, the details': (SQUAD, [KEY['r'], BACK, BACK]),
    'R, the details': (SQUAD, [KEY['R'], BACK, BACK]),
    'C': (SQUAD, [KEY['C'], RETURN, BACK, BACK]),
    'T, tactics': (SQUAD, [KEY['T'], RETURN, BACK, BACK]),
    'H, hire a youth player': (SQUAD, [KEY['H'], RETURN, BACK, BACK, BACK]),
    'F, fire: no': (SQUAD, [KEY['F'], ord('N'), BACK]),
    'F, fire: yes': (SQUAD, [KEY['F'], KEY['Y'], KEY['Y'], BACK, BACK]),
    'F, a trialist': ({'squad': 16, 'marks': [mark('on trial', 1)]}, [KEY['F'], BACK, BACK]),
    'S, sell: no': (SQUAD, [KEY['S'], ord('N'), BACK]),
    'S, sell: yes': (SQUAD, [KEY['S'], KEY['Y'], BACK, BACK]),
    'U': (SQUAD, [KEY['U'], BACK, BACK]),
    'N, a new contract': (SQUAD, [KEY['N'], BACK, BACK, BACK]),
}
# the menu's cursor starts on its third item, `PLAY GAME`
MENU = {
    'the items': (SQUAD, [DOWN_ROW] * 4 + [BACK]),
    'change to the other side': (SQUAD, [DOWN_ROW, DOWN_ROW, RETURN, RETURN, BACK]),
    'match stats': (SQUAD, [UP_ROW, RETURN, BACK, BACK]),
    'change tactics': (SQUAD, [DOWN_ROW, RETURN, BACK, BACK, BACK]),
    'T, change tactics': (SQUAD, [KEY['T'], BACK, BACK, BACK]),
    'INS': (SQUAD, [INS, INS, BACK]),
    'space, the squad': (SQUAD, [SPACE, BACK, BACK]),
    'play, an injured player in the eleven': ({'squad': 16, 'marks': [mark('injured', 2)]}, [RETURN, BACK, BACK]),
    'play, a suspended player in the eleven': ({'squad': 16, 'marks': [mark('suspended', 2)]}, [RETURN, BACK, BACK]),
    'play, a sent-off player in the eleven': ({'squad': 16, 'marks': [mark('sent off', 2)]}, [RETURN, BACK, BACK]),
    'play, bit 1 of byte 11 in the eleven': ({'squad': 16, 'marks': [mark('bit 1 of byte 11', 2)]}, [RETURN, BACK, BACK]),
    'play, ten players': ({'squad': 10}, [RETURN, BACK, BACK]),
    'play, no goalkeeper': ({'squad': 16, 'marks': [('p8', 1, 6, 3)]}, [RETURN, BACK, BACK]),
}

# ---- the bid --------------------------------------------------------------------------------------------------------
TARGET = RIVALS + 3                                             # the other club's third player
ADD_1000, TAKE_1000, ADD_100000, TAKE_100000, ADD_10000, TAKE_10000 = 5, 6, 9, 10, 11, 12
BID_ON = {'squad': 14, 'seller': 20}
BID = {
    'the offer and its keys': (BID_ON, [ADD_1000, ADD_10000, TAKE_1000, TAKE_10000, ADD_100000, TAKE_100000, INS, INS,
                                        BACK]),
    'an offer refused': (BID_ON, [TAKE_100000, RETURN, BACK, BACK]),
    'an offer accepted, then the contract': (BID_ON, [ADD_100000] * 9 + [RETURN] + [NEXT] * 5 + [NEXT] * 3),
    'an offer accepted, the contract given up': (BID_ON, [ADD_100000] * 9 + [RETURN, BACK, BACK, BACK]),
    'the money is not there': ({**BID_ON, 'funds': -5_000_000}, [ADD_100000] * 5 + [RETURN, BACK, BACK]),
    'the player does not want to join': ({'squad': 14}, [BACK, BACK]),
    'a full squad': ({'squad': 20, 'own_list': 20, 'seller': 20}, [BACK, BACK]),
    'enough players': ({'squad': 20, 'own_list': 12, 'seller': 20}, [BACK, BACK]),
    'from another manager: no': ({**BID_ON, 'rival_human': True}, [ADD_100000] * 3 + [RETURN, ord('N'), BACK, BACK]),
    'from another manager: yes': ({**BID_ON, 'rival_human': True},
                                  [ADD_100000] * 3 + [RETURN, ord('Y'), BACK, BACK, BACK]),
}

# screen -> (routine, the words pushed, its states)
SCREENS = {'contract': ('0AB9:C0A3', [PID, 0, 0], CONTRACT), 'list': ('0AB9:CBF0', [1], LIST),
           'menu': ('0AB9:D5D6', [1], MENU), 'bid': ('01EF:0D49', [TARGET], BID)}
NEAR = {'01EF:0D49'}                                            # routines that return near
