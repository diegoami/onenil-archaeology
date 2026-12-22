#!/usr/bin/env python3
"""T541 (F536): the watched match's shooter and the over-confidence branch of `0AB9:1AE2`.

    python3 runs/T541/check.py --check     listing digests and cited instructions, the model against the machine code,
                                           the writers of DS:D09F, the zero-weight claim, the record recomputed
    python3 runs/T541/check.py --record    write watched-r0001.json (append-only; the census needs the private cache)
"""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'watched-r0001.json'


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('t541_oracle', HERE / 'oracle.py')
MODEL = _load('t541_model', HERE / 'model.py')

PINS = {  # routine: (listing file, sha256 of the routine's listing lines, number of lines)
    '0AB9:3155': ('seg_0AB9_05.asm', '76584d88d58bd49c93e5ba6c0fe3000fff2ab723346e656332ff6b1248f40c7d', 112),
    '0AB9:86E9': ('seg_0AB9_14.asm', 'cc9b98bcb0f586427630aa9256fb0a607f53b421015536b354443389363587c4', 188),
    '0AB9:1AE2': ('seg_0AB9_03.asm', 'd7ade746011b1025a06ddda16bcbefb79163b87e60fee3e6762ad64eabc4ce1c', 96),
    '0AB9:1BD6': ('seg_0AB9_03.asm', 'eda2f5416073426d9130b6c8a665ff2f77fcbe963b3f5ac3dfe551017e370581', 41),
    '1B55:0E7A': ('seg_1B55_02.asm', '905bb0a79d118ff1fa1306a20b71facdd5e1d72abc67ee09ba3f9ddf5548af18', 21),
}
CITED = [
    ('seg_0AB9_05.asm', '31C8', 'mov ax, word ptr [di + 0xa3a]'),
    ('seg_0AB9_05.asm', '31CF', 'mov word ptr es:[di + 0xa], ax'),
    ('seg_0AB9_05.asm', '3203', 'cmp ax, 4'),
    ('seg_0AB9_05.asm', '3235', 'add byte ptr es:[di + 0xa], 3'),
    ('seg_0AB9_14.asm', '8816', 'call far 1B55:0E7A'),
    ('seg_0AB9_14.asm', '881D', 'jne 0x886d'),
    ('seg_0AB9_14.asm', '8832', 'cmp byte ptr es:[di - 7], 0'),
    ('seg_0AB9_14.asm', '8837', 'jne 0x886d'),
    ('seg_0AB9_14.asm', '8845', 'call far 1B55:0E7A'),
    ('seg_0AB9_14.asm', '884C', 'jne 0x8869'),
    ('seg_0AB9_14.asm', '8860', 'call far 1B55:0E7A'),
    ('seg_0AB9_14.asm', '8867', 'je 0x886d'),
    ('seg_0AB9_14.asm', '8877', 'mov byte ptr [di - 0x2e32], dl'),
    ('seg_0AB9_03.asm', '1AFA', 'cmp byte ptr es:[di + 6], 0x20'),
    ('seg_0AB9_03.asm', '1B2D', 'cmp byte ptr [di - 0x2e32], 0'),
    ('seg_0AB9_03.asm', '1B34', 'add word ptr [bp - 4], 0x20'),
    ('seg_0AB9_03.asm', '1B3C', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_05.asm', '2D2C', 'call 0x1bd6'),
    ('seg_0AB9_05.asm', '2D33', 'push 4'),
    ('seg_0AB9_05.asm', '2D4B', 'mov byte ptr [0xd1c9], al'),
]
# the direct writes of DS:D09F (F536 step 1)
WRITERS = ['189A', '18C8', '2640', '4759', '4788', '4E7D', '4E98', '4FE3', '57EA', '6E1D', '6F78', '7D99', '7E65',
           '7EB6', '7EE8', 'DCF8', 'DEEA']
# routines on the shot's path that do not ask whether a club is human
NO_HUMAN_TEST = ['2CCD', '54E2', '53D7', '3D66', '4BE5', '1AE2', '1BD6', '9F6E']
BOUND = 103       # an opposing bound DS:D12A: a squad whose first eleven average 2,244 in p8[4]
PLAYERS = [  # the two centre forwards of the question: second code, p8[4], energy, record bonus +0x12 (numbers 17, 19)
    {'name': 'second 14', 'second': 14, 'p84': 176, 'energy': 30, 'bonus': 55},
    {'name': 'second 5', 'second': 5, 'p84': 203, 'energy': 31, 'bonus': 73},
]
CONFIDENCE = [1, 10, 20, 31, 32]
NUMBERS = [2, 3, 6, 7, 10, 14, 15, 17, 18, 19, 20, 21, 22]


def data():
    t256 = ORACLE.t256
    return t256.data_bytes(0x957D, 0x957D + 22 * 32), t256.data_bytes(0x9FB, 0x9FB + 24)


def listing_lines(name, routine):
    lines, on = [], False
    for line in (CODE / name).read_text().splitlines():
        if line.startswith('; ---- routine '):
            on = line.startswith(f'; ---- routine {routine} ')
        if on:
            lines.append(line)
    return lines


def listing_problems():
    out = []
    for routine, (name, digest, count) in PINS.items():
        lines = listing_lines(name, routine)
        if len(lines) != count or hashlib.sha256('\n'.join(lines).encode()).hexdigest() != digest:
            out.append(f'{routine}: the listing changed')
    for name, address, text in CITED:
        found = [l for l in (CODE / name).read_text().splitlines() if l.startswith(address + '  ')]
        if len(found) != 1 or not found[0].endswith(text):
            out.append(f'{name} {address}: not `{text}`')
    writers = []
    for path in sorted(CODE.glob('seg_*.asm')):
        for line in path.read_text().splitlines():
            if re.search(r'  (mov|inc|dec|add|sub|xchg) +(byte ptr |word ptr )?\[0xd09f\]', line):
                writers.append(line[:4])
    if writers != WRITERS:
        out.append(f'the writers of D09F: {writers}')
    for routine in NO_HUMAN_TEST:
        for path in sorted(CODE.glob('seg_0AB9_*.asm')):
            for line in listing_lines(path.name, f'0AB9:{routine}'):
                if re.search(r'1B55:0E7A|0xdcb[ab]\]', line):
                    out.append(f'{routine} asks about the human club at {line[:4]}')
    return out


def comparison_problems(model=MODEL, seed=541, states=300):
    out = []
    tables, flags = data()
    machine = ORACLE.Rating()
    rng = random.Random(seed)
    for i in range(states):
        number = rng.choice(range(22))
        record = {'index': rng.choice([1, 11, 12, 22]), 'bonus': rng.randrange(100), 'halved': rng.choice([0, 0, 1])}
        player = {'position': rng.randrange(14), 'second': rng.randrange(1, 17), 'rating': rng.randrange(256),
                  'confidence': rng.choice([1, 20, 31, 32, 32, 33]), 'energy': rng.randrange(40)}
        flag, d29, stale = rng.randrange(2), rng.randrange(2), rng.randrange(65536)
        got = machine.rating(number, player, record, d1ce=flag, d29=d29, stale=stale)
        want = model.rating(tables, flags, number, position=player['position'], second=player['second'],
                            p84=player['rating'], confidence=player['confidence'], energy=player['energy'],
                            index=record['index'], bonus=record['bonus'], halved=record['halved'], flag=flag, d29=d29,
                            stale=stale)
        if got != want:
            out.append(f'rating, state {i}: {got} != {want}')
    player = {'position': 12, 'second': 14, 'rating': 176, 'confidence': 31, 'energy': 30}
    value = machine.rating(18, player, {'index': 10}, d1ce=1)
    for bound in (1, 30, value, value + 1, BOUND):
        won = sum(machine.beats(18, player, {'index': 10}, d1ce=1, bound=bound, draw=draw) for draw in range(bound))
        if won != model.passes(value, bound):
            out.append(f'1BD6, bound {bound}: {won}')
    for bound, chance in ((10, {0: 0.25, 5: 0.625, 10: 1.0, 20: 1.0}),):
        for value, want in chance.items():
            if abs(model.goal_mark(value, bound) - want) > 1e-9:
                out.append(f'goal mark, rating {value} of {bound}')
    for this in (0, 1):
        for other in (0, 1):
            for level in (0, 1, 5):
                for side in (0, 1):
                    clubs = (7, 9)
                    mine, theirs = clubs[side], clubs[1 - side]
                    humans = (mine if this else 0xF0, theirs if other else 0xF1)
                    got = ORACLE.set_up_flag(side, clubs, humans, {mine: level, theirs: 3})
                    if got != model.d1ce(this, level, other):
                        out.append(f'D1CE, human {this} other {other} level {level} side {side}: {got}')
    table = ORACLE.t256.data_bytes(0xA3A, 0xA3A + 28)
    for i in range(states // 3):
        sides = [sorted(rng.choice(range(14)) for _ in range(11)) if i % 2 else [rng.choice([3, 10, 12, 13])
                 for _ in range(11)] for _ in range(2)]
        got = ORACLE.formation_offsets(sides)
        want = [model.formation_offsets(table, positions) for positions in sides]
        if got != want:
            out.append(f'3155, state {i}: {got} != {want}')
    for i in range(states // 3):                     # tables of its own: the offsets of 4 and 127/128 the game's lacks
        other = bytes(rng.choice([0, 3, 4, 5, 127, 128, 251, 252, 253]) for _ in range(28))
        sides = [[rng.choice([1, 2, 3]) for _ in range(11)] for _ in range(2)]
        got = ORACLE.formation_offsets(sides, other)
        want = [model.formation_offsets(other, positions) for positions in sides]
        if got != want:
            out.append(f'3155, table {i}: {got} != {want}')
    club = [0, 2, 2, 3, 4, 5, 6, 10, 11, 12, 13]     # the shipped save's club 130
    if model.formation_offsets(table, club)[9:] != [(0, -21), (0, -18)]:
        out.append('3155: the two forwards of club 130')
    zero = [(p, s, k) for p in range(14) for s in range(1, 17) for k in range(22) if model.weight(tables, p, s, k) == 0]
    if zero:
        out.append(f'zero weights: {zero[:5]}')
    return out


def rating_table(model=MODEL):
    tables, flags = data()
    out = []
    for p in PLAYERS:
        for confidence in CONFIDENCE:
            row = {}
            for number in NUMBERS:
                row[str(number)] = model.rating(tables, flags, number, position=12, second=p['second'], p84=p['p84'],
                                                confidence=confidence, energy=p['energy'], index=10, bonus=p['bonus'],
                                                halved=0, flag=1, d29=1, stale=0)
            out.append({'player': p['name'], 'confidence': confidence, 'ratings': row,
                        'goal_mark': {k: round(model.goal_mark(row[k], BOUND), 3) for k in ('18', '20')}})
    return out


def f40_shots():
    """The shots, headers and goals of F40's watched match: [minute, code, club, player]."""
    actions = []
    for path in sorted((ROOT / 'runs/T40').glob('chunk-*.json')):
        actions += json.loads(path.read_text())['payload']['actions']
    return [[a['minute'], a['code'], a['club'], a['player']] for a in actions if a['code'] in (17, 18, 20, 38)]


def census():
    """Confidence 32 in the first eleven over the distinct save and week images of the private cache, and F40's positions."""
    files = sorted((ROOT / '.cache/T501').glob('*.sav')) + sorted((ROOT / '.cache/oracle').glob('**/*.1-0'))
    files.append(ROOT / '.cache/One-Nil96/SAVE1.1-0')
    seen, images = set(), []
    for path in files:
        raw = path.read_bytes()
        if len(raw) < 144600:
            continue
        digest = hashlib.sha256(raw[3:144575]).hexdigest()
        if digest not in seen:
            seen.add(digest)
            images.append(raw)
    counts = {'human': {}, 'computer': {}}
    for raw in images:
        humans = {raw[144577], raw[144578]} - {0}
        for club in range(1, 177):
            side = counts['human' if club in humans else 'computer']
            for player in struct.unpack_from('<20H', raw, 90186 + 62 * (club - 1))[:11]:
                if player:
                    cell = side.setdefault(str(raw[3 + 8 * player + 7]), [0, 0])
                    cell[0] += 1
                    cell[1] += raw[31371 + 15 * player + 6] >= 32
    shipped = (ROOT / '.cache/One-Nil96/SAVE1.1-0').read_bytes()
    positions = {str(p): shipped[3 + 8 * p + 7] for _, _, _, p in f40_shots()}
    for p in (2590, 2671):
        positions[str(p)] = shipped[3 + 8 * p + 7]
    return {'images': len(images), 'first_eleven_players_and_at_32_by_first_position': counts,
            'f40_positions': positions}


def build():
    return {'schema': 't541-watched/1', 'edition': '96', 'bound': BOUND, 'players': PLAYERS,
            'ratings': rating_table(), 'f40_shots': f40_shots(), 'census': census()}


def record_problems(record=None):
    record = record if record is not None else json.loads(RECORD.read_text())
    out = []
    if record['ratings'] != rating_table():
        out.append('the rating table differs')
    if record['f40_shots'] != f40_shots():
        out.append('the F40 shots differ')
    census_ = record['census']
    positions = census_['f40_positions']
    forwards = {str(p) for p, q in positions.items() if q == 12}
    if not {'2590', '2676'} <= forwards:
        out.append('F40: the two centre forwards')
    if any(a[3] == 2590 for a in record['f40_shots']):
        out.append('F40: the human centre forward has an event')
    if sum(a[3] == 2676 for a in record['f40_shots']) != 3:
        out.append("F40: the computer centre forward's events")
    for side in census_['first_eleven_players_and_at_32_by_first_position'].values():
        if any(not 0 <= n32 <= n for n, n32 in side.values()):
            out.append('the census counts')
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    if args.record:
        with open(RECORD, 'x') as out:
            json.dump(build(), out, separators=(',', ':'))
            out.write('\n')
        return 0
    problems = listing_problems() + comparison_problems() + record_problems()
    for problem in problems:
        print(problem)
    print('F536 check:', 'FAILED' if problems else 'ok')
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
