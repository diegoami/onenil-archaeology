#!/usr/bin/env python3
"""T619: one week captured both ways (emulated delays and the shortcut): the same draws, image and draw sequence?

    python3 runs/T619/compare.py WEEK SERIES        # .cache/oracle/T619/week-NN.json.gz against .cache/oracle/T619/SERIES/week-NN.json.gz

Prints `equal` or the first difference.
"""
import gzip
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / '.cache/oracle/T619'


def sequence(doc):
    """each draw as (its callers, n)"""
    return [(tuple(doc['chains'][i]), n) for i, n in doc['draw_chain_n']]


def difference(a, b):
    x, y = sequence(a), sequence(b)
    for i, (p, q) in enumerate(zip(x, y)):
        if p != q:
            return f'draw {i} differs: {p} != {q}'
    if len(x) != len(y):
        return f'{len(x)} draws != {len(y)} draws, the first {min(len(x), len(y))} equal'
    if a['image_sha256'] != b['image_sha256']:
        return f"images differ: {a['image_sha256']} != {b['image_sha256']}"
    return None


def main():
    week, series = int(sys.argv[1]), sys.argv[2]
    a, b = (json.load(gzip.open(d / f'week-{week:02d}.json.gz')) for d in (OUT, OUT / series))
    found = difference(a, b)
    print(f'week {week}: ' + (found or f"equal: {a['draws']} draws, image {a['image_sha256']}, the draw sequence"))
    sys.exit(1 if found else 0)


if __name__ == '__main__':
    main()
