#!/usr/bin/env python3
"""T245: the committed run of the original's seasonal history viewer (F241): the record and its screenshots.

    python3 runs/T245/check.py --check

The record `viewer-r0001.json` holds the digests of the four screenshots of `run-r0001/` and what they show (written by hand from them);
this checks the files against the digests, that they are PNGs of the emulator's size, that the first Escape of the viewer gives the list
again (the first and third screenshots are the same image), that the viewer and the final menu are other images, and the shape of the record.
"""
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECORD = HERE / 'viewer-r0001.json'
SHOTS = ['01-history-list.png', '02-viewer.png', '03-after-escape-1.png', '04-after-escape-2.png']
SIZE = (720, 400)               # the emulator's screenshot of the 80x25 text screen
CRAFTED_WEEK = (144042, 0x39)   # byte 0 of the week-state record in the saved game, one week before the season's end (F240)


def png_size(data):
    if not data.startswith(b'\x89PNG\r\n\x1a\n') or not data.endswith(b'IEND\xaeB`\x82'):
        return None
    return struct.unpack('>II', data[16:24])


def errors(record, directory):
    errs = []
    if sorted(record['shots']) != SHOTS:
        return ['the screenshots listed are not the four of the run']
    if (record['crafted_save']['week_byte_offset'], record['crafted_save']['value']) != CRAFTED_WEEK:
        errs.append('crafted save')
    digests = {}
    for name in SHOTS:
        data = (directory / name).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        digests[name] = digest
        if digest != record['shots'][name]['sha256'] or len(data) != record['shots'][name]['bytes']:
            errs.append(f'{name}: digest')
        if png_size(data) != SIZE:
            errs.append(f'{name}: not a {SIZE} PNG')
    if digests[SHOTS[0]] != digests[SHOTS[2]]:
        errs.append('the first Escape does not give the list again')
    if len({digests[SHOTS[0]], digests[SHOTS[1]], digests[SHOTS[3]]}) != 3:
        errs.append('the list, the viewer and the menu are not three images')
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.parse_args()
    record = json.loads(RECORD.read_text())
    errs = errors(record, HERE / record['run'])
    if errs:
        raise SystemExit('T245 FAILED:\n  ' + '\n  '.join(errs))
    print('T245 ok: 4 screenshots match the record; the viewer gives the list back, then the current game')


if __name__ == '__main__':
    sys.exit(main())
