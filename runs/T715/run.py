#!/usr/bin/env python3
"""T715: row 25 of the team screen when PLAY GAME is refused (0AB9:D29E), as the original draws it.

    flock .cache/capture.lock python3 -B runs/T715/run.py <start image> <record.json>

Needs the originals. Plays the start image's week with the oracle's usual keys and no team policy, so it stops at
the refusal. The record holds counts, attributes and digests; the line names a club and is not written.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'runtime' / 'emul')]
import oracle  # noqa: E402

VIDEO, ROW, COLS = 0xB800, 24, 80


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    raw, out = Path(sys.argv[1]).read_bytes(), Path(sys.argv[2])
    if out.exists():
        raise SystemExit(f'{out} exists: a new run is a new file')
    o = oracle.Oracle(raw)
    try:
        o.week()
    except oracle.NeedsInput as error:
        refusal = str(error)
    else:
        raise SystemExit('no refusal met')
    g = o.g
    ds = lambda off, n=1: int.from_bytes(g.mem(g.DS * 16 + off, n), 'little')  # noqa: E731
    assert ds(0xA528, 2) == VIDEO
    row = bytes(g.mem(VIDEO * 16 + ROW * COLS * 2, COLS * 2))
    chars, attributes = row[0::2], row[1::2]
    text = chars.decode('cp437')
    keys = [e.get('action') for e in o.w.events if e['kind'] == 'screen']
    record = {
        'schema': 'onenil-arch/t715-refusal-row/1', 'start_image_sha256': sha(raw), 'team_policy': None, 'draws': o.w.draws,
        'answers_before_the_refusal': keys,
        'refusal': 'ineligible player in the first team' if 'ineligible player' in refusal else 'insufficient players',
        'row': 25, 'blanks_before': len(text) - len(text.lstrip()), 'text_length': len(text.strip()),
        'blanks_after': len(text) - len(text.rstrip()), 'attributes': sorted(set(attributes)),
        'row_sha256': sha(row), 'characters_sha256': sha(chars),
        'ds': {'E0DE': ds(0xE0DE), 'E0DC': ds(0xE0DC, 2), 'A334': ds(0xA334)},
    }
    out.write_text(json.dumps(record, indent=1) + '\n')
    print(json.dumps(record))


if __name__ == '__main__':
    main()
