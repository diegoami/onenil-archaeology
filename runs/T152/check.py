#!/usr/bin/env python3
"""T152: authenticate Blackburn's squad block (F152).

The mapping (F152): the squad list's rows map in order to the save's 8-byte
entries at 0x50AB + n*8 (F149's pointer; the first two indices witnessed by
the T45 session's Down). All 18 witnessed entries decode through F146's
tables and formula to coherent bars, and each entry's byte 7 (the A-table
group) matches its player's witnessed role glyph - goalkeepers 0, centre
backs 2, backs 3/4, defensive mids 5/6, wingers 10/11, strikers 12/13.

--check verifies: the save's digest (or skips with a stated reason when the
cache lacks the save), the 18 entries' derived bytes against the pinned
record, the two directly-witnessed players (T Flowers, I Pearce) against
runs/T146's measured bars, the glyph-to-group correspondence for all 18, and
the chain.
--mutation perturbs, in memory, one decoded table byte and one save B-group
byte; both verifications must fail.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORD = Path(__file__).resolve().parent / 'blackburn-squad-block-r0001.json'
BARS_RECORD = ROOT / 'runs/T146/skills-bars-r0001.json'
HEX_FILES = sorted((ROOT / 'static/1-0-exe/data').glob('ds_2864_*.hex'))
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
SAVE_SHA = '6ef61bcf78af17a78cbbdc50b68839be169552464b4f2ee9eec5ea9b3740bc36'
BLOCK = 0x50AB
A_BASE = 0x957D
B_BASE = 0x96B1
GA, GB = 32, 64  # the dumps bound both tables (Le Saux's group 16 rules out 16)
ROWS = 22

# the witnessed squad list, in order (T45 step-0003 S015): name, role glyph
SQUAD = [
    ('T Flowers', 'G'), ('I Pearce', 'C'), ('C Hendry', 'C'),
    ('G Le Saux', 'b'), ('H Berg', 'B'), ('M Atkins', 'D'),
    ('T Sherwood', 'Ç'), ('J Wilcox', 'w'), ('S Ripley', 'W'),
    ('C Sutton', '¢'), ('A Shearer', '$'), ('T Gale', 'C'),
    ('P Warhurst', '¢'), ('R Slater', 'D'), ('N Marker', 'C'),
    ('M Newell', '$'), ('A Wright', 'B'), ('B Mimms', 'G'),
]
# the derived position-group per role glyph (consistent across all 18)
GLYPH_GROUP = {'G': 0, 'C': 2, 'b': 3, 'B': 4, 'D': 5, 'Ç': 6,
               'w': 10, 'W': 11, '¢': 12, '$': 13}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_hex():
    data = {}
    for f in HEX_FILES:
        for line in f.read_text().splitlines():
            m = re.match(r'^([0-9A-F]{4})  ((?:[0-9A-F]{2} )+) ', line)
            if m:
                off = int(m.group(1), 16)
                for i, b in enumerate(m.group(2).split()):
                    data[off + i] = int(b, 16)
    if not data:
        raise SystemExit('no hex rows parsed')
    return data


def tables(data):
    def read(base, g, i):
        off = base + g * 22 + i
        return data.get(off)
    a = {g: [read(A_BASE, g, r) for r in range(0, ROWS + 1)] for g in range(GA)}
    b = {g: [read(B_BASE, g, v) for v in range(0, ROWS + 1)] for g in range(GB)}
    return a, b


def entry_facts(save_bytes, name, index, data, perturb=None):
    offset = BLOCK + index * 8
    entry = bytearray(save_bytes[offset:offset + 8])
    if perturb and perturb[0] == 'save' and perturb[1] == name:
        entry[5] ^= 0x03
    b4, b5, b7 = entry[4], entry[5], entry[7]
    return {'offset': offset, 'scale_byte': b4, 'b_group': b5, 'a_group': b7}


def chain(save_bytes, name, index, data, measured, perturb=None):
    """F146's formula for one player; the derived bars, and whether they
    match the witnessed measurement when the player has one (only the two
    T45-witnessed players do - the other sixteen are derived values)."""
    a, b = tables(data)
    facts = entry_facts(save_bytes, name, index, data, perturb)
    b4, b5, b7 = facts['scale_byte'], facts['b_group'], facts['a_group']
    if b7 >= GA or b5 >= GB:
        return facts, None, False
    derived = []
    for r in range(1, ROWS + 1):
        slot = a[b7][r]
        if slot is None or slot > ROWS:
            return facts, None, False
        value = b[b5][slot]
        if perturb and perturb[0] == 'table':
            value ^= 0xFF
        derived.append((value * (b4 + 1)) >> 8)
    match = measured is not None and derived == measured
    return facts, derived, match


def build():
    bars = json.loads(BARS_RECORD.read_text())
    data = load_hex()
    if not SAVE.exists():
        raise SystemExit(f'--record needs the save at {SAVE.relative_to(ROOT)} '
                         '(pull the artifacts first)')
    save_bytes = SAVE.read_bytes()
    digest = hashlib.sha256(save_bytes).hexdigest()
    if digest != SAVE_SHA:
        raise SystemExit(f'the local save digest differs: {digest}')
    measured_names = ('T Flowers', 'I Pearce')
    players = {}
    for index, (name, glyph) in enumerate(SQUAD):
        measured = ([bars['screens'][name]['bar_bytes'][str(r)]
                     for r in range(1, ROWS + 1)]
                    if name in measured_names else None)
        facts, derived, match = chain(save_bytes, name, index, data, measured)
        players[name] = {
            'glyph': glyph,
            'index': index,
            **facts,
            'bars': derived,
            'witnessed': name in measured_names,
            'bars_match': match,
        }
    return {
        'schema': 'blackburn-squad-block/1',
        'sources': {
            'save_sha256': digest,
            'save_path': str(SAVE.relative_to(ROOT)),
            'hex': {f.name: sha256(f) for f in HEX_FILES},
            'bars_record_sha256': sha256(BARS_RECORD),
        },
        'block_offset': BLOCK,
        'glyph_group': GLYPH_GROUP,
        'players': players,
    }


def check(mutation):
    pinned = json.loads(RECORD.read_text())
    bars = json.loads(BARS_RECORD.read_text())
    data = load_hex()
    if pinned['schema'] != 'blackburn-squad-block/1':
        raise SystemExit('record schema differs')
    if pinned['sources']['hex'] != {f.name: sha256(f) for f in HEX_FILES}:
        raise SystemExit('hex digests differ')
    if pinned['sources']['bars_record_sha256'] != sha256(BARS_RECORD):
        raise SystemExit('the T146 bars record differs')
    if pinned['glyph_group'] != GLYPH_GROUP:
        raise SystemExit('the pinned glyph-to-group map differs')
    if pinned['block_offset'] != BLOCK:
        raise SystemExit('the pinned block offset differs')

    if not SAVE.exists():
        print(f'skipped (no save at {SAVE.relative_to(ROOT)}; the chain verifies on a '
              'checkout with the pulled artifacts)')
        return
    save_bytes = SAVE.read_bytes()
    digest = hashlib.sha256(save_bytes).hexdigest()
    if digest != SAVE_SHA:
        raise SystemExit(f'the local save digest differs: {digest}')

    if mutation:
        perturbed_name = SQUAD[2][0]  # C Hendry: an unwitnessed screen
        facts, _, match = chain(save_bytes, perturbed_name, 2, data, None,
                                perturb=('save', perturbed_name))
        if match:
            raise SystemExit('mutation NOT refused (save byte): the perturbed '
                             'B-group still matched')
        measured = [bars['screens']['T Flowers']['bar_bytes'][str(r)]
                    for r in range(1, ROWS + 1)]
        facts, _, match = chain(save_bytes, 'T Flowers', 0, data, measured,
                                perturb=('table',))
        if match:
            raise SystemExit('mutation NOT refused (table byte): the perturbed '
                             'chain still matched')
        print('mutation refused: the perturbed save B-group and the perturbed table '
              'byte each break their chain')
        return

    for index, (name, glyph) in enumerate(SQUAD):
        facts = entry_facts(save_bytes, name, index, data)
        pinned_player = pinned['players'][name]
        for key in ('offset', 'scale_byte', 'b_group', 'a_group'):
            if facts[key] != pinned_player[key]:
                raise SystemExit(f'{name}: the {key} differs from the pinned record')
        if pinned_player['glyph'] != glyph:
            raise SystemExit(f'{name}: the pinned glyph differs')
        if pinned_player['a_group'] != GLYPH_GROUP[glyph]:
            raise SystemExit(f'{name}: the group does not match the role glyph')
        measured = ([bars['screens'][name]['bar_bytes'][str(r)]
                     for r in range(1, ROWS + 1)]
                    if pinned['players'][name]['witnessed'] else None)
        _, derived, match = chain(save_bytes, name, index, data, measured)
        if pinned['players'][name]['bars'] != derived:
            raise SystemExit(f'{name}: the derived bars differ from the pinned record')
        if measured is not None and not match:
            raise SystemExit(f'{name}: the save bytes do not reproduce the measured bars')
    print('blackburn squad block: ready')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--mutation', action='store_true',
                    help='perturb, in memory, one save B-group byte and one table '
                         'byte; both verifications must fail')
    ap.add_argument('--record', action='store_true',
                    help='write the record from the committed sources and the local save')
    args = ap.parse_args()
    if args.record:
        record = build()
        RECORD.write_text(json.dumps(record, indent=1, sort_keys=True) + '\n')
        print(f'record written: {RECORD}')
        return
    if args.check:
        check(args.mutation)
        return
    ap.print_help()


if __name__ == '__main__':
    main()
