#!/usr/bin/env python3
"""T257: the Return key of the fixture list: `1B55:4119(club)` and `40DF(club, week)`: the listing they are run from, the rule the finding states (`model.py`) and the routine's own machine code run by Unicorn (`oracle.py`) on crafted game states.

    python3 runs/T257/check.py --check       the listing (digests of the routines, the decisive instructions, the two callers), the rule against the machine code on the named scenarios,
                                             on the committed record and on seeded random states
    python3 runs/T257/check.py --record      write return-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code), as rule 14 allows (the loader is T256's).
"""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't257_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'return-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('1B55', '4119'): ('seg_1B55_07.asm', '9843505099081ea4fccfc9c22ffb3546c0e559806ebf3e536f0ced471fe3ea5d', 108),     # the Return key of the fixture list
    ('1B55', '40DF'): ('seg_1B55_07.asm', 'e01d93cd0638c4ee347c6ffcc2100589b05f8d5446ed2d86eec9b584877fa7f9', 24),      # the club has no game in the week
    ('26C9', '0E1F'): ('seg_26C9_02.asm', 'b2193e0f7b945046a756e3ed43c4b9863208c0f99e08eefd5e10ee778f69a431', 45),      # the byte and the bit of an element of a set
    ('26C9', '0D94'): ('seg_26C9_02.asm', 'b9ff80d7ce7b79f256fac5f095fc9aeddeb3b6232f38bd8f47fa562612a31608', 10),      # an empty set
    ('26C9', '0DAA'): ('seg_26C9_02.asm', 'ca897507c901ae3a9686ba9b55cea235fb1aa49477deb9e43473b1fffaf58a3b', 21),      # an element added to a set
}
CITED = [   # (file, address, the listing's text): the sites the finding's rule rests on
    ('seg_1B55_07.asm', '40DF', 'enter 2, 0'),
    ('seg_1B55_07.asm', '40E3', 'cmp word ptr [bp + 6], 0x3a'),
    ('seg_1B55_07.asm', '40E7', 'je 0x410d'),
    ('seg_1B55_07.asm', '40F4', 'imul ax, word ptr [bp + 8], 0xae'),
    ('seg_1B55_07.asm', '4101', 'cmp byte ptr es:[di - 0xb0], 0'),
    ('seg_1B55_07.asm', '4107', 'je 0x410d'),
    ('seg_1B55_07.asm', '4109', 'mov al, 0'),
    ('seg_1B55_07.asm', '410D', 'mov al, 1'),
    ('seg_1B55_07.asm', '4116', 'retf 4'),
    ('seg_1B55_07.asm', '4119', 'enter 0x46, 0'),
    ('seg_1B55_07.asm', '411D', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_07.asm', '4121', 'mov word ptr [bp - 6], di'),
    ('seg_1B55_07.asm', '412A', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_07.asm', '412D', 'xor ah, ah'),
    ('seg_1B55_07.asm', '412F', 'inc ax'),
    ('seg_1B55_07.asm', '4132', 'call 0x40df'),
    ('seg_1B55_07.asm', '4135', 'or al, al'),
    ('seg_1B55_07.asm', '4137', 'je 0x413c'),
    ('seg_1B55_07.asm', '4139', 'jmp 0x4216'),
    ('seg_1B55_07.asm', '413C', 'les di, ptr [bp - 6]'),
    ('seg_1B55_07.asm', '413F', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_07.asm', '4144', 'inc ax'),
    ('seg_1B55_07.asm', '414D', 'imul ax, word ptr [bp + 6], 0xae'),
    ('seg_1B55_07.asm', '415A', 'mov al, byte ptr es:[di - 0xb0]'),
    ('seg_1B55_07.asm', '4164', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_07.asm', '416C', 'call far 26C9:0E1F'),
    ('seg_1B55_07.asm', '4178', 'push 0'),
    ('seg_1B55_07.asm', '417A', 'call far 26C9:0D94'),
    ('seg_1B55_07.asm', '417F', 'mov al, byte ptr [0xdcba]'),
    ('seg_1B55_07.asm', '4183', 'call far 26C9:0DAA'),
    ('seg_1B55_07.asm', '4188', 'mov al, byte ptr [0xdcbb]'),
    ('seg_1B55_07.asm', '418B', 'push ax'),
    ('seg_1B55_07.asm', '4191', 'pop di'),
    ('seg_1B55_07.asm', '4195', 'add di, dx'),
    ('seg_1B55_07.asm', '4197', 'test byte ptr es:[di], al'),
    ('seg_1B55_07.asm', '419A', 'jne 0x41d4'),
    ('seg_1B55_07.asm', '419C', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_07.asm', '41A4', 'call far 26C9:0E1F'),
    ('seg_1B55_07.asm', '41B2', 'call far 26C9:0D94'),
    ('seg_1B55_07.asm', '41B7', 'mov al, byte ptr [0xdcba]'),
    ('seg_1B55_07.asm', '41C0', 'mov al, byte ptr [0xdcbb]'),
    ('seg_1B55_07.asm', '41CF', 'test byte ptr es:[di], al'),
    ('seg_1B55_07.asm', '41D2', 'je 0x41d6'),
    ('seg_1B55_07.asm', '41D6', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_1B55_07.asm', '41E0', 'cmp byte ptr es:[di - 4], 0'),
    ('seg_1B55_07.asm', '41E7', 'jne 0x41ea'),
    ('seg_1B55_07.asm', '41E9', 'inc ax'),
    ('seg_1B55_07.asm', '41F6', 'mov byte ptr es:[di - 4], dl'),
    ('seg_1B55_07.asm', '41FA', 'imul ax, word ptr [bp - 2], 0x3e'),
    ('seg_1B55_07.asm', '4208', 'cmp byte ptr es:[di + 0x3a], 0'),
    ('seg_1B55_07.asm', '420F', 'jne 0x4212'),
    ('seg_1B55_07.asm', '4211', 'inc ax'),
    ('seg_1B55_07.asm', '4212', 'mov byte ptr es:[di + 0x3a], al'),
    ('seg_1B55_07.asm', '4217', 'retf 2'),
    ('seg_1B55_07.asm', '44A2', 'mov al, byte ptr [0xde88]'),       # 42D7: the key of the screen
    ('seg_1B55_07.asm', '44A5', 'cmp al, 2'),
    ('seg_1B55_07.asm', '44AC', 'mov al, byte ptr [di - 0x2b05]'),   # the row's club (the list DS:D4FB)
    ('seg_1B55_07.asm', '44B4', 'call 0x4119'),
    ('seg_0006_01.asm', '09F0', 'cmp byte ptr [bp + 6], 2'),         # the club browser of the kind 2 (the club's fixture list)
    ('seg_0006_01.asm', '09F9', 'call far 1B55:4119'),
    ('seg_0006_03.asm', '1E2D', 'inc ax'),                          # the main menu's item 11: the fixtures of the week byte + 1
    ('seg_0006_03.asm', '1E2F', 'call far 1B55:42D7'),
]
# a state is built by `state()`: the week, the calendar entries, the flags set, the human clubs
CLAIMS = [  # (name, the state's arguments, the club, the clubs whose flag is set after: sorted)
    ('a game between two computer clubs: both flags are set', dict(week=5, calendar={(10, 6): (1, 20, 0)}), 10, [10, 20]),
    ('the opponent can be the one pressed on (its own entry need not exist)', dict(week=5, calendar={(10, 6): (1, 20, 0)}), 20, []),
    ('a flag set goes out again', dict(week=5, calendar={(10, 6): (1, 20, 0)}, flags=[10, 20]), 10, []),
    ('the flags are toggled one by one: a club set and its opponent not', dict(week=5, calendar={(10, 6): (1, 20, 0)}, flags=[10]), 10, [20]),
    ('any non-zero flag counts as set and becomes 0', dict(week=5, calendar={(10, 6): (1, 20, 0)}, flags=[10], values={10: 7}), 10, [20]),
    ('a club of the first human: nothing', dict(week=5, calendar={(10, 6): (1, 20, 0)}, humans=(10, 3)), 10, []),
    ('a club of the second human: nothing', dict(week=5, calendar={(10, 6): (1, 20, 0)}, humans=(3, 10)), 10, []),
    ('the opponent of the first human: nothing', dict(week=5, calendar={(10, 6): (1, 20, 0)}, humans=(20, 3)), 10, []),
    ('the opponent of the second human: nothing', dict(week=5, calendar={(10, 6): (1, 20, 0)}, humans=(3, 20)), 10, []),
    ('a club with no game in the week (opponent byte 0): nothing', dict(week=5, calendar={(10, 6): (1, 0, 0)}), 10, []),
    ('the game of another week does not count', dict(week=5, calendar={(10, 5): (1, 20, 0), (10, 7): (1, 20, 0)}), 10, []),
    ('the week is the game record\'s byte 0 plus 1', dict(week=6, calendar={(10, 6): (1, 20, 0), (10, 7): (1, 30, 0)}), 10, [10, 30]),
    ('the calendar entry\'s other bytes do not matter (a played game, a cup tie)', dict(week=5, calendar={(10, 6): (0xFF, 20, 0xFF)}), 10, [10, 20]),
    ('game week 57 (byte 0x39): nothing, 40DF returns 1 for the week 0x3A', dict(week=0x39, calendar={(10, 0x3A): (1, 20, 0)}), 10, []),
    ('game week 56 (byte 0x38): the last week with a toggle', dict(week=0x38, calendar={(10, 0x39): (1, 20, 0)}), 10, [10, 20]),
    ('the first game week (byte 0)', dict(week=0, calendar={(10, 1): (1, 20, 0)}), 10, [10, 20]),
    ('a club against itself: the flag is toggled twice', dict(week=5, calendar={(10, 6): (1, 10, 0)}), 10, []),
    ('the last club and the first', dict(week=5, calendar={(176, 6): (1, 1, 0)}), 176, [1, 176]),
    ('no human (both bytes 0): the elements 0 only', dict(week=5, calendar={(10, 6): (1, 20, 0)}, humans=(0, 0)), 10, [10, 20]),
    ('a human with the same club twice', dict(week=5, calendar={(10, 6): (1, 20, 0)}, humans=(10, 10)), 10, []),
]
FUZZ = [(1, 700), (2, 700), (3, 700)]       # (seed, cases) of the random states


def state(week, calendar=None, flags=(), humans=(3, 4), values=None):
    f = [0] * 177
    for c in flags:
        f[c] = 1
    for c, v in (values or {}).items():
        f[c] = v
    return {'week': week, 'calendar': calendar or {}, 'flags': f, 'humans': humans}


def random_state(rng):
    week = rng.choice([0, 1, 2, 5, 20, 36, 37, 50, 51, 55, 56, 57, rng.randrange(0, 58)])
    calendar = {}
    for _ in range(rng.randrange(0, 12)):
        calendar[(rng.randrange(1, 177), rng.randrange(1, 59))] = (rng.randrange(0, 256), rng.choice([0, rng.randrange(0, 177)]), rng.randrange(0, 256))
    club = rng.randrange(1, 177)
    if rng.random() < 0.8:
        calendar[(club, week + 1)] = (rng.randrange(0, 256), rng.choice([0, rng.randrange(1, 177), club]), rng.randrange(0, 256))
    flags = {rng.randrange(1, 177): rng.choice([1, 1, 2, 0x80, 0xFF]) for _ in range(rng.randrange(0, 20))}
    for c in (club, calendar.get((club, week + 1), (0, 0, 0))[1]):       # the pressed club and its opponent are often flagged already
        if c and rng.random() < 0.5:
            flags[c] = rng.choice([1, 2, 0x80, 0xFF])
    humans = (rng.choice([0, club, rng.randrange(0, 177)]), rng.choice([0, calendar.get((club, week + 1), (0, 0, 0))[1], rng.randrange(0, 177)]))
    if rng.random() < 0.5:
        humans = (rng.randrange(0, 177), rng.randrange(0, 177))
    return dict(state(week, calendar, humans=humans, values=flags)), club


def read_listing(name):
    return (CODE / name).read_text()


def routine_lines(text, address):
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if line.startswith('; ---- routine')]
    for k, i in enumerate(heads):
        if re.match(rf'; ---- routine \w+:{address}\b', lines[i]):
            end = heads[k + 1] if k + 1 < len(heads) else len(lines)
            return [line for line in lines[i + 1:end] if line.strip()]
    return None


def listing_problems(pins=None, cited=None, read=read_listing):
    """The listing's problems: a routine whose lines changed, a cited instruction whose text changed."""
    problems = []
    for (seg, address), (name, sha, count) in (PINS if pins is None else pins).items():
        body = routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
        elif len(body) != count or hashlib.sha256('\n'.join(body).encode()).hexdigest() != sha:
            problems.append(f'{seg}:{address} in {name} changed')
    for name, address, text in (CITED if cited is None else cited):
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip()
                 for line in read(name).splitlines() if line.startswith(address + '  ')]
        if found != [text]:
            problems.append(f'{name} {address}: {found} is not {text!r}')
    return problems


FIXTURE = []


def machine(st, club):
    if not FIXTURE:
        FIXTURE.append(ORACLE.Fixture())
    r = FIXTURE[0].press_return(st, club)
    if 'error' in r:
        return r['error']
    if not r['calendar_unchanged'] or r['game'] != bytes([st['week']]) + bytes(15):
        return 'the calendar or the game record changed'
    return r['flags']


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on the cases (state, club)."""
    if cases is None:
        cases = [(state(**args), club) for name, args, club, after in CLAIMS]
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_state(rng) for _ in range(count)]
    problems = []
    for st, club in cases:
        want = machine(st, club)
        try:
            got = model.press_return(st, club)
        except (IndexError, KeyError, TypeError) as e:
            problems.append(f'club {club}, week {st["week"]}: the rule fails with {e!r}')
            continue
        if want != got:
            diff = [c for c in range(1, 177) if (want[c] if isinstance(want, list) else None) != got[c]] if isinstance(want, list) else want
            problems.append(f'club {club}, week {st["week"]}: the routine and the rule differ at {diff}')
    return problems


def claim_problems(claims=None, model=MODEL):
    problems = []
    for name, args, club, after in (CLAIMS if claims is None else claims):
        st = state(**args)
        for who, flags in (('machine code', machine(st, club)), ('rule', model.press_return(st, club))):
            got = flags if isinstance(flags, str) else [c for c in range(1, 177) if flags[c]]
            if got != after:
                problems.append(f'{name}: {who} leaves {got}, the claim {after}')
    return problems


def build_record():
    rows = []
    for name, args, club, after in CLAIMS:
        st = state(**args)
        flags = machine(st, club)
        rows.append({'claim': name, 'week_byte': args['week'], 'club': club, 'humans': list(args.get('humans', (3, 4))),
                     'calendar': {f'{c}:{w}': list(e) for (c, w), e in sorted(args.get('calendar', {}).items())},
                     'flags_before': sorted(set(args.get('flags', ())) | set(args.get('values', {}))),
                     'flags_after': [c for c in range(1, 177) if flags[c]]})
    return {'task': 'T257', 'what': 'the clubs whose byte +0x3A is not 0 after 1B55:4119(club), run as machine code from the listing bytes', 'cases': rows}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = build_record()
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old}, the routine gives {new}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the claims differ in number')
    return problems


def check():
    problems = listing_problems() + claim_problems() + comparison_problems() + record_problems()
    for p in problems:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T257 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CLAIMS)} claims, '
          f'{sum(c for _, c in FUZZ)} random states, {len(json.loads(RECORD.read_text())["cases"])} recorded cases')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    args = ap.parse_args()
    if args.record:
        if RECORD.exists():
            print(f'{RECORD.name} exists: records are never overwritten (rule 13)')
            return 1
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
