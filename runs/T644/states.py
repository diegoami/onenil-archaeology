"""T644 (F639): the made-up match the screens are drawn in.

The world is T629's (`runs/T629/states.py`: invented clubs, players and manager) with what a match day and the team
screen in play add: the flags of the match, the two sides' line-ups and duties, the calendar entry of the day. No name
or byte of the original's data files is used."""
import importlib.util
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


T629 = _load('t644_t629_states', ROOT / 'runs/T629/states.py')
HUMAN, OTHER, MANAGER, RIVALS = T629.HUMAN, T629.OTHER, T629.MANAGER, T629.RIVALS
WEEK, STARTERS = 4, 11


def world(oracle, *, playing=0, over=0, match=0, byte=0, rival_byte=0, row=1, rival_human=False, marks=(),
          club=HUMAN, view=3):
    """`playing` is `DS:0D18`, `over` `DS:DD56`, `match` `DS:0D91`; `byte` the manager's club's tactics byte `+39h`,
    `rival_byte` the other club's; `row` the tactics screen's row `DS:0BEE`; `club` the manager's club `DS:DCBA`
    (0: none), `view` the main screen's middle panel `DS:0D90` (1, 2 or 3; 3 in the image)."""
    ds, regions = T629.world(oracle, squad=16, rival_human=rival_human, marks=marks)
    ds = bytearray(ds)
    for at, name in oracle.ALIASES.items():
        ds[at:at + 4] = struct.pack('<HH', 0, oracle.REGIONS[name][1])
    ds[0x0D18], ds[0xDD56], ds[0x0D91], ds[0x0BEE], ds[0x0D90] = playing, over, match, row, view
    ds[0xD6E0] = ds[0xD6E1] = 9                              # substitutes left, both sides
    ds[0xDCB9 + MANAGER] = club
    for side, base in ((0, RIVALS), (1, 0)):
        for place in range(1, STARTERS + 1):                 # the line-ups' player numbers
            at = 0xCCEF + 0x19 * (ds[0x0D56 + side] + place)
            ds[at + 0x0E:at + 0x10] = struct.pack('<H', base + place)
        for k in range(5):                                   # captain and the other duties: a player of the eleven
            ds[0xCF5E + 10 * side + 2 * k:0xCF60 + 10 * side + 2 * k] = struct.pack('<H', base + 9)
    regions = dict(regions)
    game = bytearray(regions['game'])
    game[0] = WEEK
    regions['game'] = bytes(game)
    cal = bytearray(oracle.SIZE)
    for side, opponent, venue in ((HUMAN, OTHER, 1), (OTHER, HUMAN, 0x21)):
        cal[0xAE * side + 3 * WEEK - 0xB1:0xAE * side + 3 * WEEK - 0xAE] = bytes([0, opponent, venue])
    regions['cal'] = bytes(cal)
    clubs = bytearray(regions['clubs'])
    clubs[62 * (HUMAN - 1) + 0x39], clubs[62 * (OTHER - 1) + 0x39] = byte, rival_byte
    regions['clubs'] = bytes(clubs)
    return bytes(ds), regions


# Keys (the queue's codes, F582 and F229): 1 Esc, 2 Return, 5 up, 6 down, 7 left, 8 right, 9 and 0Bh to the first row,
# 0Ah and 0Ch to the last, 0Dh Insert, 20h Space, CDh the screen print, CFh and D2h the main menu's save and quit; a
# letter is its character.
ESC, RETURN, UP, DOWN, LEFT, RIGHT, HOME, END, PGUP, PGDN, INS, SPACE, PRINT = 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 32, 0xCD
T, SMALL_T, Y, N = ord('T'), ord('t'), ord('Y'), ord('N')

# the tactics screen alone (`0AB9:966F`), over a screen nothing was written to
TACTICS = {
    'the rows, down and up': ({}, [DOWN] * 8 + [UP, UP, DOWN, ESC]),
    'each tactic flipped': ({}, [RETURN, DOWN] * 8 + [ESC]),
    'each tactic flipped back': ({'byte': 0xFF}, [RETURN, DOWN] * 8 + [ESC]),
    'the other row keys': ({}, [END, HOME, PGDN, PGUP, RIGHT, RIGHT, LEFT, LEFT, LEFT, ESC]),
    'keys that change nothing': ({}, [SPACE, T, INS, 0xCF, 0xD2, ord('A'), ESC]),
    'opened at the row last left': ({'row': 5}, [RETURN, ESC]),
    'in a match, the last row': ({'match': 1, 'row': 8}, [RETURN, RETURN, ESC]),
}

# the screens that open it, run whole: what stands around it and what is seen on coming back
# the team screen starts on its third item; its fourth is `Change tactics`, its first the other side
TO_FOURTH, TO_OTHER = [DOWN], [UP, UP, RETURN]
MAIN = {
    'T, and back': ({}, [T, DOWN, ESC, DOWN]),
    't, and back': ({}, [SMALL_T, ESC, DOWN]),
    'from the first view': ({'view': 1}, [T, ESC, DOWN]),
    'without a club, T does nothing': ({'club': 0}, [T, SMALL_T, DOWN]),
}
TEAM = {
    'the item, and back': ({}, TO_FOURTH + [RETURN, DOWN, RETURN, ESC, DOWN]),
    'T, and back': ({}, [T, ESC, DOWN]),
    't, and back': ({}, [SMALL_T, ESC, DOWN]),
    'the other side, a computer: nothing opens': ({'rival_byte': 0xA5}, TO_OTHER + [T] + [DOWN, DOWN, DOWN, RETURN, DOWN]),
    'from the second view': ({'view': 2}, [T, ESC, DOWN]),
    'the other side, a second manager': ({'rival_byte': 0xA5, 'rival_human': True}, TO_OTHER + [T, ESC, DOWN]),
}
PLAY = {'playing': 1, 'match': 1}
INPLAY = {name: (dict(args, **PLAY), keys) for name, (args, keys) in TEAM.items()}
INPLAY.update({
    'the match over, the item, and back': (dict(PLAY, over=1), TO_FOURTH + [RETURN, ESC, DOWN]),
    'the match over, T, and back': (dict(PLAY, over=1), [T, ESC, DOWN]),
})

# the screen print (`232A:0869`), which the key reader opens over the tactics screen on its key; `printer` is the
# status byte `INT 17h` answers with, `write_fails` the answer to the write
PRINTING = {
    'the question, no': ({}, [PRINT, N, DOWN, ESC]),
    'the question, Esc': ({}, [PRINT, ESC, DOWN, ESC]),
    'the question, keys it does not take': ({}, [PRINT, ord('z'), SPACE, RETURN, N, DOWN, ESC]),
    'the question, yes': ({}, [PRINT, Y, DOWN, ESC]),
    'the print key at the question': ({}, [PRINT, PRINT, N, N, DOWN, ESC]),
    'the printer not ready': ({'printer': 0x00}, [PRINT, ESC, DOWN, ESC]),
    'the printer reports an error': ({'printer': 0x98}, [PRINT, ESC, DOWN, ESC]),
    'the write fails': ({'write_fails': True}, [PRINT, Y, ESC, DOWN, ESC]),
}

# screen -> (routine, the words pushed, whether it returns near, its states)
SCREENS = {'tactics': ('0AB9:966F', [HUMAN], False, TACTICS), 'menu': ('0006:1B52', [], False, MAIN),
           'team': ('0AB9:D5D6', [0], True, TEAM), 'inplay': ('0AB9:D5D6', [1], True, INPLAY),
           'print': ('0AB9:966F', [HUMAN], False, PRINTING)}
MACHINE_INPUTS = ('printer', 'write_fails')
