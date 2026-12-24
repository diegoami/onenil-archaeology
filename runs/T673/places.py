#!/usr/bin/env python3
"""T673: which clubs stand where. No emulator: it reads the private league file and saves and writes counts and the
decoded country numbers and `+36h` bytes to places-rNNNN.json (append-only)."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'tools/data'))
import save  # noqa: E402

SAVES = ('new-season', 'league8', 'pre-league28')
COUNTRIES = 2934                                    # `[DS:D7B6]` in the league file (F03 R07), 176 bytes


def main():
    league = (ROOT / '.cache/One-Nil96/ENGL-95.DAT').read_bytes()
    country = league[COUNTRIES:COUNTRIES + 176]
    offsets, at = {}, 0
    for destination, size in save.BLOCKS:
        offsets[destination] = at
        at += size
    record = {'schema': 'onenil-arch/t673-places/1', 'league_sha256': hashlib.sha256(league).hexdigest(),
              'league_country': league[0], 'clubs_abroad': sum(c != league[0] for c in country), 'saves': {}}
    for name in SAVES:
        raw = (ROOT / '.cache/saves' / name / 'SAVE1.1-0').read_bytes()
        places = raw[offsets['DS:D7D6']:][:176]
        clubs = raw[offsets['[DS:D7C2]']:]
        rows = [(country[c - 1] != raw[0], clubs[62 * (c - 1) + 0x36]) for c in places]
        record['saves'][name] = {
            'sha256': hashlib.sha256(raw).hexdigest(),
            'places_1_16': [[int(abroad), level] for abroad, level in rows[:16]],
            'abroad_17_80': sum(abroad for abroad, _ in rows[16:80]),
            '36h_81_176': sorted({level for _, level in rows[80:]})}
    n = 1
    while (HERE / f'places-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'places-r{n:04d}.json', 'x') as out:
        json.dump(record, out, separators=(',', ':'))
        out.write('\n')


if __name__ == '__main__':
    main()
