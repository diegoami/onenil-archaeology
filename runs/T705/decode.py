#!/usr/bin/env python3
"""T705 (F698): what each watched week was, read from the start and end images' own bytes.

    python3 runs/T705/decode.py OUT.json [NN...]     needs .cache/oracle/T705/week-NN.1-0 and out-week-NN.1-0; refuses to overwrite

Per week: the calendar entry of the human's club and of its opponent before and after, both result bytes, both league-table rows
before and after, and the two clubs' players whose status byte (15-byte row +11, F624) carries booked, sent off or suspended before or after.
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'runs/T478'))
import scorers

CACHE = ROOT / '.cache/oracle/T705'
WEEK = 144042
CLUB = 130


def calendar(img, club, w):
    return list(scorers.block(img, '[DS:D7CA]')[174 * (club - 1) + 3 * w:174 * (club - 1) + 3 * w + 3])


def result(img, club, w):
    return scorers.block(img, '[DS:D7CE]')[58 * (club - 1) + w]


def row(img, club):
    r = scorers.block(img, '[DS:D7C6]')[12 * (club - 1):12 * club]
    return list(r[:8]) + list(struct.unpack('<2H', r[8:]))


def marks(start, end, club):
    """[id, status byte before, after] for the club's players whose booked (bit 4), sent-off (bit 5) or suspended (bit 7) bits are set either side."""
    out = []
    for _, ident in scorers.places(start, club):
        a, b = (scorers.block(i, '[DS:D7BE]')[15 * ident + 11] for i in (start, end))
        if (a | b) & 0xB0:
            out.append([ident, a, b])
    return out


def week(n):
    start = (CACHE / f'week-{n:02d}.1-0').read_bytes()
    end = (CACHE / f'out-week-{n:02d}.1-0').read_bytes()
    record = json.loads((HERE / f'week-{n:02d}-r0001.json').read_text())
    assert hashlib.sha256(start).hexdigest() == record['start_image_sha256']
    assert hashlib.sha256(end).hexdigest() == record['image_sha256']
    w = start[WEEK]
    mine = calendar(start, CLUB, w)
    other = mine[1]
    doc = {'week': n, 'start_image_sha256': record['start_image_sha256'], 'end_image_sha256': record['image_sha256'],
           'club': CLUB, 'before': mine, 'after': calendar(end, CLUB, w), 'result_byte': result(end, CLUB, w),
           'row_before': row(start, CLUB), 'row_after': row(end, CLUB), 'marks': marks(start, end, CLUB), 'opponent': None, 'others': []}
    if other:
        doc['opponent'] = {'club': other, 'before': calendar(start, other, w), 'after': calendar(end, other, w), 'result_byte': result(end, other, w),
                           'row_before': row(start, other), 'row_after': row(end, other), 'marks': marks(start, end, other)}
    else:
        for c in range(1, 177):
            e = calendar(start, c, w)
            if e[1]:
                doc['others'].append({'club': c, 'before': e, 'after': calendar(end, c, w), 'result_byte': result(end, c, w)})
    return doc


def main():
    out = Path(sys.argv[1])
    assert not out.exists(), 'a record is never overwritten'
    weeks = [int(a) for a in sys.argv[2:]] or sorted(int(p.name[5:7]) for p in HERE.glob('week-*-r0001.json'))
    out.write_text(json.dumps({'task': 'T705', 'weeks': [week(n) for n in weeks]}, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    main()
