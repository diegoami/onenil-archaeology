#!/usr/bin/env python3
"""T259: the squad browser `0AB9:AD43` and the squad screen `01EF:0F98`: the listing they are run from, the legends (stored screens `DS:6322`, `250A`, `4924`, `22AC`), the rule the finding states (`model.py`) and the routines' own machine code run by Unicorn (`oracle.py`) with the drawing and the key reader stubbed.

    python3 runs/T259/check.py --check       the listing (digests of the routines, the decisive instructions, the callers), the legends, the rule against the machine code on the named cases and on
                                             seeded random states and key sequences
    python3 runs/T259/check.py --record      write squad-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code, data/), as rule 14 allows (the loader is T256's).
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


def _load(name, path=None):
    spec = importlib.util.spec_from_file_location(f't259_{name}', path or HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
T216 = _load('t216', ROOT / 'runs/T216/check.py')        # the stored screens' decoder (24BC:0000)
RECORD = HERE / 'squad-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'AD43'): ('seg_0AB9_17.asm', 'f9ee4c032bb73b24510f2d94ab3363e55b072a3cbd6a22cd8a6d0d693d23c9f4', 61),
    ('0AB9', 'AC87'): ('seg_0AB9_17.asm', '496ccb6a25513d9e718d3b735ef46f546bc7e58b535d4103a5053b77a41d5c56', 89),
    ('01EF', '0F98'): ('seg_01EF_02.asm', '2c60231031663c17b67143f02352085da7f93982fafae7ed8834b4e9b2ebd113', 65),
    ('232A', '0EC4'): ('seg_232A_02.asm', '35d965a4fddc6534759254df25363ec668958a0ee76bb90383aad54d6bb8aeac', 43),
    ('232A', '0E60'): ('seg_232A_02.asm', '71f1842805544a7ad3d1968cdc84c5551c59be317304e2845109e681d4e7bdea', 50),
    ('24BC', '048C'): ('seg_24BC_01.asm', '98b066eeb6e1f1a17508e8e6e64b48af62407cf7bbb68c57de7fe5315f54e183', 23),
    ('24BC', '042B'): ('seg_24BC_01.asm', '52cec5350fabdd9bc3ed59c7bb309b24a977dbefaf508f2f6ddd1a409a68ef7e', 43),
}
CITED = [   # (file, address, the listing's text): the sites the finding's rule rests on
    ('seg_0AB9_17.asm', 'AD43', 'enter 2, 0'),
    ('seg_0AB9_17.asm', 'AD47', 'les di, ptr [bp + 8]'),
    ('seg_0AB9_17.asm', 'AD51', 'call 0xac87'),
    ('seg_0AB9_17.asm', 'AD54', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_17.asm', 'AD63', 'call far 26C9:0A12'),
    ('seg_0AB9_17.asm', 'AD68', 'call far 232A:099B'),
    ('seg_0AB9_17.asm', 'AD6D', 'mov al, byte ptr [0xde88]'),
    ('seg_0AB9_17.asm', 'AD70', 'mov byte ptr [0xde8a], al'),
    ('seg_0AB9_17.asm', 'AD73', 'mov al, byte ptr [0xde88]'),
    ('seg_0AB9_17.asm', 'AD76', 'cmp al, 7'),
    ('seg_0AB9_17.asm', 'AD78', 'jb 0xad83'),
    ('seg_0AB9_17.asm', 'AD7A', 'cmp al, 8'),
    ('seg_0AB9_17.asm', 'AD7C', 'ja 0xad83'),
    ('seg_0AB9_17.asm', 'AD7E', 'mov byte ptr [0xde88], 0'),
    ('seg_0AB9_17.asm', 'AD83', 'mov di, 0x37e'),
    ('seg_0AB9_17.asm', 'AD8A', 'call far 232A:0EC4'),
    ('seg_0AB9_17.asm', 'AD8F', 'mov al, byte ptr [0xde8a]'),
    ('seg_0AB9_17.asm', 'AD92', 'mov byte ptr [0xde88], al'),
    ('seg_0AB9_17.asm', 'AD95', 'cmp byte ptr [0xde88], 1'),
    ('seg_0AB9_17.asm', 'AD9A', 'mov al, 0'),
    ('seg_0AB9_17.asm', 'AD9C', 'jne 0xad9f'),
    ('seg_0AB9_17.asm', 'AD9E', 'inc ax'),
    ('seg_0AB9_17.asm', 'ADA2', 'cmp byte ptr [0xde88], 2'),
    ('seg_0AB9_17.asm', 'ADA7', 'jne 0xadaf'),
    ('seg_0AB9_17.asm', 'ADA9', 'mov byte ptr [bp - 1], 1'),
    ('seg_0AB9_17.asm', 'ADAF', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_0AB9_17.asm', 'ADB4', 'jne 0xadc3'),
    ('seg_0AB9_17.asm', 'ADB6', 'cmp byte ptr [0x9a2a], 0'),
    ('seg_0AB9_17.asm', 'ADBB', 'mov al, 0'),
    ('seg_0AB9_17.asm', 'ADBD', 'jne 0xadc0'),
    ('seg_0AB9_17.asm', 'ADBF', 'inc ax'),
    ('seg_0AB9_17.asm', 'ADC0', 'mov byte ptr [0x9a2a], al'),
    ('seg_0AB9_17.asm', 'ADC3', 'cmp byte ptr [bp - 1], 0'),
    ('seg_0AB9_17.asm', 'ADC7', 'jne 0xadcc'),
    ('seg_0AB9_17.asm', 'ADC9', 'jmp 0xad47'),
    ('seg_0AB9_17.asm', 'ADCC', 'leave'),
    ('seg_0AB9_17.asm', 'ADCD', 'retf 6'),
    ('seg_0AB9_17.asm', 'AC87', 'enter 4, 0'),
    ('seg_0AB9_17.asm', 'ACB7', 'cmp byte ptr [bp + 6], 0'),
    ('seg_0AB9_17.asm', 'ACBB', 'jne 0xacce'),
    ('seg_0AB9_17.asm', 'ACBD', 'mov di, 0x6322'),
    ('seg_0AB9_17.asm', 'ACCC', 'jmp 0xad09'),
    ('seg_0AB9_17.asm', 'ACCE', 'cmp byte ptr [bp + 6], 1'),
    ('seg_0AB9_17.asm', 'ACD2', 'jne 0xace5'),
    ('seg_0AB9_17.asm', 'ACD4', 'mov di, 0x4924'),
    ('seg_0AB9_17.asm', 'ACE3', 'jmp 0xad09'),
    ('seg_0AB9_17.asm', 'ACE5', 'cmp byte ptr [bp + 6], 2'),
    ('seg_0AB9_17.asm', 'ACE9', 'jne 0xad09'),
    ('seg_0AB9_17.asm', 'ACEB', 'mov di, 0x6322'),
    ('seg_0AB9_17.asm', 'ACFA', 'mov di, 0x250a'),
    ('seg_0AB9_17.asm', 'AD09', 'cmp byte ptr [0x37e], 0xe'),
    ('seg_01EF_02.asm', '0F98', 'enter 6, 0'),
    ('seg_01EF_02.asm', '0FB0', 'cmp byte ptr [0x8606], 0'),
    ('seg_01EF_02.asm', '0FB5', 'jne 0xfe1'),
    ('seg_01EF_02.asm', '0FBB', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '0FC3', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_02.asm', '0FC9', 'cmp ax, word ptr [bp + 6]'),
    ('seg_01EF_02.asm', '0FCC', 'je 0xfe1'),
    ('seg_01EF_02.asm', '0FD2', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '0FDA', 'cmp byte ptr [di - 0x2347], 0'),
    ('seg_01EF_02.asm', '0FDF', 'jne 0xfe7'),
    ('seg_01EF_02.asm', '0FE1', 'mov byte ptr [bp - 2], 0'),
    ('seg_01EF_02.asm', '0FE7', 'mov byte ptr [bp - 2], 2'),
    ('seg_01EF_02.asm', '0FF4', 'call far 0AB9:AD43'),
    ('seg_01EF_02.asm', '0FF9', 'cmp byte ptr [0xde88], 1'),
    ('seg_01EF_02.asm', '0FFE', 'mov al, 0'),
    ('seg_01EF_02.asm', '1000', 'jne 0x1003'),
    ('seg_01EF_02.asm', '1006', 'cmp byte ptr [0xde88], 2'),
    ('seg_01EF_02.asm', '100B', 'jne 0x1039'),
    ('seg_01EF_02.asm', '100D', 'cmp byte ptr [bp - 2], 2'),
    ('seg_01EF_02.asm', '1011', 'jne 0x1039'),
    ('seg_01EF_02.asm', '1013', 'mov al, byte ptr [0x37e]'),
    ('seg_01EF_02.asm', '101F', 'cmp word ptr es:[di - 2], 0'),
    ('seg_01EF_02.asm', '1024', 'je 0x1039'),
    ('seg_01EF_02.asm', '1026', 'mov al, byte ptr [0x37e]'),
    ('seg_01EF_02.asm', '1032', 'push word ptr es:[di - 2]'),
    ('seg_01EF_02.asm', '1036', 'call 0xd49'),
    ('seg_01EF_02.asm', '1039', 'cmp byte ptr [bp - 1], 0'),
    ('seg_01EF_02.asm', '103D', 'je 0xfeb'),
    ('seg_01EF_02.asm', '1040', 'retf 2'),
    ('seg_0006_01.asm', '0A30', 'cmp al, 0x20'),
    ('seg_0006_01.asm', '0A34', 'cmp byte ptr [bp + 6], 0'),
    ('seg_0006_01.asm', '0A38', 'jne 0xa53'),
    ('seg_0006_01.asm', '0A4A', 'push 0'),
    ('seg_0006_01.asm', '0A4C', 'call far 0AB9:AD43'),
    ('seg_0AB9_20.asm', 'D234', 'push 0'),
    ('seg_0AB9_20.asm', 'D237', 'call 0xad43'),
    ('seg_0AB9_19.asm', 'CCC6', 'push 1'),
    ('seg_0AB9_19.asm', 'CCC9', 'call 0xac87'),
]
LEGEND_TEXT = {     # the characters of the stored screen's cells, as the decoder gives them (cp437): row, first column, text
    0x6322: (25, 1, ' ' * 71 + 'Esc-exit '),
    0x4924: (25, 1, '\x11┘-move player          spacebar-more options    H-hire youth player   Esc-exit '),
    0x250A: (25, 1, '\x11┘-buy player'),
    0x22AC: (23, 77, '\x18\x19  '),
}
FUZZ = [(1, 300), (2, 300), (3, 300)]       # (seed, cases) of the random states
KEYS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 0xA, 0xB, 0xC, 0xD, 0xE, 0x20, 0x31, 0x7F, 0xCF, 0xFF]
CLAIMS = [  # (name, which routine, the state, the keys, the events' kinds)
    ('Escape leaves the browser at once', 'browser', dict(), [1], ['draw', 'copy']),
    ('Return leaves the browser as well', 'browser', dict(), [2], ['draw', 'copy']),
    ('Down steps the cursor', 'browser', dict(cursor=3), [6, 1], ['draw', 'copy', 'draw', 'copy']),
    ('Left and Right do nothing (7 and 8 are zeroed before the chooser)', 'browser', dict(cursor=3), [7, 8, 1], ['draw', 'copy'] * 3),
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


def decode(address):
    buf = bytearray(T216.CELLS)
    T216.decode_block(address, buf)
    return buf


def legend_problems(texts=None):
    """The stored screens' cells (the characters and the 1-based first column of the written cells) against the text the finding gives."""
    problems = []
    for address, (row, column, text) in (LEGEND_TEXT if texts is None else texts).items():
        buf = decode(address)
        cells = [(r, c) for r in range(25) for c in range(80) if buf[r * 160 + c * 2]]
        first = cells[0]
        got = ''.join(bytes([buf[r * 160 + c * 2]]).decode('cp437') for r, c in cells if r == row - 1)
        if (first[0] + 1, first[1] + 1) != (row, column) or got.replace('↓', '\x19').replace('↑', '\x18') != text.replace('↓', '\x19'):
            problems.append(f'DS:{address:04X}: {got!r} from {(first[0] + 1, first[1] + 1)}, not {text!r} at {(row, column)}')
    return problems


SQUAD = []


def machine(kind, args, state, keys):
    if not SQUAD:
        SQUAD.append(ORACLE.Squad())
    return getattr(SQUAD[0], kind)(*args, state, keys)


def build_state(rng):
    manager = rng.choice([1, 2])
    club = rng.randrange(1, 177)
    own = rng.choice([0, club, rng.randrange(1, 177)])
    words = [rng.choice([0, 0, rng.randrange(1, 65536)]) for _ in range(31)]
    state = {'cursor': rng.choice([1, rng.randrange(1, 21), rng.randrange(1, 21), 0, 21, 255]), 'toggle': rng.choice([0, 1, 2]),
             'flag8606': rng.choice([0, 0, 0, 1]), 'manager': manager, 'humans': rng.choice([{manager: own}] * 6 + [{}, {3 - manager: own}]), 'squads': {club: words}}
    keys = [rng.choice(KEYS) for _ in range(rng.randrange(0, 25))]
    return state, club, keys


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: `browser` (`AD43`) and `screen` (`0F98`) on the cases (state, club, keys)."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [build_state(rng) for _ in range(count)]
    problems = []
    for state, club, keys in cases:
        offset = ORACLE.REC_OFF + 62 * (club - 1)
        mode = state.get('mode', 2)
        script = keys + [1]
        for kind, args, run in (('browser', (club, mode), lambda: model.browse(offset, mode, state, script)),
                                ('screen', (club,), lambda: model.squad_screen(state, club, script, offset))):
            want = machine(kind, args, state, script)
            try:
                events, cursor, toggle, key = run()
            except (IndexError, KeyError, TypeError, StopIteration) as e:
                problems.append(f'{kind} club {club}: the rule fails with {e!r}')
                continue
            got = {'events': events, 'cursor': cursor, 'toggle': toggle, 'key': key}
            if 'error' in want or {k: want[k] for k in got} != got:
                problems.append(f'{kind} club {club} keys {script[:8]}: the routine gives {want}, the rule {got}')
    return problems


def claim_problems(claims=None, model=MODEL):
    problems = []
    for name, kind, state, keys, kinds in (CLAIMS if claims is None else claims):
        r = machine(kind, (5, 2), dict(state, squads={}), keys)
        got = [e[0] for e in r.get('events', [])]
        if got != kinds:
            problems.append(f'{name}: the events are {got}, the claim {kinds}')
    return problems


NAMED = [   # (name, kind, club, state, keys): the cases the record keeps, with what the stubs saw
    ('Return on a player of another club (mode 2) opens the bid screen', 'screen', 5, dict(cursor=3, humans={1: 9}, squads={5: [100 + i for i in range(20)]}), [6, 2, 1]),
    ('Return on an empty slot opens nothing', 'screen', 5, dict(cursor=3, humans={1: 9}, squads={5: [0] * 20}), [2, 1]),
    ('the manager\'s own club is in mode 0: Return does not open the bid screen', 'screen', 9, dict(cursor=3, humans={1: 9}, squads={9: [100 + i for i in range(20)]}), [2, 1]),
    ('the viewer (the flag DS:8606) shows every club in mode 0', 'screen', 5, dict(cursor=3, flag8606=1, humans={1: 9}, squads={5: [100 + i for i in range(20)]}), [2, 1]),
    ('no manager club (the table byte 0): mode 0', 'screen', 5, dict(cursor=3, humans={}, squads={5: [100 + i for i in range(20)]}), [2, 1]),
    ('Insert toggles the view byte DS:9A2A', 'browser', 5, dict(cursor=3, squads={5: [1] * 20}), [0xD, 0xD, 0xD, 1]),
    ('Home, End, PgUp, PgDn', 'browser', 5, dict(cursor=7, squads={5: [1] * 20}), [0xA, 9, 0xC, 0xB, 1]),
    ('Up wraps from 1 to 20 and Down from 20 to 1', 'browser', 5, dict(cursor=1, squads={5: [1] * 20}), [5, 6, 0xA, 6, 1]),
]


def build_record():
    rows = []
    for name, kind, club, state, keys in NAMED:
        mode = 2
        r = machine(kind, (club, mode) if kind == 'browser' else (club,), state, keys)
        rows.append({'claim': name, 'routine': kind, 'club': club, 'keys': keys, 'state': {k: (v if k != 'squads' else {str(c): w for c, w in v.items()}) for k, v in state.items()},
                     'events': [list(e) for e in r['events']], 'cursor': r['cursor'], 'toggle': r['toggle']})
    return {'task': 'T259', 'what': 'what the stubs see when AD43 (browser) and 0F98 (screen) run as machine code from the listing bytes', 'cases': rows}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))      # the record's keys are strings, as the file keeps them
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["events"]}, the routine gives {new["events"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + legend_problems() + claim_problems() + comparison_problems() + record_problems()
    for p in problems:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T259 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(LEGEND_TEXT)} stored screens, {len(CLAIMS)} claims, '
          f'{sum(c for _, c in FUZZ)} random states (browser and screen), {len(json.loads(RECORD.read_text())["cases"])} recorded cases')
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
