#!/usr/bin/env python3
"""T643 (F638): draw the match view again from the listings and compare it with the records and with the model.

    python3 runs/T643/check.py --check           every part, side by side
    python3 runs/T643/check.py --record N [SCREEN ...]   write <screen>-r000N.json (append-only)

The capture lock is not needed: the listing's code runs in Unicorn, no emulator of the original.
"""
import argparse
import hashlib
import importlib.util
import json
import random
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't643_{name}', HERE / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ORACLE, STATES, MODEL = _load('oracle'), _load('states'), _load('model')
DS = ORACLE.DS_SEG * 16
DATA = ORACLE.LISTING.data_bytes(0, 0x10000)
STORED = (0x63E2, 0x66B4, 0x19DE)                     # the three stored screens of the view, in the order drawn
CLOCK_BOX = 0x19DE
RING_AT, RING_INDEX = 0xA52A, 0x0380
STATS = 0x1998 * 16 + 0x045C
_MACHINE, CACHE = [], {}


def machine():
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def cells_of(at):
    return ORACLE.walk_block(DATA, at)[2]


def stored_screen(at):
    """The stored screen at DS:`at` by digests only: of its bytes in the data segment and of the cells it decodes to."""
    length, _, cells = ORACLE.walk_block(DATA, at)
    body = b''.join(c.to_bytes(2, 'little') + bytes([code, attribute]) for c, code, attribute in cells)
    return {'ds': at, 'length': length, 'bytes_sha256': hashlib.sha256(bytes(DATA[at:at + length])).hexdigest(),
            'cells': len(cells), 'cells_sha256': hashlib.sha256(body).hexdigest()}


def word(value):
    return struct.pack('<H', value & 0xFFFF)


# ---------------------------------------------------------------- the calls

def build(m):
    """The shirt colours and the view (`88DA`, `DA41`)."""
    m.call('0AB9:88DA', near=True)
    m.call('0AB9:DA41', near=True)


def show(m):
    """The built view onto the screen and the saved buffer, each cell keeping its origin (`E303`-`E326`)."""
    view = m.read(ORACLE.BACKGROUND, 4000)
    for target in (ORACLE.SCREEN, ORACLE.SAVED):
        m.poke(target, view)
        for k in range(4000):
            origin = m.origin.get(ORACLE.BACKGROUND + k)
            if origin is None:
                m.origin.pop(target + k, None)
            else:
                m.origin[target + k] = origin


def clear_ring(m):
    m.poke(DS + RING_INDEX, word(0))
    m.poke(DS + RING_AT + 6, bytes([0xFF]) * 0x27D8)


def do(m, action):
    what, value = action
    ds_record = lambda slot: DS + REC + 25 * slot
    if what == 'start':
        m.call('1998:09E9', [ORACLE.DS_SEG, BALL])
        for at in (OFFICIALS, OFFICIALS + 7, OFFICIALS + 14, MARK):
            m.call('1998:0987', [ORACLE.DS_SEG, at])
        m.call('0AB9:75E5', near=True)
        return
    if what == 'teams':
        for slot, position in STATES.FORMATION.items():
            m.poke(ds_record(slot), record_of({'slot': slot, 'position': position, 'previous': OFF, 'toggle': 0}, slot))
            m.poke(ORACLE.REGIONS['p8'][1] * 16 + 8 * slot + 6, bytes([STATES.ROLES[slot]]))
        for slot in DATA[0x0B17 + 1:0x0B17 + 23]:
            m.call('0AB9:6E28', [ORACLE.DS_SEG, REC + 25 * slot])
        return
    if what == 'officials':
        m.call('0AB9:033E', near=True)
        for i in range(3):
            m.call('1998:087B', [ORACLE.DS_SEG, OFFICIALS + 7 * i])
        return
    if what == 'ball':
        m.poke(DS + BALL, pos(value))
        m.call('1998:0A16', [ORACLE.DS_SEG, BALL])
        return
    if what == 'carry':
        m.poke(DS + 0xD09F, bytes([value[0]]))
        m.poke(DS + 0xCF53, bytes([value[1]]))
        return
    if what == 'move':
        slot, position, heading = value
        m.poke(ds_record(slot), pos(position))
        m.poke(ds_record(slot) + 0x10, bytes([heading]))
        m.call('0AB9:6E28', [ORACLE.DS_SEG, REC + 25 * slot])
        return
    if what == 'card':
        referee = m.read(DS + OFFICIALS + 14, 2)
        m.call('1998:09A3', [int.from_bytes(bytes(value), 'little'), int.from_bytes(referee, 'little'),
                             ORACLE.DS_SEG, MARK])
        return
    if what == 'away':
        m.call('1998:093F', [ORACLE.DS_SEG, MARK])
        return
    if what == 'lines':
        column, shape, flag = value
        m.poke(DS + 0xCF47, bytes([column & 0xFF]))
        m.poke(DS + 0xCF5A, bytes(shape))
        m.poke(DS + 0xD0BC, bytes([flag]))
        m.call('0AB9:760C', near=True)
        return
    if what == 'clock':
        m.call('0AB9:00D6', [value, 3], near=True)
    elif what == 'score':
        m.poke(DS + 0xD0C4, bytes(value))
        m.call('1998:02DF', [ORACLE.DS_SEG, 0xDD58])
    elif what == 'say':
        code, actor, second, side = value
        m.call('0AB9:0F94', [side, actor, second, code], near=True)
    elif what == 'speed':
        m.call('0AB9:78B7', near=True)
    else:
        m.call('0AB9:DB68', near=True)


def draw(screen, states=None, patches=()):
    """The record of one screen: each state's view, then the view after each action."""
    m = ORACLE.Machine() if patches else machine()      # changed bytes go in a machine of their own
    table = STATES.SCREENS[screen]
    out = []
    for name in states or table:
        world, actions = table[name]
        ds, regions = STATES.world(ORACLE, **world)
        m.start(ds, regions, patches=patches)
        build(m)
        show(m)
        clear_ring(m)
        steps = [None] + list(actions) if screen == 'board' else list(actions)
        for step, action in enumerate(steps):
            if action is not None:
                if action[0] == 'hang':
                    m.poke(DS + 0xD0B8, b'\0')
                do(m, action)
            entry = {'name': name, 'step': step, 'world': world, 'actions': list(actions[:step + (screen != 'board')])}
            entry.update(m.capture())
            out.append(entry)
    used = sorted({at for entry in out for at in entry['screens'].values()})
    return {'task': 'T643', 'edition': '96', 'screen': screen, 'stored_screens': [stored_screen(at) for at in used],
            'states': json.loads(json.dumps(out))}


def text(record):
    head = {k: v for k, v in record.items() if k != 'states'}
    lines = ',\n'.join(json.dumps(s, separators=(',', ':')) for s in record['states'])
    return json.dumps(head)[:-1] + ', "states": [\n' + lines + '\n]}\n'


def latest(screen):
    return json.loads(sorted(HERE.glob(f'{screen}-r*.json'))[-1].read_text())


def captures(record, state):
    return [s for s in record['states'] if s['name'] == state]


def printed_text(capture, row):
    line = [' '] * 80
    for r, column, code, _ in capture['cells']:
        if r == row and code is not None:
            line[column - 1] = bytes([code or 32]).decode('cp437')
    return ''.join(line)


def differences(record, fresh):
    out = []
    if record['stored_screens'] != fresh['stored_screens']:
        out.append('the stored screens differ')
    a = {(s['name'], s['step']): s for s in record['states']}
    b = {(s['name'], s['step']): s for s in fresh['states']}
    for key in sorted(set(a) | set(b)):
        if key not in a or key not in b:
            out.append(f'{key}: only on one side')
            continue
        for field in sorted(set(a[key]) | set(b[key])):
            if a[key].get(field) != b[key].get(field):
                out.append(f'{key}: {field} differs')
    return out


def altered_stored_screens(blocks):
    """Patches that change every character byte of these stored screens (to another printable character)."""
    patches = []
    for block in sorted(blocks):
        for at in ORACLE.walk_block(DATA, block)[1]:
            patches.append((DS + at, bytes([0x7E if DATA[at] != 0x7E else 0x7D])))
    return patches


def leaks(screen):
    """The recorded cells that change when the stored screens' characters are changed: none is allowed (rule 14)."""
    record = latest(screen)
    fresh = draw(screen, patches=altered_stored_screens(set(STORED) | {s['ds'] for s in record['stored_screens']}))
    after = {(s['name'], s['step']): {(c[0], c[1]): c[2] for c in s['cells']} for s in fresh['states']}
    out = []
    for state in record['states']:
        key = (state['name'], state['step'])
        for row, column, code, _ in state['cells']:
            if code is not None and after.get(key, {}).get((row, column), code) != code:
                out.append((key, row, column))
    return out


def record_problems(screens=None):
    out = []
    for screen in screens or STATES.SCREENS:
        out += [f'{screen}: {x}' for x in differences(latest(screen), draw(screen))]
        out += [f'{screen}: a stored screen\'s cell is written out: {x}' for x in leaks(screen)[:5]]
    return out


# ---------------------------------------------------------------- the model against the machine code

def noise(rng, n=4000):
    return bytes(rng.getrandbits(8) for _ in range(n))


def letters(rng, low, high):
    return ''.join(rng.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz -.{`') for _ in range(rng.randint(low, high)))


def board_cases():
    rng = random.Random(6431)
    cases = []
    for i in range(40):
        palette = [0x1F, 0x2E, 0x3C]
        cases.append(('board', i, {
            'teams': {c: letters(rng, 1, 15) for c in STATES.SIDES},
            'colours': {c: tuple(rng.choice(palette) for _ in range(3)) for c in STATES.SIDES},
            'goals': (rng.choice([0, 3, 12, 255]), rng.choice([0, 9, 10, 100])),
            'attendance': rng.choice([0, 7, 80000, 1234567, 2 ** 31 - 1, -5]),
            'kind': rng.randrange(11), 'week': rng.randrange(1, 0x3B)}))
    return cases


def score_cases():
    rng = random.Random(6432)
    return [('score', i, (rng.choice([0, 1, 9, 10, 99, 100, 255]), rng.randrange(256))) for i in range(40)]


def clock_cases():
    rng = random.Random(6433)
    values = list(range(0, 101)) + [123, 999, 1000, 9999, 10000, 65535] + [rng.randrange(65536) for _ in range(40)]
    return [('clock', i, v) for i, v in enumerate(values)]


def step_cases():
    rng = random.Random(6434)
    cases = []
    for i in range(400):
        left = rng.choice([0, 1, 2, 45, 46, 90, 91, 128, 129, 65535])
        state = {'runs': rng.choice([0, 1, 1, 1]), 'wait': rng.choice([0, 0, 1, 2]), 'left': left,
                 'added': rng.choice([0, 0, 1, 2, 5, (-left) % 65536]),
                 'half': rng.choice([45, 45, (left - 1) % 256, left % 256, 127, 128]),
                 'elapsed': rng.choice([0, 90, 127, 128, 129]), 'reload': rng.choice([0, 1, 32])}
        cases.append(('step', i, state))
    return cases


def talk_cases():
    rng = random.Random(6435)
    cases = []
    for i in range(80):
        players = [0] + list(range(1, STATES.SQUAD + 1)) + list(range(STATES.RIVALS + 1, STATES.RIVALS + STATES.SQUAD + 1))
        names = {p: letters(rng, 0 if i % 8 == 0 else 1, 11) for p in players}
        index = rng.choice([0, 1, 2, 3, 4, 5, 9, 1698, 1699, 1700])

        def entry():
            return (rng.randrange(68), rng.choice(players), rng.choice(players), rng.randrange(2))
        ring = {}
        for back in range(5):
            at = index - back
            if at > 0:
                ring[at] = None if rng.random() < 0.1 and back else entry()
        says, last = [], ring.get(index)
        for _ in range(rng.choice([1, 2, 4])):
            code = (i * 3 + len(says)) % 68
            said = (code, rng.randrange(STATES.SQUAD + 1), rng.randrange(STATES.SQUAD + 1), rng.randrange(2))
            if says and rng.random() < 0.4:
                said = says[-1]
            elif not says and last is not None and rng.random() < 0.3:
                code, one, two, side = last                  # the newest record again, by places in the club
                base = STATES.RIVALS if side == 0 else 0
                places = [0 if not p else p - base for p in (one, two)]
                if all(0 <= p <= STATES.SQUAD for p in places):
                    said = (code, places[0], places[1], side)
            says.append(said)
        cases.append(('talk', i, names, index, ring, says))
    return cases


def speed_cases():
    return [('speed', i, n) for i, n in enumerate([0, 1, 2, 15, 29, 30, 31, 32, 39, 40, 41, 100, 129, 130, 255])]


def hang_cases():
    rng = random.Random(6436)
    cases = []
    for i in range(80):
        cases.append(('hang', i, {'D074': rng.choice([0, 0, 0, 1]), 'left': rng.choice([0, 1, 90]),
                                  'D0B9': rng.choice([0, 0, 0, 1]), 'runs': rng.choice([0, 0, 1]),
                                  'D1CC': rng.choice([0, 0, 1])}))
    return cases


OFF, WAITING = (11, 0), (-9, 0)
REC, BALL, OFFICIALS, MARK = 0xCCEF, 0xCF46, 0xCF2E, 0xCF56


def place(rng, rows=(-9, 9), columns=(-39, 39)):
    """A position: now and then off the pitch, often in a few busy places (so that things meet)."""
    pick = rng.random()
    if pick < 0.15:
        return (rng.randint(-1, 1), rng.randint(-1, 1))
    if pick < 0.3:
        return (rng.choice([-6, -5, 0, 5, 6]), rng.choice([-39, -38, -37, -26, -25, -24, 24, 25, 26, 37, 38, 39]))
    return (rng.randint(*rows), rng.randint(*columns))


def a_player(rng, slot):
    position = OFF if rng.random() < 0.1 else place(rng)
    pick = rng.random()
    previous = position if pick < 0.2 else OFF if pick < 0.3 else place(rng)
    if pick > 0.8 and position != OFF:                  # a step along one axis
        previous = (position[0], position[1] + rng.choice([-1, 1])) if pick < 0.9 else (position[0] + rng.choice([-1, 1]), position[1])
    return {'slot': slot, 'position': position, 'previous': previous, 'toggle': rng.randrange(2),
            'heading': rng.randrange(1, 6), 'role': rng.randrange(14)}


def a_ball(rng):
    position = OFF if rng.random() < 0.1 else place(rng)
    previous = OFF if rng.random() < 0.15 else position if rng.random() < 0.2 else place(rng)
    return {'position': position, 'previous': previous, 'airborne': rng.randrange(2),
            'vx': rng.choice([0, 1, 2, 3, 4, 9]), 'vy': 0, 'time': 1}


def turn_cases():
    rng = random.Random(6437)
    cases = []
    for i in range(900):
        slot = rng.choice([1, 12]) if i % 4 == 0 else rng.randrange(1, 23)
        player = a_player(rng, slot)
        other = rng.randrange(1, 23)
        game = {'left': rng.choice([0, 45, 46, 90]), 'half': 45, 'carrier': slot if rng.random() < 0.5 else other,
                'loose': int(rng.random() < 0.25), 'ball': a_ball(rng)}
        if player['position'] == OFF and game['carrier'] == slot:
            game['carrier'] = slot % 22 + 1                  # nobody off the pitch has the ball
        cases.append(('turn', i, rng.randrange(5), player, game))
    return cases


def ball_cases():
    rng = random.Random(6438)
    cases = [('ball', i, a_ball(rng), rng.randrange(3)) for i in range(150)]
    # the ball in the air where the speed's rule matters: t above 1 (a quotient gives another character), and a
    # product whose low word is 2 or less
    for n, (vx, vy, time) in enumerate([(0, -1, 29), (0, 1, 3), (3, 4, 10), (0, 1, 2), (16384, 0, 4), (-32768, 2, 1),
                                        (2, 1, 65535)]):
        for k, column in enumerate((-20, 3, 25)):
            cases.append(('ball', 150 + 3 * n + k, {'position': (-4, column), 'previous': (-4, column + 1),
                                                    'airborne': 1, 'vx': vx, 'vy': vy, 'time': time}, k))
    return cases


def a_mark(rng):
    position, pick = place(rng), rng.random()
    previous = position if pick < 0.2 else WAITING if pick < 0.3 else place(rng)
    return {'position': position, 'previous': previous, 'glyph': (rng.randrange(256), rng.choice([5, 14]))}


def mark_cases():
    rng = random.Random(6439)
    shapes = [(0xFE, 0x0E), (0xFE, 0x0C), (0xAF, 0x0E), (0xAE, 0x0E)]
    cases = [('mark', i, rng.choice(['draw', 'away', 'beside']), a_mark(rng), rng.choice(shapes), place(rng, columns=(-38, 38)),
              rng.randrange(8)) for i in range(400)]
    return cases


def officials_cases():
    rng = random.Random(6440)
    cases = []
    for i in range(200):
        officials = [{'position': place(rng), 'previous': place(rng) if rng.random() < 0.7 else None} for _ in range(3)]
        for official in officials:
            if official['previous'] is None:
                official['previous'] = official['position']
        state = {'officials': officials, 'carrier': rng.randrange(1, 23), 'left': rng.choice([10, 45, 46, 80]),
                 'toggles': (rng.randrange(2), rng.randrange(2)), 'ball_column': rng.choice([-20, -1, 0, 1, 20]),
                 'flag': rng.randrange(2), 'shape': rng.choice([(0xAF, 0x0E), (0xAE, 0x0E)])}
        columns = {}
        for side in (range(1, 12), range(12, 23)):
            whole = rng.choice([None, None, (1, 39), (-39, -1)])         # sometimes a side all in one half
            for slot in side:
                low, high = whole or rng.choice([(-39, 39), (1, 39), (-39, -1), (0, 0)])
                columns[slot] = rng.randint(low, high)
        cases.append(('officials', i, state, columns, rng.choice(['glyphs', 'lines', 'start'])))
    return cases


def pitch_cases():
    return turn_cases() + ball_cases() + mark_cases() + officials_cases()


def all_cases():
    return (board_cases() + score_cases() + clock_cases() + step_cases() + talk_cases() + speed_cases() + hang_cases()
            + pitch_cases())


def ring_bytes(entry):
    """A record of the commentary's ring as six bytes; None: the end mark (its first byte only)."""
    if entry is None:
        return b'\xff'
    code, first, second, side = entry
    return bytes([code]) + word(first) + word(second) + bytes([side])


def pos(position):
    return bytes([position[0] & 0xFF, position[1] & 0xFF])


def unpos(data):
    return tuple(b - 256 if b > 127 else b for b in data)


def record_of(player, number=0):
    """A player's 25-byte record: position, previous position, glyph, toggle, place in the 22, number, heading."""
    body = bytearray(25)
    body[0:4] = pos(player['position']) + pos(player['previous'])
    body[6], body[7] = player['toggle'], player['slot']
    body[0x0E:0x10] = word(number)
    body[0x10] = player.get('heading', 5)
    return bytes(body)


def ball_of(ball):
    body = bytearray(15)
    body[0:4] = pos(ball['position']) + pos(ball['previous'])
    body[4:6] = bytes([7, 15])
    body[7:9], body[9:11], body[11:13] = word(ball['vx']), word(ball['vy']), word(ball['time'])
    body[14] = ball['airborne']
    return bytes(body)


def scene(rng, spots, marks=()):
    """A made-up screen and background: the screen shows the background except where the noise says otherwise; the
    cells at `spots` hold a ball, an official, a mark, the background or noise."""
    background = noise(rng)
    screen = bytearray(background)
    for _ in range(300):
        at = 2 * rng.randrange(2000)
        screen[at:at + 2] = noise(rng, 2)
    for spot in spots:
        if spot == OFF:
            continue
        at = MODEL.index(spot)
        kind = rng.randrange(5)
        if kind == 1:
            screen[at:at + 2] = bytes([rng.choice([7, 9]), 15])
        elif kind == 2:
            screen[at:at + 2] = bytes([rng.randrange(256), 5])
        elif kind == 3:
            screen[at:at + 2] = bytes(rng.choice([(0xFE, 0x0E), (0xFE, 0x0C), (0xAF, 0x0E), (0xAE, 0x0E)]))
        elif kind == 4:
            screen[at:at + 2] = background[at:at + 2]
    return bytes(background), bytes(screen)


def pitch_observe(case, m, rng):
    kind = case[0]
    if kind == 'turn':
        _, _, style, player, game = case
        spots = [player['position'], player['previous'], game['ball']['position'], game['ball']['previous']]
        if player['position'] != OFF:
            spots += [MODEL.carried(player['position'], way, player['heading']) for way in (-1, 1)]
    elif kind == 'ball':
        spots = [case[2]['position'], case[2]['previous']]
    elif kind == 'mark':
        spots = [case[3]['position'], case[3]['previous']]
    else:
        spots = [o[key] for o in case[2]['officials'] for key in ('position', 'previous')]
    background, screen = scene(rng, spots)
    ds, regions = STATES.world(ORACLE, style=case[2] if kind == 'turn' else 4)
    m.start(ds, regions)
    m.call('0AB9:88DA', near=True)
    m.poke(ORACLE.BACKGROUND, background)
    m.poke(ORACLE.SCREEN, screen)
    out = {'background': background, 'before': screen}
    if kind == 'turn':
        _, _, style, player, game = case
        slot = player['slot']
        number = slot
        m.poke(ORACLE.REGIONS['p8'][1] * 16 + 8 * number + 6, bytes([player['role']]))
        m.poke(DS + REC + 25 * slot, record_of(player, number))
        m.poke(DS + BALL, ball_of(game['ball']))
        m.poke(DS + 0xD0AE, word(game['left']))
        m.poke(DS + 0xD09F, bytes([game['carrier']]))
        m.poke(DS + 0xCF53, bytes([game['loose']]))
        m.call('0AB9:6E28', [ORACLE.DS_SEG, REC + 25 * slot])
        rec, ball = m.read(DS + REC + 25 * slot, 25), m.read(DS + BALL, 6)
        out['after'] = (m.read(ORACLE.SCREEN, 4000), rec[2:4], rec[6], ball[0:2], ball[2:4])
    elif kind == 'ball':
        _, _, ball, _ = case
        m.poke(DS + BALL, ball_of(ball))
        m.call('1998:0A16', [ORACLE.DS_SEG, BALL])
        out['after'] = (m.read(ORACLE.SCREEN, 4000), m.read(DS + BALL + 2, 2))
    elif kind == 'mark':
        _, _, what, mark, shape, beside, _ = case
        m.poke(DS + MARK, pos(mark['position']) + pos(mark['previous']) + bytes(mark['glyph']) + b'\0')
        if what == 'draw':
            m.call('1998:087B', [ORACLE.DS_SEG, MARK])
        elif what == 'away':
            m.call('1998:093F', [ORACLE.DS_SEG, MARK])
        else:
            m.call('1998:09A3', [int.from_bytes(bytes(shape), 'little'), int.from_bytes(pos(beside), 'little'),
                                 ORACLE.DS_SEG, MARK])
        out['after'] = (m.read(ORACLE.SCREEN, 4000), m.read(DS + MARK, 6))
    else:
        _, _, state, columns, what = case
        for slot, column in columns.items():
            m.poke(DS + REC + 25 * slot, record_of({'slot': slot, 'position': (0, column), 'previous': (0, column),
                                                    'toggle': 0}))
        for slot, toggle in zip((1, 12), state['toggles']):
            m.poke(DS + REC + 25 * slot + 6, bytes([toggle]))
        for i, official in enumerate(state['officials']):
            m.poke(DS + OFFICIALS + 7 * i, pos(official['position']) + pos(official['previous']) + bytes([0x21, 5, 0]))
        m.poke(DS + 0xD0AE, word(state['left']))
        m.poke(DS + 0xD09F, bytes([state['carrier']]))
        m.poke(DS + 0xCF47, bytes([state['ball_column'] & 0xFF]))
        m.poke(DS + 0xD0BC, bytes([state['flag']]))
        # the flag's record `CF56`; its glyph word is `DS:CF5A`, which `1A18` sets to the flag's shape
        m.poke(DS + MARK, pos(WAITING) * 2 + bytes(state['shape']) + b'\0')
        if what == 'glyphs':
            m.call('0AB9:033E', near=True)
        elif what == 'lines':
            m.call('0AB9:760C', near=True)
        else:
            for i in (1, 0):
                m.call('0AB9:759A', [i, 0x1234], near=True)
        records = m.read(DS + OFFICIALS, 21)
        out['after'] = (m.read(ORACLE.SCREEN, 4000), [records[7 * i:7 * i + 6] for i in range(3 if what == 'glyphs' else 2)],
                        [m.read(DS + REC + 25 * slot + 6, 1)[0] for slot in (1, 12)])
    return out


def pitch_rule(case, seen, model):
    kind = case[0]
    screen, background = bytearray(seen['before']), seen['background']
    first, second = STATES.COLOURS[STATES.OPPONENT], STATES.COLOURS[STATES.CLUB]
    outfield, keeper = model.shirts(first, second)
    if kind == 'turn':
        _, _, style, player, game = case
        player, ball = dict(player), dict(game['ball'])
        ball['speed'] = model.ball_speed(ball['vx'], ball['vy'], ball['time'])
        state = {'first_half': game['left'] > game['half'], 'carrier': game['carrier'], 'loose': game['loose'], 'ball': ball}
        model.player_draw(screen, background, DATA, style, player, state, outfield, keeper)
        return (bytes(screen), pos(player['previous']), player['toggle'], pos(ball['position']), pos(ball['previous']))
    if kind == 'ball':
        ball = dict(case[2])
        ball['speed'] = model.ball_speed(ball['vx'], ball['vy'], ball['time'])
        model.ball_draw(screen, background, ball, DATA)
        return (bytes(screen), pos(ball['previous']))
    if kind == 'mark':
        _, _, what, mark, shape, beside, _ = case
        mark = dict(mark)
        if what == 'draw':
            model.official_draw(screen, background, mark)
        elif what == 'away':
            model.put_away(screen, background, mark)
        else:
            model.mark_beside(screen, background, DATA, mark, beside, shape)
        return (bytes(screen), pos(mark['position']) + pos(mark['previous']) + bytes(mark['glyph']))
    _, _, state, columns, what = case
    officials = [dict(o, glyph=(0x21, 5)) for o in state['officials']]
    keepers = {slot: {'slot': slot, 'toggle': toggle} for slot, toggle in zip((1, 12), state['toggles'])}
    side = int(state['carrier'] < 12)
    first_half = state['left'] > 45
    if what == 'glyphs':
        model.official_glyphs(DATA, officials, keepers[1 if side else 12], first_half)
    elif what == 'lines':
        flag = {'position': WAITING, 'previous': WAITING, 'glyph': (0, 0)}
        for i, official in enumerate(officials[:2]):            # linesman i watches side i's defence
            slots = range(2, 12) if i else range(13, 23)
            way = model.direction(DATA, 1 if i else 12, first_half)
            column = model.offside_column(way, [columns[s] for s in slots])
            official['position'] = (official['position'][0], column)
            model.official_draw(screen, background, official)
            if state['flag'] and column and (column > 0) == (state['ball_column'] > 0):
                model.mark_beside(screen, background, DATA, flag, official['position'], state['shape'])
    else:
        for i, official in enumerate(officials[:2]):
            way = model.direction(DATA, 1 if i else 12, first_half)
            official['position'] = official['previous'] = (model.linesman_row(way), 0)
    records = [pos(o['position']) + pos(o['previous']) + bytes(o['glyph']) for o in officials]
    return (bytes(screen), records[:3 if what == 'glyphs' else 2], [keepers[s]['toggle'] for s in (1, 12)])


def player_of(side, place):
    """The player number in a place of the side's club (place 0: none)."""
    return 0 if not place else (STATES.RIVALS if side == 0 else 0) + place


def observe(case):
    """What the routines leave, for one case (kept: the model does not enter)."""
    kind, key = case[0], (case[0], case[1])
    if key in CACHE:
        return CACHE[key]
    m = machine()
    rng = random.Random(f'{kind} {case[1]}')
    if kind in ('turn', 'ball', 'mark', 'officials'):
        CACHE[key] = pitch_observe(case, m, rng)
        return CACHE[key]
    before = noise(rng)
    names = case[2] if kind == 'talk' else STATES.NAMES
    world = case[2] if kind == 'board' else {'names': names, 'style': 4}
    if kind == 'speed':
        world = {'speed': case[2]}
    ds, regions = STATES.world(ORACLE, **world)
    m.start(ds, regions)
    screen, saved = ORACLE.SCREEN, ORACLE.SAVED
    out = {'before': before}
    if kind == 'board':
        label_at = ORACLE.REGIONS['options'][1] * 16 + 0x100
        game, cal = regions['game'], regions['cal']
        entry = cal[0xAE * STATES.CLUB + 3 * game[0] - 0xB1]
        m.call('1B55:142B', [ORACLE.REGIONS['options'][1], 0x100, entry, game[0]])
        label = m.read(label_at, 21)
        out['label'] = label[1:1 + label[0]].decode('cp437')
        m.poke(ORACLE.BACK, before)
        build(m)
        out['after'] = (m.read(ORACLE.BACK, 4000), m.read(ORACLE.BACKGROUND, 4000), m.read(DS + 0xD0C8, 4))
    else:
        m.call('0AB9:88DA', near=True)
        m.poke(screen, before)
        m.poke(saved, before)
    if kind == 'score':
        do(m, ('score', case[2]))
        out['after'] = m.read(screen, 4000)
    elif kind == 'clock':
        do(m, ('clock', case[2]))
        out['after'] = m.read(screen, 4000)
    elif kind == 'step':
        state = case[2]
        clear_ring(m)
        for at, data in ((0xD0B8, bytes([state['runs']])), (0xD0B0, word(state['wait'])), (0xD0AE, word(state['left'])),
                         (0xD0B4, word(state['added'])), (0xD0AC, bytes([state['half']])),
                         (0xD0B2, word(state['elapsed'])), (0x0D28, bytes([state['reload']]))):
            m.poke(DS + at, data)
        m.call('0AB9:7B7B', [0x1234], near=True)
        al = m.uc.reg_read(ORACLE.X.UC_X86_REG_AX) & 0xFF
        after = [m.read(DS + at, n) for at, n in ((0xD0B8, 1), (0xD0B0, 2), (0xD0AE, 2), (0xD0B4, 2), (0xD0AC, 1),
                                                  (0xD0B2, 2), (0x0D28, 1))]
        out['after'] = (m.read(screen, 4000), m.read(saved, 4000), [int.from_bytes(b, 'little') for b in after], al)
    elif kind == 'talk':
        _, _, names, index, ring, says = case
        clear_ring(m)
        m.poke(DS + RING_INDEX, word(index))
        for at, entry in ring.items():
            m.poke(DS + RING_AT + 6 * at, ring_bytes(entry))
        for said in says:
            do(m, ('say', said))
        new = int.from_bytes(m.read(DS + RING_INDEX, 2), 'little')
        near = {}
        for at in sorted({*ring, new, new % 1700 + 1, 1, 2}):
            raw = m.read(DS + RING_AT + 6 * at, 6)
            near[at] = raw[:1] if raw[0] == 0xFF else raw
        out['after'] = (m.read(screen, 4000), m.read(saved, 4000), new, near)
    elif kind == 'speed':
        do(m, ('speed', None))
        out['after'] = m.read(screen, 4000)
    elif kind == 'hang':
        state = case[2]
        for at, data in ((0xD074, bytes([state['D074']])), (0xD0AE, word(state['left'])), (0xD0B9, bytes([state['D0B9']])),
                         (0xD0B8, bytes([state['runs']])), (0xD1CC, bytes([state['D1CC']]))):
            m.poke(DS + at, data)
        m.poke(STATS, b'\xca\x04\x00')              # the statistics screen (F635): only that it is called is checked
        called = []
        import unicorn
        hook = m.uc.hook_add(unicorn.UC_HOOK_CODE, lambda uc, a, n, _: called.append(a), None, STATS, STATS)
        do(m, ('hang', None))
        m.uc.hook_del(hook)
        after = {'D074': m.read(DS + 0xD074, 1)[0], 'D1CC': m.read(DS + 0xD1CC, 1)[0]}
        out['after'] = (m.read(screen, 4000), after, bool(called))
    CACHE[key] = out
    return out


def rule(case, seen, model):
    """The same from the model."""
    kind = case[0]
    if kind in ('turn', 'ball', 'mark', 'officials'):
        return pitch_rule(case, seen, model)
    screen, saved = bytearray(seen['before']), bytearray(seen['before'])
    first, second = STATES.COLOURS[STATES.OPPONENT], STATES.COLOURS[STATES.CLUB]
    outfield, keeper = model.shirts(first, second)
    if kind == 'board':
        world = case[2]
        first, second = (world['colours'][c] for c in STATES.SIDES)
        outfield, keeper = model.shirts(first, second)
        model.board(screen, DATA, [cells_of(at) for at in STORED], [world['teams'][c] for c in STATES.SIDES], outfield,
                    seen['label'], world['goals'], world['attendance'])
        return (bytes(screen), bytes(screen), bytes(outfield + keeper))
    if kind == 'score':
        model.score(screen, case[2])
        return bytes(screen)
    if kind == 'clock':
        model.clock(screen, DATA, cells_of(CLOCK_BOX), case[2])
        return bytes(screen)
    if kind == 'step':
        state = dict(case[2])
        value, code = model.clock_step(state)
        if value is not None:
            model.clock(screen, DATA, cells_of(CLOCK_BOX), value)
        if code is not None:
            for buffer in (screen, saved):
                model.say(buffer, DATA, {}, 0, (code, 0, 0, 1), lambda p: STATES.NAMES.get(p, ''), outfield)
        numbers = [state[k] for k in ('runs', 'wait', 'left', 'added', 'half', 'elapsed', 'reload')]
        return (bytes(screen), bytes(saved), numbers, int(code is not None))
    if kind == 'talk':
        _, _, names, index, ring, says = case
        ring = dict(ring)
        name = lambda player: names.get(player, '')
        for said in says:
            code, actor, other, side = said
            entry = (code, player_of(side, actor), player_of(side, other), side)
            old, held = index, dict(ring)
            index = model.say(screen, DATA, ring, index, entry, name, outfield)
            model.say(saved, DATA, held, old, entry, name, outfield)
        after = {at: ring_bytes(ring.get(at)) for at in seen['after'][3]}
        return (bytes(screen), bytes(saved), index, after)
    if kind == 'speed':
        model.speed(screen, case[2])
        return bytes(screen)
    state = dict(case[2])
    shown = model.hang_on(screen, state)
    return (bytes(screen), {'D074': state['D074'], 'D1CC': state['D1CC']}, shown)


def where(a, b):
    if isinstance(a, (bytes, bytearray)) and len(a) == 4000:
        at = next(i for i in range(4000) if a[i] != b[i])
        return f'row {at // 160 + 1} column {at % 160 // 2 + 1}: {a[at]:02X} / {b[at]:02X}'
    if isinstance(a, tuple):
        i = next(i for i in range(len(a)) if a[i] != b[i])
        return f'part {i}: {where(a[i], b[i])}'
    return f'{a} / {b}'


def comparison_problems(model=MODEL, cases=None):
    """The model against the machine code."""
    problems = []
    for case in all_cases() if cases is None else cases:
        seen = observe(case)
        try:
            got = rule(case, seen, model)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{case[:2]}: the model fails with {e!r}')
        else:
            want = seen['after']
            if case[0] == 'talk':
                want, got = want, got
            if got != want:
                problems.append(f'{case[:2]}: the machine code / the model differ at {where(want, got)}')
        if len(problems) >= 5:
            break
    return problems


def problems():
    return comparison_problems() + record_problems()


# ---------------------------------------------------------------- the parts of `--check`, run side by side

PART_JOBS = 4
MODEL_PARTS = {'board': lambda: board_cases() + score_cases() + clock_cases(),
               'talk': lambda: step_cases() + talk_cases() + speed_cases() + hang_cases(),
               'pitch': pitch_cases}


def parts():
    return [f'model:{name}' for name in ('pitch', 'talk', 'board')] + ['records', 'leaks']


def part_problems(part):
    if part.startswith('model:'):
        return comparison_problems(cases=MODEL_PARTS[part[6:]]())
    out = []
    for screen in STATES.SCREENS:
        if part == 'records':
            out += [f'{screen}: {x}' for x in differences(latest(screen), draw(screen))]
        else:
            out += [f'{screen}: a stored screen\'s cell is written out: {x}' for x in leaks(screen)[:5]]
    return out


def run_part(part, script):
    """One part in a process of its own; a part that does not end with its own `done` line is a problem too."""
    got = subprocess.run([sys.executable, '-B', str(script), '--part', part], capture_output=True, text=True)
    lines = got.stdout.splitlines()
    if got.returncode == 0 and lines == [f'done {part}']:
        return []
    found = [line for line in lines if line != f'done {part}']
    return found or [f'{part}: the part did not finish (exit {got.returncode}): {got.stderr.strip()[-300:]}']


def side_by_side(script=None):
    with ThreadPoolExecutor(PART_JOBS) as pool:
        return [line for lines in pool.map(lambda part: run_part(part, script or HERE / 'check.py'), parts())
                for line in lines]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', type=int)
    parser.add_argument('--part')
    parser.add_argument('screens', nargs='*')
    args = parser.parse_args()
    if args.record:
        for screen in args.screens or STATES.SCREENS:
            path = HERE / f'{screen}-r{args.record:04d}.json'
            if not path.exists():
                with open(path, 'x') as out:
                    out.write(text(draw(screen)))
                print(path.name, path.stat().st_size)
        return 0
    if args.part:
        found = part_problems(args.part)
        for line in found:
            print(line)
        print('done', args.part)
        return 1 if found else 0
    found = side_by_side()
    for line in found[:30]:
        print(line)
    print('T643 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
