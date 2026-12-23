"""T640 (F635): the made-up match the screens are drawn in, and the named states of each screen.

The world is T629's (`runs/T629/states.py`: invented clubs, players and manager) with the data a match adds: the flags
of the match, the two teams' line-up records, the calendar entry of the day. No name or byte of the original's data
files is used."""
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


T629 = _load('t640_t629_states', ROOT / 'runs/T629/states.py')
HUMAN, OTHER, MANAGER, RIVALS = T629.HUMAN, T629.OTHER, T629.MANAGER, T629.RIVALS
WEEK = 4
STARTERS = 11


def world(oracle, *, squad=16, marks=(), playing=1, over=0, mode=0, subs=9, used=0, requested=0, offered=0,
          captain=9, **other):
    """The world of a match day: `playing` is `DS:0D18`, `over` `DS:DD56`, `mode` `DS:D6DD`, `subs`/`used` the two
    sides' `DS:D6E0`/`D6DE`, `requested` `DS:D6E2`, `offered` `DS:D0BA`."""
    ds, regions = T629.world(oracle, squad=squad, marks=marks, **other)
    ds = bytearray(ds)
    for at, name in oracle.ALIASES.items():
        ds[at:at + 4] = struct.pack('<HH', 0, oracle.REGIONS[name][1])
    ds[0x0D18] = playing
    ds[0xDD56] = over
    ds[0x0D91] = 1
    ds[0xD074] = 0
    ds[0xD6DD] = mode
    ds[0xD6E0] = ds[0xD6E1] = subs
    ds[0xD6DE] = ds[0xD6DF] = used
    ds[0xD6E2] = requested
    ds[0xD0BA] = offered
    # the line-ups: the 25-byte record `DS:CCEF + 0x19 (DS:0D56[side] + place)` holds the player's number at +0Eh
    for side, base in ((0, RIVALS), (1, 0)):
        for place in range(1, STARTERS + 1):
            at = 0xCCEF + 0x19 * (ds[0x0D56 + side] + place)
            ds[at + 0x0E:at + 0x10] = struct.pack('<H', base + place)
    # the captain and the four other duties of each side, `DS:CF5E + 10 side + 2 k`: a player of the eleven
    for side, base in ((0, RIVALS), (1, 0)):
        for k in range(5):
            ds[0xCF5E + 10 * side + 2 * k:0xCF60 + 10 * side + 2 * k] = struct.pack('<H', base + captain)
    regions = dict(regions)
    game = bytearray(regions['game'])
    game[0] = WEEK
    regions['game'] = bytes(game)
    cal = bytearray(oracle.SIZE)
    for club, opponent, venue in ((HUMAN, OTHER, 1), (OTHER, HUMAN, 0x21)):
        cal[0xAE * club + 3 * WEEK - 0xB1:0xAE * club + 3 * WEEK - 0xAE] = bytes([0, opponent, venue])
    regions['cal'] = bytes(cal)
    return bytes(ds), regions


# Keys (the queue's codes, F582): 2 Return, 1 Esc, 13 INS, 5 up, 6 down, 20h Space; a letter is its character.
RETURN, ESC, INS, UP, DOWN, SPACE = 2, 1, 13, 5, 6, 0x20
KEY = {c: ord(c) for c in 'TtSNUFHCrRxYn'}
mark = T629.mark

# the team screen in play: `0AB9:D5D6(1)` with `DS:0D18` non-zero; the menu starts on its third item
TEAM = {
    'opening, then the four items': ({}, [DOWN, DOWN, DOWN, DOWN, UP, UP]),
    'opening, then Esc': ({}, [ESC]),
    'continue': ({}, [RETURN]),
    'the other side, and back': ({}, [UP, UP, RETURN, RETURN, ESC]),
    'match statistics': ({}, [UP, RETURN, RETURN, ESC]),
    'change tactics, by the item': ({}, [DOWN, RETURN, ESC, ESC]),
    'change tactics, by T': ({}, [KEY['T'], ESC, ESC]),
    'INS, the staff and back': ({}, [INS, INS, ESC]),
    'Space, the squad and back': ({}, [SPACE, ESC, ESC]),
    'the match is over': ({'over': 1}, [ESC]),
    'the match is over, continue': ({'over': 1}, [RETURN]),
    'no substitutes left': ({'subs': 0}, [ESC]),
    'two substitutes left': ({'mode': 1, 'subs': 1}, [ESC]),
    'ten players': ({'squad': 10}, [RETURN, ESC, ESC]),
    'no goalkeeper': ({'marks': [('p8', 1, 6, 3)]}, [RETURN, ESC, ESC]),
    'two goalkeepers': ({'marks': [('p8', 2, 6, 0)]}, [RETURN, ESC, ESC]),
    'four of one position': ({'marks': [('p8', pid, 6, 2) for pid in (2, 3, 4, 5)]}, [RETURN, ESC, ESC]),
    'an injured player in the eleven': ({'marks': [mark('injured', 2)]}, [RETURN]),
    # the captain `DS:CF5E` is not on the pitch: a choice of captain comes first (a timed delay, no key)
    'opening, the captain not on the pitch': ({'captain': 13}, [ESC]),
}


def to_list(keys):
    """Keys of the squad list, opened from the team screen with Space."""
    return [SPACE] + keys


def rows(n):
    return [DOWN] * n


# the squad list and the player screen in play
SQUAD = {
    'the list opens': ({}, to_list([DOWN, DOWN, UP, ESC, ESC])),
    'request a substitution, then cancel': ({}, to_list([RETURN, RETURN, ESC, ESC])),
    'request, no substitutes left': ({'subs': 0}, to_list([RETURN, ESC, ESC])),
    'the match is over': ({'over': 1}, to_list([RETURN, ESC, ESC])),
    'offered: pick off, pick on': ({'offered': 1}, to_list(rows(1) + [RETURN] + rows(11) + [RETURN, ESC, ESC])),
    'offered: pick on first, then off': ({'offered': 1}, to_list(rows(12) + [RETURN] + [UP] * 11 + [RETURN, ESC, ESC])),
    'offered: pick, then Esc cancels': ({'offered': 1}, to_list(rows(1) + [RETURN, ESC, ESC, ESC])),
    'offered, no substitutes left': ({'offered': 1, 'subs': 0}, to_list([RETURN, ESC, ESC])),
    'refused: no player here': ({'offered': 1}, to_list(rows(19) + [RETURN, ESC, ESC, ESC])),
    'refused: the final substitute must be a goalkeeper': ({'offered': 1, 'subs': 0, 'mode': 1},
                                                            to_list(rows(12) + [RETURN, ESC, ESC, ESC])),
    'refused: illegal substitution': ({'offered': 1}, to_list(rows(1) + [RETURN] + rows(1) + [RETURN, ESC, ESC, ESC])),
    'refused: two goalkeepers': ({'offered': 1}, to_list(rows(1) + [RETURN] + rows(10) + [RETURN, ESC, ESC, ESC])),
    'refused: cannot play': ({'offered': 1, 'marks': [mark('injured', 13)]},
                             to_list(rows(1) + [RETURN] + rows(11) + [RETURN, ESC, ESC, ESC])),
    'refused: nice try': ({'offered': 1, 'marks': [mark('sent off', 3)]},
                          to_list(rows(1) + [RETURN] + rows(11) + [RETURN, ESC, ESC, ESC])),
    'H, a youth player': ({}, to_list([KEY['H'], ESC, ESC, ESC])),
    'the player screen, an outfield player': ({}, to_list(rows(1) + [SPACE] + rows(3) + [ESC, ESC, ESC])),
    'the player screen, the goalkeeper': ({}, to_list([SPACE, ESC, ESC, ESC])),
}

SCREENS = {'team': ('0AB9:D5D6', [1], TEAM), 'squad': ('0AB9:D5D6', [1], SQUAD)}
NEAR = {'0AB9:D5D6'}                                            # routines that return near
PRESSES = {}                     # (screen, state) -> the keys given while its timed delays wait (none: they run out)
