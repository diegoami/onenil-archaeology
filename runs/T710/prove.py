#!/usr/bin/env python3
"""T710 (F702): every write of `DS:DD3B` while the season's last two weeks are played with the manager dismissed, and what `01EF:2A94` reads.

    python3 runs/T710/prove.py      from T619's week-56 image (runs/T619/continue.py's two calls); takes .cache/capture.lock; writes runs/T710/writes-r0001.json
"""
import fcntl
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]


def main():
    import oracle
    import unicorn
    from unicorn import x86_const as X
    path = HERE / 'writes-r0001.json'
    assert not path.exists(), 'records are never overwritten (rule 13)'
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    raw = (ROOT / '.cache/oracle/T619/images/week-56-56.1-0').read_bytes()
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    g, w = o.g, o.w
    at = g.DS * 16 + 0xDD3B
    writes, reads = [], []
    start_byte = g.rd(0xDD3B, 1)

    def written(uc, access, address, size, value, _):
        writes.append({'pc': g.image_address(uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)), 'week': g.rd(0xD7D2 and 0, 0) if False else None, 'size': size, 'value': value, 'draws': w.draws})
    g.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, written, None, at, at)

    def dismissal(g_):
        person = g.reg('di')
        reads.append({'week': o.image()[oracle.WEEK], 'person': person, 'address': f'DS:{0xDCB9 + person:04X}', 'byte': g.rd(0xDCB9 + person, 1), 'writes_before': len(writes), 'draws': w.draws})
    g.code_hook('01EF:2A94', dismissal)
    calls = []
    for _ in range(2):
        before = o.image()[oracle.WEEK]
        o.week()
        calls.append({'week_before': before, 'week_after': o.image()[oracle.WEEK], 'image_sha256': hashlib.sha256(o.image()).hexdigest(), 'byte_after': g.rd(0xDD3B, 1)})
    record = {'task': 'T710', 'start_image_sha256': hashlib.sha256(raw).hexdigest(), 'byte_at_start': start_byte, 'writes': writes, 'at_2A94': reads, 'calls': calls}
    for x in record['writes']:
        x.pop('week')
    path.write_text(json.dumps(record, separators=(',', ':')) + '\n')
    print(json.dumps(record))


if __name__ == '__main__':
    main()
