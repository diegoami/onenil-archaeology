#!/usr/bin/env python3
"""T634 (F629): the last step of a dismissal in `01EF:29CE` (2A85 .. 2AAC) over every person id 0 .. 1000: the machine code against a plain rule, and the map of the bytes the ids reach.

    python3 runs/T634/check.py --check      the listing, the comparison, the map and the record (no original file needed)
    python3 runs/T634/check.py --record     write the record once (decodes the cached saves and league files under .cache)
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


def _load(name, path=None):
    spec = importlib.util.spec_from_file_location(f't634_{name}', path or HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'tail-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
SEED = 634
LOW, HIGH = ORACLE.LOW, ORACLE.HIGH
PEOPLE = 1001
MANAGERS = (1, 2)
LIMIT = 10000                                     # instructions: a run that goes on is cut and reported
CLUB_BYTES = 0x3E
# the dismissal path and its tail, pinned as the listing has them: (file, first address, end, sha256 of the instruction bytes)
PINS = [('seg_01EF_04.asm', 0x291E, 0x29CE, '291E'), ('seg_01EF_04.asm', 0x29CE, 0x2AB4, '29CE'), ('seg_1B55_04.asm', 0x26BD, 0x2700, '26BD')]
DIGESTS = {'291E': 'd506c8bf5bf52997616812ac996add91216c63e8c4db6427e139a44fa4ce38a4',
           '29CE': '4c3a0f14ee71dea11c0901abff1dc7290372dd79c2685bd06c058176b8b76f90',
           '26BD': '32077bb2ece4b022b78c7141a98648ce01fdbc5c87f80421018102eee6bd8623'}


def listing_digest(name, first, end):
    out = b''
    for line in (CODE / name).read_text().splitlines():
        m = re.match(r'^([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)', line)
        if m and first <= int(m.group(1), 16) < end:
            out += bytes.fromhex(m.group(2))
    return hashlib.sha256(out).hexdigest()


# ---- the map of DS:DCB9 .. DS:E0A1 -----------------------------------------------------------------------------------------------------------------------------------
# (first, last, name, class, the routines that write it with a direct data-segment address in the listings). Classes: 'saved' (in the game file), 'fixed' (set at the start or load, not written again),
# 'run' (changes as the program runs), 'zero' (no listing instruction names it: cleared at boot by 26C9:1999, F403).
PARTS = [
    (0xDCB9, 0xDCB9, 'far pointer DS:DCB6, high byte of its segment', 'fixed', []),
    (0xDCBA, 0xDCBB, 'the clubs the human managers 1 and 2 hold', 'saved', ['0006:0149', '01EF:291E', '01EF:38C0', '01EF:3CDA']),
    (0xDCBC, 0xDCD7, 'seven far pointers: DCBC, DCC0, DCC4, DCC8, DCCC, DCD0, DCD4', 'fixed', []),
    (0xDCD8, 0xDCD8, 'the league file header byte', 'saved', ['1B55:050B']),
    (0xDCD9, 0xDCD9, 'no instruction names it', 'zero', []),
    (0xDCDA, 0xDCDB, 'the season year word', 'saved', ['1B55:050B']),
    (0xDCDC, 0xDCDF, 'far pointer DS:DCDC', 'fixed', []),
    (0xDCE0, 0xDCE0, 'the league header byte 3 (3 or 2)', 'saved', ['0006:0112']),
    (0xDCE1, 0xDCE1, 'no instruction names it', 'zero', []),
    (0xDCE2, 0xDCE5, 'far pointer DS:DCE2', 'fixed', []),
    (0xDCE6, 0xDD55, 'the seven division names, 16 bytes each, from the league file', 'fixed', []),
    (0xDD56, 0xDD56, 'a flag of the match code', 'run', ['0AB9:86E9', '0AB9:E008']),
    (0xDD57, 0xDD57, 'no instruction names it', 'zero', []),
    (0xDD58, 0xDD5B, 'far pointer to the video memory', 'fixed', ['232A:12C0']),
    (0xDD5C, 0xDD5F, 'far pointer to the working screen buffer', 'fixed', ['232A:12C0']),
    (0xDD60, 0xDD63, 'far pointer to a second screen buffer', 'fixed', []),
    (0xDD64, 0xDD65, 'the text colour word of the screen printers', 'run', ['0006:175A', '01EF:0B1F', '01EF:2FF3', '01EF:3930', '06E8:1B31', '06E8:36EA', '0AB9:8D6F', '1998:045C', '1B55:0EE3', '1B55:0F3B',
                                                               '1B55:1542', '1B55:1BFB', '1B55:2ACF', '1B55:2EFA', '1B55:321F', '1B55:38EF', '1B55:478C', '232A:030C', '232A:041B', '232A:0507', '232A:0A60']),
    (0xDD66, 0xDE05, 'no instruction names it', 'zero', []),
    (0xDE06, 0xDE18, 'the mouse driver state', 'run', ['245A:003B', '245A:00F0', '245A:014E', '245A:031A', '245A:039F']),
    (0xDE19, 0xDE19, 'no instruction names it', 'zero', []),
    (0xDE1A, 0xDE21, 'two video memory pointers', 'fixed', ['24BC:19ED']),
    (0xDE22, 0xDE25, 'far pointer to the screen buffer', 'fixed', []),
    (0xDE26, 0xDE29, 'far pointer to the BIOS tick count', 'fixed', ['24BC:1EEE']),
    (0xDE2A, 0xDE2F, 'no instruction names it', 'zero', []),
    (0xDE30, 0xDE80, 'a constant string[80] (the makers\' notice)', 'fixed', []),
    (0xDE81, 0xDE81, 'no instruction names it', 'zero', []),
    (0xDE82, 0xDE83, 'a word set at start (0x781)', 'fixed', ['24BC:19ED']),
    (0xDE84, 0xDE87, 'far pointer to the generator seed', 'fixed', ['24BC:1EEE']),
    (0xDE88, 0xDE89, 'the key read last', 'run', ['0006:0F7B', '0006:10BF', '0006:14E2', '0006:1B52', '01EF:1D7A', '01EF:3524', '01EF:4743', '06E8:0000', '06E8:3082', '06E8:36EA', '06E8:3B6B', '0AB9:0B53',
                                                  '0AB9:7EF0', '0AB9:ABD9', '0AB9:AD43', '0AB9:B6BD', '0AB9:BD5B', '0AB9:C0A3', '0AB9:C4B3', '0AB9:C4CD', '1998:045C', '1B55:2B43', '1B55:3108', '232A:06E5',
                                                  '232A:0869', '232A:0C5C', '24BC:0C17', '24BC:0CA0']),
    (0xDE8A, 0xDE8B, 'the key read last, kept', 'run', ['0006:14E2', '0AB9:6A7A', '0AB9:AD43', '0AB9:C4B3', '0AB9:C4CD', '24BC:0C17']),
    (0xDE8C, 0xDE8D, 'the key waiting', 'run', ['24BC:098F', '24BC:0AD8', '24BC:0C17', '24BC:0CA0']),
    (0xDE8E, 0xDE8F, 'the count of queued keys', 'run', ['24BC:0C17', '24BC:0C81', '24BC:0CA0']),
    (0xDE90, 0xDEA2, 'the queued keys', 'run', []),
    (0xDEA3, 0xDEF9, 'the keys held down, one byte a scan code (DS:DEA3 + code)', 'run', ['24BC:0AD8']),
    (0xDEFA, 0xDEFD, 'the saved keyboard interrupt vector', 'fixed', []),
    (0xDEFE, 0xDEFF, 'the last scan code from the keyboard interrupt', 'run', ['24BC:0AD8']),
    (0xDF00, 0xDF01, 'the byte count of the last DOS read', 'run', ['24BC:11E1']),
    (0xDF02, 0xDF03, 'the DOS error word', 'run', ['0AB9:0577', '1B55:0C3A', '232A:0869', '24BC:101C', '24BC:116A', '24BC:11E1']),
    (0xDF04, 0xDF05, 'the DOS file handle', 'run', ['0AB9:0577', '232A:0869', '24BC:101C']),
    (0xDF06, 0xDF07, 'no instruction names it', 'zero', []),
    (0xDF08, 0xDF58, 'the name of the file opened last, a string[80]', 'run', []),
    (0xDF59, 0xDFDB, 'no instruction names it', 'zero', []),
    (0xDFDC, 0xE02D, 'a copy of the start directory', 'fixed', []),
    (0xE02E, 0xE07F, 'no instruction names it', 'zero', []),
    (0xE080, 0xE0A1, 'the start directory (a string[67] from DS:E080; its first 34 bytes)', 'fixed', []),
]
_WRITE = re.compile(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*(?:mov|inc|dec|add|sub|and|or|xor|shl|shr|adc|sbb|les|lds|pop|not|neg)\s+(?:byte|word) ptr \[(?:(?:bx|si|di) )?([+-]?) ?(0x[0-9a-f]+)\]')
_SCAN = {}


def direct_writes():
    """{data-segment address: the routines} of every listing instruction that writes memory at a constant data-segment address (alone or with an index register) in DCB9 .. E0A1"""
    if not _SCAN:
        for path in sorted(CODE.glob('*.asm')):
            routine = None
            for line in path.read_text().splitlines():
                if line.startswith('; ---- routine '):
                    routine = line.split()[3]
                    continue
                m = _WRITE.match(line)
                if m:
                    at = int(m.group(2), 16)
                    at = 0x10000 - at if m.group(1) == '-' else at
                    if at == LOW and 'ptr [di' in line:          # DS:DCB9 + i, the array of the clubs held: i is 1 or 2
                        at = LOW + 1
                    if LOW <= at <= HIGH:
                        _SCAN.setdefault(at, set()).add(routine)
    return _SCAN


def callees(roots):
    graph = {}
    for line in (ROOT / 'static/1-0-exe/calls.tsv').read_text().splitlines():
        if not line.startswith(';'):
            caller, callee = line.split('\t')[:2]
            graph.setdefault(caller, []).append(callee)
    seen, todo = set(roots), list(roots)
    while todo:
        for callee in graph.get(todo.pop(), []):
            if callee not in seen:
                seen.add(callee)
                todo.append(callee)
    return seen


def map_problems(parts=PARTS):
    problems, at = [], LOW
    for first, last, name, kind, writers in parts:
        if first != at or last < first:
            problems.append(f'the parts do not join at {at:04X}')
        at = last + 1
        found = set().union(*[direct_writes().get(a, set()) for a in range(first, last + 1)])
        if found != set(writers):
            problems.append(f'{first:04X}-{last:04X}: the listings write it from {sorted(found)}, the map says {sorted(writers)}')
        if kind == 'zero' and found:
            problems.append(f'{first:04X}-{last:04X}: written, but the map calls it zero')
    if at != HIGH + 1:
        problems.append(f'the parts end at {at - 1:04X}')
    after = callees(['01EF:368A', '01EF:23B9'])      # what `291E` runs after it prints the surname (29B9, 29C7): none writes the bytes by a direct address
    late = sorted({r for routines in direct_writes().values() for r in routines} & after)
    if late:
        problems.append(f'called after the surname is printed and writing the bytes: {late}')
    return problems


def part_of(address):
    return next(p for p in PARTS if p[0] <= address <= p[1])


# ---- the cases -------------------------------------------------------------------------------------------------------------------------------------------------------

_BASE = []


def base_state():
    """one random state: the listing's data segment with the ids' bytes random, a random stack and random regions; each case patches copies of it"""
    if not _BASE:
        rng = random.Random(SEED)
        ds = bytearray(ORACLE.LISTING.data_bytes(0, 0x10000))
        ds[LOW:HIGH + 1] = rng.randbytes(HIGH + 1 - LOW)
        for _, (segment, offset, at, _) in ORACLE.REGIONS.items():
            ds[at:at + 4] = struct.pack('<HH', offset, segment)
        _BASE.append((bytes(ds), rng.randbytes(0x10000), {name: rng.randbytes(spec[3]) for name, spec in ORACLE.REGIONS.items()}))
    return _BASE[0]


def place_args(stack, words):
    """the words in the order pushed, from SP0 down; the new SP"""
    sp = ORACLE.SP0
    for word in words:
        sp -= 2
        stack[sp:sp + 2] = (word & 0xFFFF).to_bytes(2, 'little')
    return sp


def state_of(case):
    """(person id, manager, held club): the game record says week 58, the switch on, the manager's entry at its cap, the expectation far above the club's; the club passes the byte at -8"""
    person, manager, club = case
    ds, stack, regions = base_state()
    ds, stack = bytearray(ds), bytearray(stack)
    regions = {name: bytearray(data) for name, data in regions.items()}
    ds[LOW + manager] = club
    game, at = regions['game'], ORACLE.REGIONS['game'][1]
    game[at], game[at + 0xF3] = 0x3A, 1
    game[at + 0x18 + 3 * manager:at + 0x18 + 3 * manager + 3] = bytes([0xFF, 0x14, 0])
    game[at + 3 + 2 * manager:at + 5 + 2 * manager] = struct.pack('<H', person)
    teams, at = regions['teams'], ORACLE.REGIONS['teams'][1] + club * CLUB_BYTES
    teams[at - 8] = 4
    teams[at - CLUB_BYTES + 0x36], teams[at - CLUB_BYTES + 0x37] = 0x11, 0
    return bytes(ds), stack, {name: bytes(data) for name, data in regions.items()}


def cases_of():
    rng = random.Random(SEED + 1)
    return [(person, manager, rng.randrange(1, 177)) for person in range(PEOPLE) for manager in MANAGERS]


_MACHINE, _OUT = [], {}


def machine(case):
    if case not in _OUT:
        if not _MACHINE:
            _MACHINE.append(ORACLE.Machine())
        ds, stack, regions = state_of(case)
        sp = place_args(stack, [case[1]])
        _OUT[case] = _MACHINE[0].run(ds, bytes(stack), sp, regions, LIMIT)
    return _OUT[case]


def compare(case, model=MODEL):
    out = machine(case)
    ds, _, regions = state_of(case)
    after = bytearray(ds)
    after[LOW + case[1]] = 0                                      # `291E` (29BF)
    address, cell, new = model.tail(bytes(after), regions['game'], regions['staff'], case[1])
    staff = bytearray(regions['staff'])
    staff[cell] = new
    problems = []
    if not out['returned'] or out['left'] != [case[1]]:
        problems.append(f'did not reach the leaving screen and return: {out["left"]}')
    if out['reads'][:1] != [address]:
        problems.append(f'reads {out["reads"][:1]}, the rule {address}')
    if out['ds'][:ORACLE.SP0] != bytes(after)[:ORACLE.SP0]:
        problems.append('the data segment differs')
    if out['regions']['staff'] != bytes(staff):
        problems.append('the entries differ')
    if out['regions']['game'] != regions['game'] or out['regions']['teams'] != regions['teams']:
        problems.append('another region changed')
    return problems


def comparison_problems(model=MODEL, cases=None):
    problems = []
    for case in cases_of() if cases is None else cases:
        try:
            found = compare(case, model)
        except (IndexError, ValueError) as error:          # a wrong rule reads or writes outside the bytes
            found = [repr(error)]
        problems += [f'{case}: {p}' for p in found]
        if len(problems) > 5:
            break
    return problems


def outcomes():
    """for every case: (person, manager, the address read, the entry number, the offset in the entries of the byte changed, before, after)"""
    out = []
    for case in cases_of():
        run = machine(case)
        before, after = state_of(case)[2]['staff'], run['regions']['staff']
        changed = [k for k in range(len(before)) if before[k] != after[k]]
        address = run['reads'][0]
        entry = run['ds'][address]
        cell = ORACLE.REGIONS['staff'][1] + 4 * entry + 2
        assert changed in ([], [cell])                                  # a byte 2 is its own new value: nothing differs
        out.append((case[0], case[1], address, entry, cell - ORACLE.REGIONS['staff'][1], before[cell], after[cell]))
    return out


def summary():
    rows = outcomes()
    return {'cases': len(rows), 'ids': PEOPLE, 'managers': list(MANAGERS), 'every_read_is_dcb9_plus_the_id': all(r[2] == LOW + r[0] for r in rows),
            'every_new_byte_is_half_plus_one': all(r[6] == r[5] // 2 + 1 for r in rows), 'outcomes_sha256': hashlib.sha256(json.dumps(rows).encode()).hexdigest()}


# ---- the decoded saves (--record only) -------------------------------------------------------------------------------------------------------------------------------

def decode_saves(cache=ROOT / '.cache'):
    """the human managers of each cached 96 save, decoded values only"""
    layout = _load('save', ROOT / 'tools/data/save.py')
    paths = [cache / 'One-Nil96/SAVE1.1-0'] + sorted(cache.glob('saves/*/SAVE1.1-0'))
    out = []
    for path in paths:
        data, offset, blocks = path.read_bytes(), 0, {}
        for name, size in layout.BLOCKS:
            blocks[name] = data[offset:offset + size]
            offset += size
        game, people, clubs, held = blocks['[DS:D7D2]'], blocks['[DS:DCC8]'], blocks['[DS:D7C2]'], blocks['DS:DCBA']
        managers = []
        for i in range(1, game[3] + 1):
            person = struct.unpack_from('<H', game, 3 + 2 * i)[0]
            club = held[i - 1]
            managers.append({'manager': i, 'person': person, 'held_club': club, 'club_word_of_the_held_club': struct.unpack_from('<H', clubs, club * CLUB_BYTES - 0x16)[0] if club else None,
                             'own_club': people[4 * person], 'own_rating': people[4 * person + 2]})
        out.append({'save': path.parent.name, 'sha256': hashlib.sha256(data).hexdigest()[:16], 'week': game[0], 'count': game[3], 'managers': managers})
    return out


def decode_shipped(cache=ROOT / '.cache'):
    """what a dismissal of the shipped save's manager would read, with each league file's division names"""
    layout = _load('save', ROOT / 'tools/data/save.py')
    data = (cache / 'One-Nil96/SAVE1.1-0').read_bytes()
    offset = 0
    for name, size in layout.BLOCKS:
        if name == '[DS:DCC8]':
            people = data[offset:offset + size]
        if name == '[DS:D7D2]':
            person = struct.unpack_from('<H', data, offset + 5)[0]
        offset += size
    address = LOW + person
    out = {'person': person, 'address': f'DS:{address:04X}', 'division_name': (address - 0xDCE6) // 16, 'character': (address - 0xDCE6) % 16, 'leagues': {}}
    for league in ('ENGL-94', 'ENGL-95', 'ITAL-94', 'SCOT-94'):
        entry = (cache / f'One-Nil96/{league}.DAT').read_bytes()[6 + address - 0xDCE6]
        out['leagues'][league] = {'entry': entry}
    entry = out['leagues']['ENGL-95']['entry']
    record = people[4 * entry:4 * entry + 4]
    out['shipped_entry'] = {'number': entry, 'club': record[0], 'role': record[3], 'rating': record[2], 'rating_after': record[2] // 2 + 1}
    out['own_entry'] = {'number': person, 'rating': people[4 * person + 2], 'rating_after_if_used': people[4 * person + 2] // 2 + 1}
    return out


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    problems = []
    if record['machine'] != summary():
        problems.append('the record of the runs differs from the runs')
    shipped = record['shipped']
    if shipped['address'] != f"DS:{LOW + shipped['person']:04X}":
        problems.append('the shipped address is not DCB9 + the person id')
    if shipped['shipped_entry']['number'] != shipped['leagues']['ENGL-95']['entry']:
        problems.append('the shipped entry is not the ENGL-95 byte')
    for part in ('shipped_entry', 'own_entry'):
        row = shipped[part]
        if row.get('rating_after', row.get('rating_after_if_used')) != row['rating'] // 2 + 1:
            problems.append(f'{part}: the halving is wrong')
    if any(m['person'] != m['held_club'] for s in record['saves'] for m in s['managers']):
        problems.append('a save manager is not person <held club>')
    if record['saves'][0]['managers'][0]['person'] != shipped['person']:
        problems.append('the shipped save differs from the shipped section')
    return problems


def listing_problems():
    return [f'{name} {tag} changed' for name, first, end, tag in PINS if listing_digest(name, first, end) != DIGESTS[tag]]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    if args.record:
        with open(RECORD, 'x') as out:
            json.dump({'task': 'T634', 'edition': '96', 'machine': summary(), 'saves': decode_saves(), 'shipped': decode_shipped()}, out, indent=1)
            out.write('\n')
        print('written', RECORD)
        return 0
    problems = listing_problems() + map_problems() + comparison_problems() + record_problems()
    for problem in problems:
        print(problem)
    if not problems:
        print(f'T634 ok: {len(cases_of())} cases (ids 0..{PEOPLE - 1}, managers 1 and 2), {len(PARTS)} parts from {LOW:04X} to {HIGH:04X}')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
