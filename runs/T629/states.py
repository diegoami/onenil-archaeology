"""T629 (F624): the made-up world the screens are drawn in, and the named states of each screen.

No name or byte of the original's data files is used: the player, his club and the manager are invented here.
"""
import struct

HUMAN, OTHER, MANAGER, PID = 3, 5, 1, 7
PLAYER = b'BOB TESTER'


def world(oracle, *, owner=OTHER, age=25, skill=100, second=0, position=6, weeks=20, code=100, clause=0,
          funds=50_000_000, confidence=14, standing=0):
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
    money = 0x5E * (MANAGER - 1)
    reg['money'][money + 0x52:money + 0x56] = struct.pack('<i', funds)
    return bytes(ds), {name: bytes(data) for name, data in reg.items()}


# name -> (world arguments, the keys given, one a capture)
# Keys (the queue's codes, F582): 2 next step (Return), 1 the step back, on the first step the end (Esc), 13 the player
# panel's other page (INS), 5 and 6 change the value: in the wage field (the second) 5 raises and 6 lowers, in the
# others 5 lowers and 6 raises.
NEXT, BACK, PAGE, FIVE, SIX = 2, 1, 13, 5, 6
CONTRACT = {
    'steps': ({}, [NEXT] * 4 + [BACK] * 4 + [BACK]),
    'change each value': ({}, [SIX, NEXT, FIVE, FIVE, NEXT, SIX, NEXT, SIX, NEXT]),
    'the other page of the player': ({}, [PAGE, PAGE, BACK]),
    'accepted': ({}, [NEXT] * 5 + [NEXT] * 3),
    'refused, not enough money': ({}, [NEXT] + [SIX] * 60 + [NEXT] * 2 + [SIX] * 60 + [NEXT] * 4 + [BACK]),
    'refused, internationals demanded': ({'skill': 200, 'code': 200, 'weeks': 5}, [NEXT] + [FIVE] * 40 + [NEXT] * 4 + [NEXT] * 2 + [BACK]),
    'refused, the money is not there': ({'funds': -5_000_000}, [NEXT] * 5 + [NEXT] * 2 + [BACK]),
    # every offer refused until the player gives up
    'rounds used up': ({'skill': 200, 'code': 200, 'weeks': 5}, ([NEXT] * 6) * 6),
    'under 18': ({'age': 17}, [NEXT, NEXT]),
    'own player': ({'owner': HUMAN}, [NEXT] * 5 + [NEXT] * 3 + [BACK]),
    'own player who wants to leave': ({'owner': HUMAN, 'skill': 170, 'standing': 0xB1}, [NEXT] * 5 + [NEXT] * 3 + [BACK]),
}


# screen -> (routine, the words pushed, its states)
SCREENS = {'contract': ('0AB9:C0A3', [PID, 0, 0], CONTRACT)}
