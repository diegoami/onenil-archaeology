#!/usr/bin/env python3
"""T327: the forced sale `1B55:378A(m)` and its worker `1B55:3714`: the listing they are run from, the rule the finding states (`model.py`) and the routines' own machine code run by Unicorn (`sale_oracle.py`) with the screen layer stubbed.

    python3 runs/T327/check.py --check       the listing (digests of the routines, every instruction of 378A and 3714, the caller's loop), the rule against the machine code on the named cases and on seeded random states, the records
    python3 runs/T327/check.py --record      write forced-sale-r0002.json (append-only: refuses to overwrite)

`runs/T327/reach.py` holds the run of the original (the shipped save's first weeks); its record `reach-r0001.json` is validated here, and repeated byte for byte when the originals are under `.cache`.
Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code), as rule 14 allows (the loader is T256's).
"""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't327_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('sale_oracle')
MODEL = _load('model')
RECORD = HERE / 'forced-sale-r0002.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('1B55', '378A'): ('seg_1B55_06.asm', '08482d26d2d295221594de405466998a25d8d44ba64ffb5b5c4db6cfa09e3972', 81),
    ('1B55', '3714'): ('seg_1B55_06.asm', '0e8387f53ff8016307c3d7b452bc7602e24c0b384ee8024336643be88bb39a15', 42),
    ('1B55', '36B5'): ('seg_1B55_06.asm', '78de24bef83c6b136f021b6025ec2de98d0d67201264f0dbdcc64148c7d8250a', 48),
    ('1B55', '3673'): ('seg_1B55_06.asm', 'bff759c62645d8ce0292453b1fab66edb90feeef11b652bb0da27307e7b14df9', 20),
    ('1B55', '364E'): ('seg_1B55_06.asm', '136bf15988f9ed1ba13f7178d742eebc74b09b817aae2f87ad83516cee30958b', 14),
}
CITED = [   # (file, address, the listing's text): every instruction of 378A and 3714, and the caller's loop 4E39-4E57
    ('seg_1B55_06.asm', '378A', 'enter 0xc2, 0'),
    ('seg_1B55_06.asm', '378E', 'xor ax, ax'),
    ('seg_1B55_06.asm', '3790', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_06.asm', '3793', 'mov di, word ptr [bp + 6]'),
    ('seg_1B55_06.asm', '3796', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_1B55_06.asm', '379A', 'xor ah, ah'),
    ('seg_1B55_06.asm', '379C', 'imul ax, ax, 0x3e'),
    ('seg_1B55_06.asm', '379F', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_06.asm', '37A3', 'add di, ax'),
    ('seg_1B55_06.asm', '37A5', 'add di, 0xffc2'),
    ('seg_1B55_06.asm', '37A9', 'push es'),
    ('seg_1B55_06.asm', '37AA', 'push di'),
    ('seg_1B55_06.asm', '37AB', 'push bp'),
    ('seg_1B55_06.asm', '37AC', 'call 0x3714'),
    ('seg_1B55_06.asm', '37AF', 'imul ax, word ptr [bp + 6], 0x28'),
    ('seg_1B55_06.asm', '37B3', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_06.asm', '37B7', 'add di, ax'),
    ('seg_1B55_06.asm', '37B9', 'add di, 0x30'),
    ('seg_1B55_06.asm', '37BD', 'push es'),
    ('seg_1B55_06.asm', '37BE', 'push di'),
    ('seg_1B55_06.asm', '37BF', 'push bp'),
    ('seg_1B55_06.asm', '37C0', 'call 0x3714'),
    ('seg_1B55_06.asm', '37C3', 'cmp word ptr [bp - 2], 0'),
    ('seg_1B55_06.asm', '37C7', 'jne 0x37cc'),
    ('seg_1B55_06.asm', '37C9', 'jmp 0x384b'),
    ('seg_1B55_06.asm', '37CC', 'les di, ptr [0xdd58]'),
    ('seg_1B55_06.asm', '37D0', 'add di, 0xf00'),
    ('seg_1B55_06.asm', '37D4', 'push es'),
    ('seg_1B55_06.asm', '37D5', 'push di'),
    ('seg_1B55_06.asm', '37D6', 'lea di, [bp - 0xa2]'),
    ('seg_1B55_06.asm', '37DA', 'push ss'),
    ('seg_1B55_06.asm', '37DB', 'push di'),
    ('seg_1B55_06.asm', '37DC', 'push 0xa0'),
    ('seg_1B55_06.asm', '37DF', 'call far 24BC:01C2'),
    ('seg_1B55_06.asm', '37E4', 'mov di, 0x2e6a'),
    ('seg_1B55_06.asm', '37E7', 'push ds'),
    ('seg_1B55_06.asm', '37E8', 'push di'),
    ('seg_1B55_06.asm', '37E9', 'mov di, 0xdd5c'),
    ('seg_1B55_06.asm', '37EC', 'push ds'),
    ('seg_1B55_06.asm', '37ED', 'push di'),
    ('seg_1B55_06.asm', '37EE', 'call far 232A:052F'),
    ('seg_1B55_06.asm', '37F3', 'mov di, word ptr [bp + 6]'),
    ('seg_1B55_06.asm', '37F6', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_1B55_06.asm', '37FA', 'xor ah, ah'),
    ('seg_1B55_06.asm', '37FC', 'push ax'),
    ('seg_1B55_06.asm', '37FD', 'push 0x19'),
    ('seg_1B55_06.asm', '37FF', 'push 1'),
    ('seg_1B55_06.asm', '3801', 'push cs'),
    ('seg_1B55_06.asm', '3802', 'call 0xee3'),
    ('seg_1B55_06.asm', '3805', 'les di, ptr [0xdd5c]'),
    ('seg_1B55_06.asm', '3809', 'add di, 0xf00'),
    ('seg_1B55_06.asm', '380D', 'push es'),
    ('seg_1B55_06.asm', '380E', 'push di'),
    ('seg_1B55_06.asm', '380F', 'les di, ptr [0xdd58]'),
    ('seg_1B55_06.asm', '3813', 'add di, 0xf00'),
    ('seg_1B55_06.asm', '3817', 'push es'),
    ('seg_1B55_06.asm', '3818', 'push di'),
    ('seg_1B55_06.asm', '3819', 'push 0xa0'),
    ('seg_1B55_06.asm', '381C', 'call far 24BC:01C2'),
    ('seg_1B55_06.asm', '3821', 'lea di, [bp - 0xc2]'),
    ('seg_1B55_06.asm', '3825', 'push ss'),
    ('seg_1B55_06.asm', '3826', 'push di'),
    ('seg_1B55_06.asm', '3827', 'push 2'),
    ('seg_1B55_06.asm', '3829', 'call far 26C9:0D94'),
    ('seg_1B55_06.asm', '382E', 'call far 232A:0795'),
    ('seg_1B55_06.asm', '3833', 'lea di, [bp - 0xa2]'),
    ('seg_1B55_06.asm', '3837', 'push ss'),
    ('seg_1B55_06.asm', '3838', 'push di'),
    ('seg_1B55_06.asm', '3839', 'les di, ptr [0xdd58]'),
    ('seg_1B55_06.asm', '383D', 'add di, 0xf00'),
    ('seg_1B55_06.asm', '3841', 'push es'),
    ('seg_1B55_06.asm', '3842', 'push di'),
    ('seg_1B55_06.asm', '3843', 'push 0xa0'),
    ('seg_1B55_06.asm', '3846', 'call far 24BC:01C2'),
    ('seg_1B55_06.asm', '384B', 'leave'),
    ('seg_1B55_06.asm', '384C', 'retf 2'),
    ('seg_1B55_06.asm', '3714', 'enter 6, 0'),
    ('seg_1B55_06.asm', '3718', 'mov word ptr [bp - 2], 1'),
    ('seg_1B55_06.asm', '371D', 'jmp 0x3722'),
    ('seg_1B55_06.asm', '371F', 'inc word ptr [bp - 2]'),
    ('seg_1B55_06.asm', '3722', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_06.asm', '3725', 'shl ax, 1'),
    ('seg_1B55_06.asm', '3727', 'les di, ptr [bp + 6]'),
    ('seg_1B55_06.asm', '372A', 'add di, ax'),
    ('seg_1B55_06.asm', '372C', 'cmp word ptr es:[di - 2], 0'),
    ('seg_1B55_06.asm', '3731', 'je 0x3780'),
    ('seg_1B55_06.asm', '3733', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_06.asm', '3736', 'shl ax, 1'),
    ('seg_1B55_06.asm', '3738', 'les di, ptr [bp + 6]'),
    ('seg_1B55_06.asm', '373B', 'add di, ax'),
    ('seg_1B55_06.asm', '373D', 'mov ax, word ptr es:[di - 2]'),
    ('seg_1B55_06.asm', '3741', 'shl ax, 3'),
    ('seg_1B55_06.asm', '3744', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_06.asm', '3748', 'add di, ax'),
    ('seg_1B55_06.asm', '374A', 'cmp byte ptr es:[di + 1], 0x11'),
    ('seg_1B55_06.asm', '374F', 'jbe 0x3780'),
    ('seg_1B55_06.asm', '3751', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_06.asm', '3754', 'shl ax, 1'),
    ('seg_1B55_06.asm', '3756', 'les di, ptr [bp + 6]'),
    ('seg_1B55_06.asm', '3759', 'add di, ax'),
    ('seg_1B55_06.asm', '375B', 'imul ax, word ptr es:[di - 2], 0xf'),
    ('seg_1B55_06.asm', '3760', 'les di, ptr [0xd7be]'),
    ('seg_1B55_06.asm', '3764', 'add di, ax'),
    ('seg_1B55_06.asm', '3766', 'cmp byte ptr es:[di + 0xc], 0'),
    ('seg_1B55_06.asm', '376B', 'jbe 0x3780'),
    ('seg_1B55_06.asm', '376D', 'cmp byte ptr es:[di + 0xd], 2'),
    ('seg_1B55_06.asm', '3772', 'je 0x3780'),
    ('seg_1B55_06.asm', '3774', 'mov byte ptr es:[di + 0xd], 2'),
    ('seg_1B55_06.asm', '3779', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_06.asm', '377C', 'inc word ptr ss:[di - 2]'),
    ('seg_1B55_06.asm', '3780', 'cmp word ptr [bp - 2], 0x14'),
    ('seg_1B55_06.asm', '3784', 'jne 0x371f'),
    ('seg_1B55_06.asm', '3786', 'leave'),
    ('seg_1B55_06.asm', '3787', 'ret 6'),
    ('seg_01EF_07.asm', '4E39', 'mov word ptr [bp - 2], 1'),
    ('seg_01EF_07.asm', '4E3E', 'jmp 0x4e43'),
    ('seg_01EF_07.asm', '4E40', 'inc word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4E43', 'push word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4E46', 'call far 1B55:36B5'),
    ('seg_01EF_07.asm', '4E4B', 'or al, al'),
    ('seg_01EF_07.asm', '4E4D', 'je 0x4e57'),
    ('seg_01EF_07.asm', '4E4F', 'push word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4E52', 'call far 1B55:378A'),
    ('seg_01EF_07.asm', '4E57', 'cmp word ptr [bp - 2], 2'),
]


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


FUZZ = [(1, 150), (2, 150), (3, 150)]          # (seed, cases) of the random states
IDS = list(range(1, 25)) + [255, 256, 257, 512, 1000, 3100]    # the ids used: few, so that the two lists collide, and some above 255 (the word's high byte)
SCREENS = {'dd58': (0x0100, 0x7000), 'dd5c': (0x0200, 0x7400)}


def player(rng):
    """One player's (8-byte, 15-byte) records: the age byte around 17, the contract byte 0 / small / above 127, the mark 0, 1 or 2."""
    p8 = bytearray(8)
    p8[1] = rng.choice([0, 16, 17, 17, 18, 18, 19, 30, 127, 128, 200, 255])
    p15 = bytearray(rng.randrange(256) for _ in range(15))
    p15[0xC] = rng.choice([0, 0, 1, 2, 5, 127, 128, 255])
    p15[0xD] = rng.choice([0, 0, 1, 2, 2, 3, 255])
    return bytes(p8), bytes(p15)


def random_state(rng):
    """(state, m): a club record whose first 20 words are slots (some 0), a game record whose second list is the manager's, the players they name."""
    m = rng.choice([1, 2])
    club = rng.randrange(1, 177)
    record = bytearray(rng.randrange(256) for _ in range(62))
    game = bytearray(rng.randrange(256) for _ in range(0x40 + 0x28 * 3))
    ids = IDS
    for lst, off in ((record, 0), (game, 0x28 * m + MODEL.SECOND_LIST)):
        for i in range(20):
            pid = rng.choice([0, 0] + ids) if rng.random() < 0.8 else 0
            lst[off + 2 * i:off + 2 * i + 2] = pid.to_bytes(2, 'little')
    p8, p15 = {}, {}
    quiet = rng.random() < 0.3          # a state in which no listed player can be marked: the walk ends without the notice
    for pid in ids:
        p8[pid], p15[pid] = player(rng)
        if quiet:
            spoil = rng.choice('age contract mark'.split())
            if spoil == 'age':
                p8[pid] = bytes([0, rng.choice([0, 16, 17]), 0, 0, 0, 0, 0, 0])
            else:
                rec = bytearray(p15[pid])
                if spoil == 'contract':
                    rec[0xC] = 0
                else:
                    rec[0xD] = 2
                p15[pid] = bytes(rec)
    other = 3 - m
    return {'dcb9': {m: club, other: rng.randrange(0, 177)}, 'clubs': {club: bytes(record)}, 'game': bytes(game), 'p8': p8, 'p15': p15, 'screens': SCREENS}, m


def pointer(off, seg):
    return 'stack' if seg == ORACLE.SS_SEG else (off, seg)


def normalised(events):
    """The stubs' calls as the model states them: the stack's own addresses are 'stack'."""
    out = []
    for name, w in events:
        if name == 'move':
            out.append(('move', w[0], pointer(w[1], w[2]), pointer(w[3], w[4])))
        elif name == 'decode':
            out.append(('decode', (w[0], w[1]), (w[2], w[3])))
        elif name == 'draw':
            out.append(('draw', *w))
        elif name == 'set':
            out.append(('set', w[0], pointer(w[1], w[2])))
        else:
            out.append(('wait', pointer(w[0], w[1])))
    return out


def run_machine(state, m):
    oracle_state = {**state, 'p8': state['p8'], 'p15': state['p15']}
    return ORACLE.forced_sale(m, oracle_state)


def forced_problems(model=MODEL, cases=None):
    """The model against the machine code on each (state, m): the events the stubs see, and every player's 15-byte record afterwards."""
    problems = []
    for n, (state, m) in enumerate(cases if cases is not None else [random_state(random.Random(seed + 1000 * k)) for seed, count in FUZZ for k in range(count)]):
        out = run_machine(state, m)
        if 'error' in out:
            problems.append(f'case {n}: the machine stopped: {out["error"]}')
            continue
        try:
            events, marked, p15 = model.forced_sale(state, m)
        except Exception as error:                  # a wrong reading may name a player the state does not hold
            problems.append(f'case {n}: the model failed: {error!r}')
            continue
        if normalised(out['events']) != events:
            problems.append(f'case {n}: events {normalised(out["events"])} != model {events}')
        for pid in range(ORACLE.MAXPID + 1):
            want = bytes(p15[pid]) if pid in p15 else bytes(15)
            if out['p15'][15 * pid:15 * pid + 15] != want:
                problems.append(f'case {n}: player {pid} is {out["p15"][15 * pid:15 * pid + 15].hex()}, the model says {want.hex()} (marked {marked})')
                break
    return problems


def named_state(club=5, m=1, first=(), second=(), players=None, p8age=30, mark=0, contract=5, other=0):
    """A state of one club: the first list `first`, the manager's list `second`, `players` ({id: (age, contract, mark)}) or every named id with the defaults."""
    record = bytearray(62)
    game = bytearray(0x40 + 0x28 * 3)
    for i, pid in enumerate(first):
        record[2 * i:2 * i + 2] = pid.to_bytes(2, 'little')
    for i, pid in enumerate(second):
        at = 0x28 * m + MODEL.SECOND_LIST + 2 * i
        game[at:at + 2] = pid.to_bytes(2, 'little')
    given = dict(players or {})
    for pid in set(first) | set(second):
        given.setdefault(pid, (p8age, contract, mark))
    p8, p15 = {}, {}
    for pid, (age, con, mk) in given.items():
        p8[pid] = bytes([0, age, 0, 0, 0, 0, 0, 0])
        rec = bytearray(15)
        rec[0xC], rec[0xD] = con, mk
        p15[pid] = bytes(rec)
    return {'dcb9': {m: club, 3 - m: other}, 'clubs': {club: bytes(record)}, 'game': bytes(game), 'p8': p8, 'p15': p15, 'screens': SCREENS}


CLAIMS = [      # (name, the state's arguments, m, the ids marked in order, whether the notice is shown)
    ('a player of 18 with a contract is marked', dict(first=[7], players={7: (18, 1, 0)}), 1, [7], True),
    ('a player of 17 is not (the age is above 17)', dict(first=[7], players={7: (17, 9, 0)}), 1, [], False),
    ('a player with no contract left is not', dict(first=[7], players={7: (30, 0, 0)}), 1, [], False),
    ('a player already marked is not marked again, and nothing is shown', dict(first=[7], players={7: (30, 9, 2)}), 1, [], False),
    ('the age and the contract are unsigned bytes', dict(first=[7, 8], players={7: (200, 1, 0), 8: (255, 200, 0)}), 1, [7, 8], True),
    ('an empty slot is skipped and the walk goes on to the later slots', dict(first=[0, 0, 9], players={9: (30, 3, 0)}), 1, [9], True),
    ('the manager\'s second list is walked too', dict(second=[11], players={11: (30, 3, 0)}), 1, [11], True),
    ('the second manager\'s list is at 0x28 * 2 + 0x30', dict(m=2, second=[12], players={12: (30, 3, 0)}), 2, [12], True),
    ('a player in both lists is marked once', dict(first=[7], second=[7], players={7: (30, 3, 0)}), 1, [7], True),
    ('the order is the first list, then the second', dict(first=[3, 2], second=[1], players={1: (30, 3, 0), 2: (30, 3, 0), 3: (30, 3, 0)}), 1, [3, 2, 1], True),
    ('twenty slots: the twentieth is walked', dict(first=[0] * 19 + [5], players={5: (30, 3, 0)}), 1, [5], True),
    ('a mark other than 2 (1, 3) is overwritten', dict(first=[7, 8], players={7: (30, 3, 1), 8: (30, 3, 3)}), 1, [7, 8], True),
]


def claim_problems(claims=None, model=MODEL):
    problems = []
    for name, args, m, marked, shown in (CLAIMS if claims is None else claims):
        state = named_state(**{'m': m, **args})
        out = run_machine(state, m)
        try:
            events, got, _ = model.forced_sale(state, m)
        except Exception as error:
            problems.append(f'{name}: the model failed: {error!r}')
            continue
        if got != marked or bool(events) != shown:
            problems.append(f'{name}: the model marks {got} and shows {bool(events)}, the claim is {marked} and {shown}')
        if forced_problems(model, [(state, m)]):
            problems.append(f'{name}: the model and the machine code differ')
        on = [pid for pid in state['p15'] if out['p15'][15 * pid + 0xD] == MODEL.MARKED and state['p15'][pid][0xD] != MODEL.MARKED]
        if sorted(on) != sorted(marked) or bool(out['events']) != shown:
            problems.append(f'{name}: the machine code marks {sorted(on)} and shows {bool(out["events"])}')
    return problems


def build_record():
    cases = [random_state(random.Random(seed + 1000 * k)) for seed, count in FUZZ for k in range(count)]
    marked_counts, shown = [], 0
    for state, m in cases:
        events, marked, _ = MODEL.forced_sale(state, m)
        marked_counts.append(len(marked))
        shown += bool(events)
    claims = []
    for name, args, m, marked, notice in CLAIMS:
        out = run_machine(named_state(**{'m': m, **args}), m)
        claims.append({'name': name, 'marked': marked, 'notice': notice, 'events': [e[0] for e in normalised(out['events'])]})
    return {'schema': 'forced-sale/1',
            'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': len(cases), 'cases_with_a_mark': sum(1 for c in marked_counts if c),
            'cases_with_the_notice': shown, 'marked_total': sum(marked_counts), 'max_marked': max(marked_counts), 'claims': claims}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def reach_problems():
    spec = importlib.util.spec_from_file_location('t327_reach', HERE / 'reach.py')
    reach = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reach)
    return reach, reach.problems(json.loads(reach.RECORD.read_text()))


def check():
    problems = listing_problems()
    problems += forced_problems()
    problems += claim_problems()
    problems += record_problems()
    reach, bad = reach_problems()
    problems += bad
    if problems:
        raise SystemExit('T327 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T327 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, {rec["cases"]} random cases ({rec["cases_with_a_mark"]} mark a player, {rec["cases_with_the_notice"]} show the notice), '
          f'{len(CLAIMS)} named claims, the record; reach record weeks {len(json.loads(reach.RECORD.read_text())["weeks"])}')
    reach.check()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    p.add_argument('--record', action='store_true')
    a = p.parse_args()
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD} exists: records are never overwritten')
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
    if a.check:
        check()


if __name__ == '__main__':
    main()
