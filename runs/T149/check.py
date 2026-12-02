#!/usr/bin/env python3
"""T149: authenticate the skills records' save block (F149).

The chain (F149): the initializer (2317:0000) loads [0xD7BA] from arg 0x7A88
through 24BC:1485, which stores a far pointer into the loaded save image -
the skills draw reads the save's own bytes. The shipped save the T45 session
used (sha256 6ef61bcf..., digested in runs/T45/session-r0001/session.json)
holds the two witnessed players' 8-byte entries adjacent in the file at
0x50AB (T Flowers) and 0x50B3 (I Pearce), and the file bytes through F146's
tables and formula reproduce every measured bar of runs/T146.

--check verifies: the save's digest (or skips with a stated reason when the
cache lacks the save), the two offsets' scale/group bytes against the pinned
record, and F146's formula against runs/T146's measured bars.
--mutation perturbs, in memory, each player's B-group byte and one decoded
table byte on the verified chain; every perturbation must break the chain.
The scale byte's low bits are absorbed by the >>8 truncation (F146's
witnessed quantisation ranges) and are therefore not mutation targets.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORD = Path(__file__).resolve().parent / 'skills-save-block-r0001.json'
BARS_RECORD = ROOT / 'runs/T146/skills-bars-r0001.json'
HEX_FILES = sorted((ROOT / 'static/1-0-exe/data').glob('ds_2864_*.hex'))
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
SAVE_SHA = '6ef61bcf78af17a78cbbdc50b68839be169552464b4f2ee9eec5ea9b3740bc36'
BLOCK = 0x50AB  # the file offset of the squad block's first witnessed entry
PLAYERS = [('T Flowers', 0), ('I Pearce', 8)]
A_BASE = 0x957D
B_BASE = 0x96B1
GROUPS = 16
ROWS = 22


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
    a = {g: {r: data[A_BASE + g * 22 + r] for r in range(1, ROWS + 1)} for g in range(GROUPS)}
    b = {g: {v: data[B_BASE + g * 22 + v] for v in range(0, ROWS + 1)} for g in range(GROUPS)}
    return a, b


def entry_facts(save_bytes, name, step):
    """The derived values of one entry - the raw bytes stay out of git."""
    offset = BLOCK + step
    entry = save_bytes[offset:offset + 8]
    return {
        'offset': offset,
        'scale_byte': entry[4],
        'b_group': entry[5],
        'a_group': entry[7],
    }


def chain(save_bytes, data, bars, perturb=None):
    """F146's formula over the save bytes; per player, whether the derived
    bars match runs/T146's measurements. `perturb` breaks the chain in
    memory: ('save', player) flips that player's scale byte; ('table',)
    perturbs one decoded table byte."""
    a, b = tables(data)
    out = {}
    for name, step in PLAYERS:
        offset = BLOCK + step
        entry = bytearray(save_bytes[offset:offset + 8])
        if perturb and perturb[0] == 'save' and perturb[1] == name:
            entry[4] ^= 0x01
        b4, b5, b7 = entry[4], entry[5], entry[7]
        measured = [bars['screens'][name]['bar_bytes'][str(r)] for r in range(1, ROWS + 1)]
        derived = []
        for r in range(1, ROWS + 1):
            slot = a[b7][r]
            if slot > ROWS:
                derived.append(None)
                continue
            value = b[b5][slot]
            if perturb and perturb[0] == 'table':
                value ^= 0xFF
            derived.append((value * (b4 + 1)) >> 8)
        out[name] = {'bars_match': derived == measured}
    return out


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
    players = {}
    for name, step in PLAYERS:
        facts = entry_facts(save_bytes, name, step)
        players[name] = facts
        chain_facts = chain(save_bytes, data, bars)
        if not chain_facts[name]['bars_match']:
            raise SystemExit(f'{name}: the save bytes do not reproduce the measured bars')
    return {
        'schema': 'skills-save-block/1',
        'sources': {
            'save_sha256': digest,
            'save_path': str(SAVE.relative_to(ROOT)),
            'hex': {f.name: sha256(f) for f in HEX_FILES},
            'bars_record_sha256': sha256(BARS_RECORD),
        },
        'block_offset': BLOCK,
        'players': players,
    }


def check(mutation):
    pinned = json.loads(RECORD.read_text())
    bars = json.loads(BARS_RECORD.read_text())
    data = load_hex()
    if pinned['schema'] != 'skills-save-block/1':
        raise SystemExit('record schema differs')
    if pinned['sources']['hex'] != {f.name: sha256(f) for f in HEX_FILES}:
        raise SystemExit('hex digests differ')
    if pinned['sources']['bars_record_sha256'] != sha256(BARS_RECORD):
        raise SystemExit('the T146 bars record differs')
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
        # the scale byte's low bits are absorbed by the >>8 truncation (the
        # witnessed quantisation ranges: F146) - the observable perturbations
        # are the B-group selector and one decoded table byte
        for name, step in PLAYERS:
            offset = BLOCK + step
            perturbed = bytearray(save_bytes)
            perturbed[offset + 5] ^= 0x03  # a valid but wrong B-group for both witnesses
            facts = chain(bytes(perturbed), data, bars)
            if facts[name]['bars_match']:
                raise SystemExit(f'mutation NOT refused (save byte, {name}): the '
                                 'perturbed B-group still matched the measured bars')
        facts = chain(save_bytes, data, bars, perturb=('table',))
        if any(f['bars_match'] for f in facts.values()):
            raise SystemExit('mutation NOT refused (table byte): a perturbed chain '
                             'still matched the measured bars')
        print('mutation refused: each player\'s perturbed B-group byte and the perturbed '
              'table byte each break the witnessed chain')
        return

    for name, step in PLAYERS:
        facts = entry_facts(save_bytes, name, step)
        pinned_player = pinned['players'][name]
        for key in ('offset', 'scale_byte', 'b_group', 'a_group'):
            if facts[key] != pinned_player[key]:
                raise SystemExit(f'{name}: the {key} differs from the pinned record')
    facts = chain(save_bytes, data, bars)
    for name, fact in facts.items():
        if not fact['bars_match']:
            raise SystemExit(f'{name}: the save bytes do not reproduce the measured bars')
    print('skills save block: ready')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--mutation', action='store_true',
                    help='perturb, in memory, each player\'s B-group byte and one table '
                         'byte; every perturbation must break the chain')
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
