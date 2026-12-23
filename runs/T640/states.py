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
          captain=9, ai_subs=None, poke=(), records=(), **other):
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
    if ai_subs is not None:
        ds[0xD6E0] = ai_subs                             # the computer side's (side 0) alone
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
    for at, data in poke:                               # further made-up bytes of the data segment
        ds[at:at + len(data)] = bytes(data)
    for region, offset, data in records:                # and of the records behind its far pointers
        body = bytearray(regions[region])
        body[offset:offset + len(data)] = bytes(data)
        regions[region] = bytes(body)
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
    # the team screen's opening sorts a sent-off player to the end of the eleven: row 11
    'refused: nice try': ({'offered': 1, 'marks': [mark('sent off', 3)]},
                          to_list(rows(10) + [RETURN] + rows(2) + [RETURN, ESC, ESC, ESC])),
    'H, a youth player': ({}, to_list([KEY['H'], ESC, ESC, ESC])),
    'the player screen, an outfield player': ({}, to_list(rows(1) + [SPACE] + rows(3) + [ESC, ESC, ESC])),
    'the player screen, the goalkeeper': ({}, to_list([SPACE, ESC, ESC, ESC])),
}


def word(value):
    return [value & 0xFF, value >> 8 & 0xFF]


# ---- 3. the notice window `6A7A`, reached through the substitution pass `6B2F` -------------------------------------
# `6B2F` asks a human side whose manager has requested a substitution (`DS:D6E2`); the computer side has none left, so
# that it makes no substitution of its own. `DS:D0AE` is the clock the pass reads.
PASS = {'requested': 1, 'ai_subs': 0, 'poke': [(0xD0AE, [20, 0])]}
KEEPER_OFF = {**PASS, 'marks': [mark('injured', 1)]}
NOTICE = {
    'offered, the time runs out': (PASS, []),
    'offered, Esc in the window': (PASS, [], {'presses': [ESC]}),
    'offered, another key, then the team screen': (PASS, [ESC], {'presses': [RETURN]}),
    'offered, the key, then the squad list': (PASS, [SPACE, ESC, ESC], {'presses': [SPACE]}),
    'forced, the goalkeeper is injured, the time runs out': (KEEPER_OFF, [ESC, ESC]),
    'forced, then the substitute goalkeeper comes on': (KEEPER_OFF, [SPACE] + rows(10) + [RETURN, DOWN, RETURN, ESC, ESC]),
    'forced, a key': (KEEPER_OFF, [ESC], {'presses': [ESC]}),
    'not requested': ({'ai_subs': 0, 'poke': [(0xD0AE, [20, 0])]}, []),
}

# ---- 6. the line of the match view `78B7` -------------------------------------------------------------------------
# the number at game byte +2 (the speed: 30 - n is printed); no key waiting, or the key given
def speed(n):
    return {'records': [('game', 2, [n])]}


LINE = {f'n = {n}': (speed(n), [], {'final': True}) for n in (0, 1, 2, 29, 30, 31, 255)}
LINE.update({
    'n = 5, key 7': (speed(5), [], {'final': True, 'queue': [7]}),
    'n = 30, key 7': (speed(30), [], {'final': True, 'queue': [7]}),
    'n = 1, key 8': (speed(1), [], {'final': True, 'queue': [8]}),
    'n = 0, key 8': (speed(0), [], {'final': True, 'queue': [8]}),
    'n = 5, key R': (dict(speed(5), poke=[(0xD0AE, [20, 0])]), [], {'final': True, 'queue': [ord('R')]}),
})

# ---- 5. the order screen of the shoot-out `7EF0` -----------------------------------------------------------------
# `7EF0` is nested in `8434`: the frame it is given holds the side at -1Fh and the two strings of players picked
LINK = 0x7000
SS = 0x9000 * 16
ORDER_ENTRY = 0x0AB9 * 16 + 0x7EF0
NESTED = {'pokes': {ORDER_ENTRY: [(SS + LINK - 0x1F, [1])]}, 'final': True, 'words': [LINK]}
PICK, UNDO = RETURN, ESC


def pick(n):
    """n picks down the list: after a pick the original puts a `down` of its own in the key queue (`232A:0783(6)`)."""
    return [PICK] * n


ORDER = {
    'empty, the cursor moves': ({}, [DOWN, DOWN, UP, UP, UP], NESTED),
    'INS, the other page of the player': ({}, [INS, INS], NESTED),
    'three picked': ({}, pick(3), NESTED),
    'three picked, one undone, one more': ({}, pick(3) + [UNDO, UP, PICK], NESTED),
    'undo with none picked': ({}, [UNDO, UNDO], NESTED),
    'complete': ({}, pick(11), NESTED),
    'one of the eleven ineligible: ten to pick': ({'marks': [mark('sent off', 5)]}, pick(10), NESTED),
}

# ---- 4. the end of the match -------------------------------------------------------------------------------------
ENDING = 0x0AB9 * 16 + 0xE1AB            # `E008` from the result screen's `DD56 := 1`
LEAVE = 0x0AB9 * 16 + 0xE1EE             # where it leaves
PRINTING = 0x0AB9 * 16 + 0x05A6          # `0577` after its `Printing.....` box: the printout itself is not run
AT_END = {'stops': [LEAVE], 'entry': '0AB9:E1AB'}
PRINT = 0x50
# the commentary's record, 6 bytes at `DS:A52A + 6 i` (template, player, a second player, a flag): the newest line at
# `DS:0380` (36), older ones below it; FFh ends the history (record 0) and marks the place after the newest (37)
TEMPLATES = (25, 17, 29, 8, 21, 11, 3)


def said(i):
    if i in (0, 37):
        return [0xFF, 0, 0, 0, 0, 0]
    return [TEMPLATES[i % 7]] + word(1 + i % 11) + word(RIVALS + 1 + i % 9) + [0]


BOOK = [(0xA52A + 6 * i, said(i)) for i in range(38)]
TALK = {'over': 1, 'poke': BOOK + [(0x0380, word(36))]}
RESULT = {
    'the result screen, another key leaves': ({'over': 1}, [ESC], AT_END),
    'Return: the team screen, and back': ({'over': 1}, [RETURN, ESC, ESC], AT_END),
    'P: the printer is ready, printing': (TALK, [PRINT], dict(AT_END, stops=[LEAVE, PRINTING], final=True)),
    'P: the printer is not ready': ({'over': 1}, [PRINT, ESC, ord('N'), ESC], dict(AT_END, printer=0x00)),
    'P: the printer is not ready, print all the same': (TALK, [PRINT, ESC, ord('Y')],
                                                        dict(AT_END, printer=0x00, stops=[LEAVE, PRINTING], final=True)),
    'Space: no commentary': ({'over': 1}, [SPACE, ESC], AT_END),
    'Space: the commentary, scrolled': (TALK, [SPACE, UP, UP, DOWN, 11, 12, 9, 10, ESC, ESC], AT_END),
}

# the match statistics `1998:045C(wait, variant)`, as the interval (`7DD3`: 1, 0) and the match's end call it
STATS = [(0xD0D2 + 10 * s + i, [3 * i + s]) for s in (0, 1) for i in range(9)]
SCORERS = [(0xD0E3 + 0x21 * s + 3 * k, word(base + player) + [minute])
           for s, base, goals in ((0, RIVALS, [(9, 12)]), (1, 0, [(10, 33), (11, 0x80 + 44)])) for k, (player, minute) in enumerate(goals, start=1)]
MATCH = {'poke': STATS + SCORERS}
TABLE = {
    'interval, the statistics wait for a key': (MATCH, [ESC], {'words': [1, 0], 'final': True}),
    'no goals': ({}, [ESC], {'words': [1, 0], 'final': True}),
    'with a player of the match': ({'poke': STATS + SCORERS + [(0xD142, word(10))]}, [ESC], {'words': [1, 0], 'final': True}),
    'at the end, no wait': (MATCH, [], {'words': [0, 0], 'final': True}),
    'the skip to the result (variant 1, DS:D075)': ({'poke': STATS + SCORERS + [(0xD075, [1])]}, [], {'words': [0, 1], 'final': True}),
}

SCREENS = {'team': ('0AB9:D5D6', [1], TEAM), 'squad': ('0AB9:D5D6', [1], SQUAD),
           'notice': ('0AB9:6B2F', [], NOTICE), 'line': ('0AB9:78B7', [], LINE), 'order': ('0AB9:7EF0', [], ORDER),
           'result': ('0AB9:E1AB', [], RESULT), 'table': ('1998:045C', [], TABLE)}
NEAR = {'0AB9:D5D6', '0AB9:6B2F', '0AB9:78B7', '0AB9:7EF0', '0AB9:E1AB'}     # routines that return near
