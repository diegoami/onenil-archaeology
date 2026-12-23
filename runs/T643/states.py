"""T643 (F638): the made-up match the view is drawn in. Invented clubs, players and colours (the world of
`runs/T629/states.py`, extended); no name or byte of the original's data files is used."""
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


T629 = _load('t643_t629_states', ROOT / 'runs/T629/states.py')
CLUB, OPPONENT = T629.HUMAN, T629.OTHER          # side 1 (the fixture's entry) and side 0
SIDES = (OPPONENT, CLUB)
SQUAD, RIVALS, WEEK = 20, T629.RIVALS, 4
TEAMS = {OPPONENT: 'NOWHERE CITY', CLUB: 'MADE UP TOWN'}
NAMES = {p: f'PLAYER {chr(64 + p)}' for p in range(1, SQUAD + 1)}
NAMES.update({RIVALS + p: f'RIVAL {chr(64 + p)}' for p in range(1, SQUAD + 1)})
COLOURS = {OPPONENT: (0x4F, 0x5A, 0x6B), CLUB: (0x1F, 0x2E, 0x3C)}


def word(value):
    return struct.pack('<H', value & 0xFFFF)


def world(oracle, *, names=NAMES, teams=TEAMS, colours=COLOURS, goals=(0, 0), attendance=23456, kind=0, week=WEEK,
          speed=0, style=4, left=90, half=45, poke=(), records=()):
    """(data segment, regions). `names` maps player numbers 1 ... 40 (and 0) to names, `goals` are side 0's and
    side 1's, `speed` the game record's byte +2, `style` the byte the player letters are chosen by."""
    ds, regions = T629.world(oracle, squad=SQUAD)
    ds = bytearray(ds)
    regions = {name: bytearray(data) for name, data in regions.items()}
    for at, name in oracle.ALIASES.items():
        ds[at:at + 4] = struct.pack('<HH', 0, oracle.REGIONS[name][1])
    pool, at = bytearray(), 0
    for player in range(0, 2 * RIVALS + 1):
        label = names.get(player, '').encode('cp437')
        regions['offsets'][2 * player:2 * player + 4] = word(at) + word(at + len(label))
        pool += label
        at += len(label)
    regions['names'][:len(pool)] = pool
    for club, base in ((CLUB, 0), (OPPONENT, RIVALS)):
        for place in range(1, SQUAD + 1):
            regions['clubs'][62 * (club - 1) + 2 * (place - 1):62 * (club - 1) + 2 * place] = word(base + place)
        name = teams[club].encode('cp437')
        regions['clubnames'][16 * (club - 1):16 * club] = (bytes([len(name)]) + name).ljust(16, b'\0')
        ds[0xDA93 + 3 * club:0xDA96 + 3 * club] = bytes(colours[club])
    regions['game'][0] = week
    regions['game'][2] = speed
    regions['cal'][0xAE * CLUB + 3 * week - 0xB1:0xAE * CLUB + 3 * week - 0xAE] = bytes([kind, OPPONENT, 1])
    regions['options'][0] = style
    ds[0xD0C4], ds[0xD0C5] = goals
    ds[0xD6E8:0xD6EC] = struct.pack('<i', attendance)
    ds[0xD0AE:0xD0B0] = word(left)
    ds[0xD0AC] = half
    ds[0xA2EC] = 1                                      # the speaker is off
    for address, data in poke:
        ds[address:address + len(data)] = bytes(data)
    for region, offset, data in records:
        regions[region][offset:offset + len(data)] = bytes(data)
    return bytes(ds), {name: bytes(data) for name, data in regions.items()}


# ---- the recorded states: name -> (world, what is done) -----------------------------------------------------------
BOARD = {
    'kick-off': ({}, []),
    'a cup match, goals and the computer\'s colours clashing': (
        {'goals': (2, 13), 'attendance': 1234567, 'kind': 4, 'colours': {OPPONENT: (0x1F, 0x2E, 0x3C),
                                                                          CLUB: (0x1F, 0x4A, 0x5B)}}, []),
}
# the clock: each value drawn on the built view, one after another
CLOCK = {f'{value}': ({}, [('clock', value)]) for value in (90, 67, 45, 38, 21, 10, 9, 5, 4, 2, 0)}
CLOCK['a value of three digits'] = ({}, [('clock', 100)])
# the score as play redraws it
SCORE = {
    'a goal for each side': ({}, [('score', (1, 0)), ('score', (1, 1))]),
    'ten, then a goal taken back': ({'goals': (0, 10)}, [('score', (0, 9))]),
}
# commentary: (code, player's place, second player's place, side) as `0F94` is given them
TALK = {
    'three lines, then a fourth': ({}, [('say', (59, 0, 0, 1)), ('say', (49, 9, 0, 1)), ('say', (2, 9, 0, 1)),
                                        ('say', (8, 8, 7, 1))]),
    'the same line again is not taken': ({}, [('say', (14, 3, 0, 0)), ('say', (14, 3, 0, 0))]),
    'a goal, both sides and the second name': ({}, [('say', (10, 3, 4, 0)), ('say', (17, 4, 0, 0)),
                                                    ('say', (38, 4, 0, 0))]),
    'half time': ({}, [('say', (48, 2, 0, 1)), ('say', (64, 0, 0, 1))]),
}
# the line on row 25
LINE = {f'number {n}': ({'speed': n}, [('speed', n)]) for n in (0, 1, 30, 31)}
LINE['hang on'] = ({'speed': 5}, [('speed', 5), ('hang', None)])

# ---- the pitch: a made-up formation; positions are (row offset, column offset) from the centre spot ------------------
# the order `7A02` moves the 22 in is read from `DS:0B17`; here each is drawn once
FORMATION = {1: (0, 36), 2: (-6, 26), 3: (-2, 27), 4: (2, 27), 5: (6, 26), 6: (-5, 15), 7: (0, 16), 8: (5, 15),
             9: (-4, 4), 10: (0, 6), 11: (4, 4)}
FORMATION.update({slot + 11: (row, -column) for slot, (row, column) in list(FORMATION.items())})
FORMATION[21], FORMATION[20] = (0, -2), (-7, -3)
ROLES = {slot: (0 if slot in (1, 12) else 1 + slot % 13) for slot in FORMATION}
KICK_OFF = [('teams', None), ('start', None), ('officials', None), ('ball', (0, 0))]
PITCH = {f'the 22, style {style}': ({'style': style}, KICK_OFF) for style in range(5)}
PITCH.update({
    'the second half: the arrows turn round': ({'style': 2, 'left': 40}, KICK_OFF),
    'the ball at a player\'s feet, then carried up, down, left and right': ({}, KICK_OFF + [
        ('carry', (10, 0)), ('move', (10, (0, 6), 5)), ('move', (10, (-1, 6), 1)), ('move', (10, (0, 6), 2)),
        ('move', (10, (0, 5), 3)), ('move', (10, (0, 6), 4))]),
    'the goalkeeper with the ball, in his area and out of it': ({}, KICK_OFF + [
        ('carry', (1, 0)), ('move', (1, (0, 36), 5)), ('move', (1, (0, 24), 3))]),
    'a loose ball passes a player': ({}, KICK_OFF + [('carry', (21, 1)), ('ball', (0, -1)), ('ball', (0, -2)),
                                                     ('ball', (0, -3))]),
    'two on one cell, one leaves': ({}, KICK_OFF + [('move', (9, (0, -2), 5)), ('move', (9, (1, -2), 2))]),
    'a yellow card, put away, a red card': ({}, KICK_OFF + [('card', (0xFE, 0x0E)), ('away', None),
                                                            ('card', (0xFE, 0x0C)), ('away', None)]),
    'the linesmen move, a flag': ({}, KICK_OFF + [('carry', (21, 1)), ('lines', (0, (0xAF, 0x0E), 0)),
                                                  ('lines', (20, (0xAE, 0x0E), 1))]),
})

SCREENS = {'pitch': PITCH, 'board': BOARD, 'score': SCORE, 'clock': CLOCK, 'talk': TALK, 'line': LINE}
