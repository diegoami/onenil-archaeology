"""T645 (F640): the made-up match world and the named states of the captain and set-piece screens.

The world is `runs/T629/states.py`'s (invented clubs, players and manager): the manager's club is side 1, the computer's
side 0, sixteen players a squad. No name or byte of the original's data files is used."""
import importlib.util
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t645_t629_states', Path(__file__).resolve().parents[1] / 'T629/states.py')
T629 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T629)

HUMAN, OTHER, RIVALS = T629.HUMAN, T629.OTHER, T629.RIVALS
SIDE = 1                                    # the manager's side: `DS:D6E4 + 2 side` holds the club
ELEVEN = 11
# the duties, by the number `B6BD` takes: 1 captain, 2 corner, 3 penalty, 4 free kick, 5 goal kick
CAPTAIN, CORNER, PENALTY, FREE_KICK, GOAL_KICK = 1, 2, 3, 4, 5
B6BD, T1539, T5902 = '0AB9:B6BD', '0AB9:1539', '0AB9:5902'
# keys (the queue's codes, F582): 2 Return, 1 Esc, 13 INS, 20h Space, 5 and 7 up, 6 and 8 down, 9 and 11 the top,
# 10 and 12 the bottom, CDh the print-screen key (F233); a letter is its character
RETURN, ESC, INS, SPACE, UP, DOWN, TOP, BOTTOM, PRINT = 2, 1, 13, 0x20, 5, 6, 9, 10, 0xCD


def world(oracle, *, holder=4, injured=(), skills=(), auto=0, playing=1, marks=(), **other):
    """`holder` is the place (1 to 11; 0: nobody; 12 to 16: a reserve) of the player who holds each duty of the
    manager's side; `injured` places have no fitness; `skills` are (place, leadership value 0 to 7); `auto` is the setting
    *Auto player select* (`+F6` of the game record); `playing` is `DS:0D18`."""
    # `T629`'s squad leaves byte `+5` of the 8-byte record at 0, which gives a hardness of 255 (F212) and a bar over the
    # whole row; here `+5` is 10 and `+3` is 13 (leadership 3), and a `skills` value `v` sets `+3` to 10 + v
    ids = [pid for side in (0, RIVALS) for pid in range(side + 1, side + 17)]
    marks = [('p8', pid, offset, value) for pid in ids for offset, value in ((3, 13), (5, 10))] + list(marks) + [
        ('p15', place, 8, 0) for place in injured] + [('p8', place, 3, 10 + v) for place, v in skills]
    ds, regions = T629.world(oracle, squad=16, marks=marks, **other)
    ds = bytearray(ds)
    ds[0x0D18] = playing
    ds[0xE0DA] = 1                          # the start of the program leaves 1 here (F495, F499)
    ds[0x0D91] = 1
    ds[0xD6E4:0xD6E6] = struct.pack('<H', OTHER)
    ds[0xD6E6:0xD6E8] = struct.pack('<H', HUMAN)
    for side, base in ((0, RIVALS), (1, 0)):
        for place in range(1, ELEVEN + 1):
            at = 0xCCEF + 0x19 * (ds[0x0D56 + side] + place)
            ds[at + 0x0E:at + 0x10] = struct.pack('<H', base + place)
        for k in range(1, 6):
            word = 0 if not holder else base + holder
            ds[0xCF5C + 10 * side + 2 * k:0xCF5E + 10 * side + 2 * k] = struct.pack('<H', word)
    regions = dict(regions)
    game = bytearray(regions['game'])
    game[0xF6] = auto
    regions['game'] = bytes(game)
    return bytes(ds), regions


def pick(side=SIDE, duty=CAPTAIN):
    return (B6BD, (side, duty))


def held(*presses):
    """Keys given to the timed delays, each after `ticks` of waiting: `held((0, DOWN), (180, ESC))`."""
    return [tuple(p) for p in presses]


def now(*keys):
    """Keys pressed at once (no tick of waiting)."""
    return [(0, k) for k in keys]


DUTIES = {'captain': CAPTAIN, 'corner': CORNER, 'penalty': PENALTY, 'free kick': FREE_KICK, 'goal kick': GOAL_KICK}

# name -> (world arguments, routine, words, keys, extra)
STATES = {
    **{f'{name}, no key': ({}, B6BD, (SIDE, k), [], {}) for name, k in DUTIES.items()},
    'captain, down twice, Return': ({}, *pick(), now(DOWN, DOWN, RETURN), {}),
    'captain, up past the top, Return': ({'holder': 1}, *pick(), now(UP, RETURN), {}),
    'captain, down past the bottom': ({'holder': 11}, *pick(), now(DOWN, ESC), {}),
    'captain, the top and the bottom keys': ({}, *pick(), now(BOTTOM, TOP, 11, 12, ESC), {}),
    'captain, the other arrows': ({}, *pick(), now(7, 8, 8, ESC), {}),
    'captain, Esc after moving': ({}, *pick(), now(DOWN, DOWN, ESC), {}),
    'captain, the time runs out after moving': ({}, *pick(), now(DOWN, DOWN), {}),
    'captain, C': ({'skills': [(7, 7)]}, *pick(), now(DOWN, ord('C')), {}),
    'captain, c': ({'skills': [(7, 7)]}, *pick(), now(DOWN, ord('c')), {}),
    'captain, INS twice, then Esc': ({}, *pick(), now(INS, INS, ESC), {}),
    'captain, Space': ({}, *pick(), now(SPACE, ESC), {}),
    'captain, an unused letter': ({}, *pick(), now(ord('x'), ESC), {}),
    'captain, a key on the last tick': ({}, *pick(), held((180, DOWN), (180, DOWN)), {}),
    'captain, Return on an injured player': ({'injured': [5]}, *pick(), now(DOWN, RETURN), {}),
    'captain, the holder injured': ({'injured': [4], 'skills': [(9, 7)]}, *pick(), [], {}),
    'captain, the holder a reserve': ({'holder': 13, 'skills': [(9, 7)]}, *pick(), [], {}),
    'captain, a key already waiting': ({}, *pick(), [], {'queue': DOWN}),
    'captain, the print-screen key': ({}, *pick(), [(5, PRINT), DOWN, ord('N'), (0, ESC)], {}),
    'captain, the second manager': ({'rival_human': True}, B6BD, (0, CAPTAIN), [], {}),
    'captain, auto select on': ({'auto': 1, 'holder': 13}, *pick(), [], {}),
    'penalty, the holder injured': ({'injured': [4]}, *pick(duty=PENALTY), [], {}),
    'penalty, the holder a reserve': ({'holder': 13}, *pick(duty=PENALTY), [], {}),
    'penalty, nobody holds it': ({'holder': 0}, *pick(duty=PENALTY), [], {}),
    'corner, down, C': ({}, *pick(duty=CORNER), now(DOWN, ord('C')), {}),
    'corner, Space, then down': ({}, *pick(duty=CORNER), [(0, SPACE), DOWN], {}),
    'corner, Space, then Return': ({}, *pick(duty=CORNER), [(0, SPACE), RETURN], {}),
    'corner, Space, then Esc': ({}, *pick(duty=CORNER), [(0, SPACE), ESC], {}),
    'free kick, Space, then up': ({}, *pick(duty=FREE_KICK), [(100, SPACE), UP], {}),
    'penalty, INS, then Esc': ({}, *pick(duty=PENALTY), now(INS, ESC), {}),
    'goal kick, auto select on': ({'auto': 1}, *pick(duty=GOAL_KICK), [], {}),
    # `1539`, the check after the team screen: the captain's screen comes only here (both sides are looked at)
    'after the team screen, no captain yet': ({'holder': 0}, T1539, (), [], {}),
    'after the team screen, the captain off the pitch': ({'holder': 13}, T1539, (), [], {}),
    'after the team screen, the captain on the pitch': ({}, T1539, (), [], {}),
    'before the team screen of a new match': ({'holder': 0, 'playing': 0}, T1539, (), [], {}),
    'after the team screen, two managers': ({'holder': 0, 'rival_human': True}, T1539, (), [], {}),
    'after the team screen, auto select on': ({'holder': 0, 'auto': 1}, T1539, (), [], {}),
    # `5902`, the taker of a set piece in play: the codes are those its four callers push (F263)
    **{f'{name} in play, {who}': ({}, T5902, (side, duty, code), [], {})
       for name, duty, code in (('corner', CORNER, 9), ('penalty', PENALTY, 10), ('free kick', FREE_KICK, 11),
                                ('goal kick', GOAL_KICK, 8))
       for side, who in ((SIDE, "the manager's side"), (0, "the computer's side"))},
    'penalty in play, auto select on': ({'auto': 1}, T5902, (SIDE, PENALTY, 10), [], {}),
}
