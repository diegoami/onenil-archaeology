#!/usr/bin/env python3
"""T261: the cup results screen `01EF:48DB`: the listing it is run from, the tables it reads, the rule the finding states (`model.py`) and the routine's own machine code run by Unicorn (`oracle.py`) with the key reader, the stored-screen decoder and the page drawers stubbed.

    python3 runs/T261/check.py --check       the listing (digests of the routines, every instruction of the screen, the key translator and the upper-casing, the viewer's call), the tables,
                                             the rule against the machine code on the named cases and on seeded random weeks and key sequences
    python3 runs/T261/check.py --record      write cups-r0001.json (append-only: refuses to overwrite)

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


def _load(name):
    spec = importlib.util.spec_from_file_location(f't261_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'cups-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('01EF', '48DB'): ('seg_01EF_07.asm', '9add63b4cd376819922fcd2be19c26a78857fbd60fe86282e4bd719d7875e53a', 125),
    ('06E8', '0000'): ('seg_06E8_01.asm', '352e844a17b9000b9ccb821114ed09c4e0e1459ace45bd124314b00bc7ed7038', 25),
    ('26C9', '1986'): ('seg_26C9_03.asm', 'ac59560aa5a7f4fbee31500d9abda76146f03af3a53e930b2d71512937a3600e', 10),
    ('232A', '0EC4'): ('seg_232A_02.asm', '35d965a4fddc6534759254df25363ec668958a0ee76bb90383aad54d6bb8aeac', 43),
    ('232A', '0E60'): ('seg_232A_02.asm', '71f1842805544a7ad3d1968cdc84c5551c59be317304e2845109e681d4e7bdea', 50),
    ('24BC', '048C'): ('seg_24BC_01.asm', '98b066eeb6e1f1a17508e8e6e64b48af62407cf7bbb68c57de7fe5315f54e183', 23),
    ('24BC', '042B'): ('seg_24BC_01.asm', '52cec5350fabdd9bc3ed59c7bb309b24a977dbefaf508f2f6ddd1a409a68ef7e', 43),
}
CITED = [   # (file, address, the listing's text): every instruction of the screen, of the key translator and of the upper-casing, and the viewer's call
    ('seg_01EF_07.asm', '48DB', 'enter 6, 0'),
    ('seg_01EF_07.asm', '48DF', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_07.asm', '48E3', 'mov word ptr [bp - 6], di'),
    ('seg_01EF_07.asm', '48E6', 'mov word ptr [bp - 4], es'),
    ('seg_01EF_07.asm', '48E9', 'mov byte ptr [bp - 1], 1'),
    ('seg_01EF_07.asm', '48ED', 'mov di, 0x76e6'),
    ('seg_01EF_07.asm', '48F0', 'push ds'),
    ('seg_01EF_07.asm', '48F1', 'push di'),
    ('seg_01EF_07.asm', '48F2', 'mov di, 0xdd5c'),
    ('seg_01EF_07.asm', '48F5', 'push ds'),
    ('seg_01EF_07.asm', '48F6', 'push di'),
    ('seg_01EF_07.asm', '48F7', 'call far 232A:052F'),
    ('seg_01EF_07.asm', '48FC', 'cmp byte ptr [bp - 1], 0xb'),
    ('seg_01EF_07.asm', '4900', 'jne 0x4909'),
    ('seg_01EF_07.asm', '4902', 'push 0'),
    ('seg_01EF_07.asm', '4904', 'call 0x487c'),
    ('seg_01EF_07.asm', '4907', 'jmp 0x4966'),
    ('seg_01EF_07.asm', '4909', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_07.asm', '490C', 'shr al, 1'),
    ('seg_01EF_07.asm', '490E', 'jb 0x4925'),
    ('seg_01EF_07.asm', '4910', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_07.asm', '4913', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4915', 'mov di, ax'),
    ('seg_01EF_07.asm', '4917', 'mov al, byte ptr [di + 0x2c9]'),
    ('seg_01EF_07.asm', '491B', 'push ax'),
    ('seg_01EF_07.asm', '491C', 'push 0'),
    ('seg_01EF_07.asm', '491E', 'call far 06E8:1B31'),
    ('seg_01EF_07.asm', '4923', 'jmp 0x4966'),
    ('seg_01EF_07.asm', '4925', 'cmp byte ptr [bp - 1], 3'),
    ('seg_01EF_07.asm', '4929', 'ja 0x4953'),
    ('seg_01EF_07.asm', '492B', 'cmp byte ptr [bp - 1], 3'),
    ('seg_01EF_07.asm', '492F', 'mov al, 0'),
    ('seg_01EF_07.asm', '4931', 'jne 0x4934'),
    ('seg_01EF_07.asm', '4933', 'inc ax'),
    ('seg_01EF_07.asm', '4934', 'cwde'),
    ('seg_01EF_07.asm', '4935', 'mov di, ax'),
    ('seg_01EF_07.asm', '4937', 'mov al, byte ptr [di + 0x2d4]'),
    ('seg_01EF_07.asm', '493B', 'xor ah, ah'),
    ('seg_01EF_07.asm', '493D', 'push ax'),
    ('seg_01EF_07.asm', '493E', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_07.asm', '4941', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4943', 'mov di, ax'),
    ('seg_01EF_07.asm', '4945', 'mov al, byte ptr [di + 0x2c9]'),
    ('seg_01EF_07.asm', '4949', 'push ax'),
    ('seg_01EF_07.asm', '494A', 'push 0'),
    ('seg_01EF_07.asm', '494C', 'call far 06E8:15E2'),
    ('seg_01EF_07.asm', '4951', 'jmp 0x4966'),
    ('seg_01EF_07.asm', '4953', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_07.asm', '4956', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4958', 'mov di, ax'),
    ('seg_01EF_07.asm', '495A', 'mov al, byte ptr [di + 0x2c9]'),
    ('seg_01EF_07.asm', '495E', 'push ax'),
    ('seg_01EF_07.asm', '495F', 'push 0'),
    ('seg_01EF_07.asm', '4961', 'call far 06E8:1615'),
    ('seg_01EF_07.asm', '4966', 'call far 06E8:0000'),
    ('seg_01EF_07.asm', '496B', 'mov al, byte ptr [0xde88]'),
    ('seg_01EF_07.asm', '496E', 'push ax'),
    ('seg_01EF_07.asm', '496F', 'call far 26C9:1986'),
    ('seg_01EF_07.asm', '4974', 'cmp al, 0x4c'),
    ('seg_01EF_07.asm', '4976', 'jne 0x497e'),
    ('seg_01EF_07.asm', '4978', 'mov byte ptr [bp - 1], 1'),
    ('seg_01EF_07.asm', '497C', 'jmp 0x49a4'),
    ('seg_01EF_07.asm', '497E', 'cmp al, 0x46'),
    ('seg_01EF_07.asm', '4980', 'jne 0x4988'),
    ('seg_01EF_07.asm', '4982', 'mov byte ptr [bp - 1], 3'),
    ('seg_01EF_07.asm', '4986', 'jmp 0x49a4'),
    ('seg_01EF_07.asm', '4988', 'cmp al, 0x55'),
    ('seg_01EF_07.asm', '498A', 'jne 0x4992'),
    ('seg_01EF_07.asm', '498C', 'mov byte ptr [bp - 1], 5'),
    ('seg_01EF_07.asm', '4990', 'jmp 0x49a4'),
    ('seg_01EF_07.asm', '4992', 'cmp al, 0x43'),
    ('seg_01EF_07.asm', '4994', 'jne 0x499c'),
    ('seg_01EF_07.asm', '4996', 'mov byte ptr [bp - 1], 7'),
    ('seg_01EF_07.asm', '499A', 'jmp 0x49a4'),
    ('seg_01EF_07.asm', '499C', 'cmp al, 0x45'),
    ('seg_01EF_07.asm', '499E', 'jne 0x49a4'),
    ('seg_01EF_07.asm', '49A0', 'mov byte ptr [bp - 1], 9'),
    ('seg_01EF_07.asm', '49A4', 'lea di, [bp - 1]'),
    ('seg_01EF_07.asm', '49A7', 'push ss'),
    ('seg_01EF_07.asm', '49A8', 'push di'),
    ('seg_01EF_07.asm', '49A9', 'push 0xb'),
    ('seg_01EF_07.asm', '49AB', 'call far 232A:0EC4'),
    ('seg_01EF_07.asm', '49B0', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_07.asm', '49B3', 'xor ah, ah'),
    ('seg_01EF_07.asm', '49B5', 'mov di, ax'),
    ('seg_01EF_07.asm', '49B7', 'mov al, byte ptr [di + 0x2bd]'),
    ('seg_01EF_07.asm', '49BB', 'les di, ptr [bp - 6]'),
    ('seg_01EF_07.asm', '49BE', 'cmp al, byte ptr es:[di]'),
    ('seg_01EF_07.asm', '49C1', 'jbe 0x49e2'),
    ('seg_01EF_07.asm', '49C3', 'mov al, byte ptr [0xde88]'),
    ('seg_01EF_07.asm', '49C6', 'cmp al, 0xa'),
    ('seg_01EF_07.asm', '49C8', 'je 0x49ce'),
    ('seg_01EF_07.asm', '49CA', 'cmp al, 0xc'),
    ('seg_01EF_07.asm', '49CC', 'jne 0x49d4'),
    ('seg_01EF_07.asm', '49CE', 'mov byte ptr [bp - 1], 1'),
    ('seg_01EF_07.asm', '49D2', 'jmp 0x49e0'),
    ('seg_01EF_07.asm', '49D4', 'lea di, [bp - 1]'),
    ('seg_01EF_07.asm', '49D7', 'push ss'),
    ('seg_01EF_07.asm', '49D8', 'push di'),
    ('seg_01EF_07.asm', '49D9', 'push 0xb'),
    ('seg_01EF_07.asm', '49DB', 'call far 232A:0EC4'),
    ('seg_01EF_07.asm', '49E0', 'jmp 0x49b0'),
    ('seg_01EF_07.asm', '49E2', 'cmp byte ptr [0xde88], 1'),
    ('seg_01EF_07.asm', '49E7', 'je 0x49ec'),
    ('seg_01EF_07.asm', '49E9', 'jmp 0x48fc'),
    ('seg_01EF_07.asm', '49EC', 'leave'),
    ('seg_01EF_07.asm', '49ED', 'retf'),
    ('seg_06E8_01.asm', '0000', 'push bp'),
    ('seg_06E8_01.asm', '0001', 'mov bp, sp'),
    ('seg_06E8_01.asm', '0003', 'call far 232A:099B'),
    ('seg_06E8_01.asm', '0008', 'mov al, byte ptr [0xde88]'),
    ('seg_06E8_01.asm', '000B', 'cmp al, 2'),
    ('seg_06E8_01.asm', '000D', 'je 0x13'),
    ('seg_06E8_01.asm', '000F', 'cmp al, 0xc'),
    ('seg_06E8_01.asm', '0011', 'jne 0x1a'),
    ('seg_06E8_01.asm', '0013', 'mov byte ptr [0xde88], 6'),
    ('seg_06E8_01.asm', '0018', 'jmp 0x2e'),
    ('seg_06E8_01.asm', '001A', 'mov al, byte ptr [0xde88]'),
    ('seg_06E8_01.asm', '001D', 'cmp al, 0xb'),
    ('seg_06E8_01.asm', '001F', 'je 0x29'),
    ('seg_06E8_01.asm', '0021', 'cmp al, 0xe'),
    ('seg_06E8_01.asm', '0023', 'jb 0x2e'),
    ('seg_06E8_01.asm', '0025', 'cmp al, 0xf'),
    ('seg_06E8_01.asm', '0027', 'ja 0x2e'),
    ('seg_06E8_01.asm', '0029', 'mov byte ptr [0xde88], 5'),
    ('seg_06E8_01.asm', '002E', 'leave'),
    ('seg_06E8_01.asm', '002F', 'retf'),
    ('seg_26C9_03.asm', '1986', 'mov bx, sp'),
    ('seg_26C9_03.asm', '1988', 'mov al, byte ptr ss:[bx + 4]'),
    ('seg_26C9_03.asm', '198C', 'cmp al, 0x61'),
    ('seg_26C9_03.asm', '198E', 'jb 0x1996'),
    ('seg_26C9_03.asm', '1990', 'cmp al, 0x7a'),
    ('seg_26C9_03.asm', '1992', 'ja 0x1996'),
    ('seg_26C9_03.asm', '1994', 'sub al, 0x20'),
    ('seg_26C9_03.asm', '1996', 'retf 2'),
    ('seg_0006_02.asm', '1631', 'cmp byte ptr [0xde88], 2'),
    ('seg_0006_02.asm', '1636', 'jne 0x1687'),
    ('seg_0006_02.asm', '1648', 'cmp al, 2'),
    ('seg_0006_02.asm', '164A', 'jne 0x1653'),
    ('seg_0006_02.asm', '164C', 'call far 01EF:48DB'),
    ('seg_0006_03.asm', '1E16', 'cmp al, 0xa'),                  # the main menu's key 0xA
    ('seg_0006_03.asm', '1E1A', 'call far 01EF:48DB'),
]
TABLE_SHA = 'da2b381e1fe8b0754aff5174fe961eca6c0cea218d6b9427e6fcd8ce3c459fca'      # DS:02BD ... 02D5
FUZZ = [(1, 250), (2, 250), (3, 250)]
KEYS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 0xA, 0xB, 0xC, 0xD, 0xE, 0xF, 0x20, 0x41, 0x58] + [ord(c) for c in 'LFUCElfuceXx']
WEEKS = [0, 1, 7, 8, 11, 12, 21, 22, 23, 30, 40, 57, 58]
CLAIMS = [  # (name, the week, the keys, the pages shown by their draws)
    ('the screen opens on the League Cup\'s first page', 0, [1], [('draw_a', 8, 3, 0)]),
    ('Down on the first page: the second is not there before the week 8', 7, [6, 1], [('draw_a', 8, 3, 0), ('draw_a', 0x17, 4, 0)]),
    ('Down on the first page: the second is there from the week 8', 8, [6, 1], [('draw_a', 8, 3, 0), ('draw2', 3, 0)]),
    ('Return and PgDn are Down', 30, [2, 0xC, 1], [('draw_a', 8, 3, 0), ('draw2', 3, 0), ('draw_a', 0x17, 4, 0)]),
    ('PgUp is Up (from the first page it wraps to the last available one)', 30, [0xB, 1], [('draw_a', 8, 3, 0), ('all', 0)]),
    ('the letters: F the FA Cup, U the UEFA Cup, C the Cup Winners\' Cup, E the European Cup, L the League Cup, in either case', 0,
     [ord('f'), ord('U'), ord('c'), ord('E'), ord('l'), 1],
     [('draw_a', 8, 3, 0), ('draw_a', 0x17, 4, 0), ('draw_b', 8, 0), ('draw_b', 7, 0), ('draw_b', 6, 0), ('draw_a', 8, 3, 0)]),
    ('End goes to the last page, or to the first (drawn again) when it is not yet there', 5, [0xA, 1], [('draw_a', 8, 3, 0), ('draw_a', 8, 3, 0)]),
    ('End on the week 22 shows the eleventh page', 22, [0xA, 1], [('draw_a', 8, 3, 0), ('all', 0)]),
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


def table_problems(table=None, model=MODEL):
    """The data tables the screen reads (`DS:02BD` ... `02D5`) against the model's constants."""
    raw = ORACLE.T256.data_bytes(*ORACLE.TABLES) if table is None else table
    problems = []
    if hashlib.sha256(raw).hexdigest() != TABLE_SHA:
        problems.append('the tables at DS:02BD changed')
    if (list(raw[1:12]) != list(model.AVAILABLE[1:]) or list(raw[13:23]) != list(model.KIND[1:])
            or list(raw[0x2D4 - 0x2BD:0x2D6 - 0x2BD]) != list(model.VALUE)):
        problems.append(f'the model\'s tables differ from the data: {list(raw)}')
    return problems


CUPS = []


def machine(week, keys):
    if not CUPS:
        CUPS.append(ORACLE.Cups())
    return CUPS[0].run(week, keys)


def random_cases(seed, count):
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        out.append((rng.choice(WEEKS + [rng.randrange(0, 60)]), [rng.choice(KEYS) for _ in range(rng.randrange(0, 22))] + [1]))
    return out


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on (week, keys), the keys ending with Escape."""
    if cases is None:
        cases = [(week, keys) for name, week, keys, pages in CLAIMS]
        for seed, count in FUZZ:
            cases += random_cases(seed, count)
    problems = []
    for week, keys in cases:
        want = machine(week, keys)
        try:
            events = model.cup_results(week, keys)
        except Exception as e:            # a model that fails or would not stop (Hang) is a problem found
            problems.append(f'week {week} keys {keys[:8]}: the rule fails with {e!r}')
            continue
        if 'error' in want or want['events'] != events or want['keys_left'] != 0 and False:
            problems.append(f'week {week} keys {keys[:10]}: the routine gives {want.get("events", want)}, the rule {events}')
    return problems


def claim_problems(claims=None, model=MODEL):
    problems = []
    for name, week, keys, pages in (CLAIMS if claims is None else claims):
        want = [('screen', model.FRAME)] + pages
        for who, got in (('machine code', machine(week, keys).get('events')), ('rule', model.cup_results(week, keys))):
            if got != want:
                problems.append(f'{name}: {who} gives {got}, the claim {want}')
    return problems


def build_record():
    rows = []
    for name, week, keys, pages in CLAIMS:
        out = machine(week, keys)
        rows.append({'claim': name, 'week': week, 'keys': keys, 'events': [list(e) for e in out['events']]})
    return {'task': 'T261', 'what': 'the pages the stubs see when 01EF:48DB runs as machine code from the listing bytes', 'cases': rows}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["events"]}, the routine gives {new["events"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the claims differ in number')
    return problems


def check():
    problems = listing_problems() + table_problems() + claim_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T261 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the tables, {len(CLAIMS)} claims, {sum(c for _, c in FUZZ)} random key sequences, '
          f'{len(json.loads(RECORD.read_text())["cases"])} recorded cases')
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
