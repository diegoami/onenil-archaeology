#!/usr/bin/env python3
"""T709 (F701): who wrote the two bytes of a 1AE2 word last. week_chain.py's week again, with a write hook on the slots of the named entries.

    python3 runs/T709/writers.py mNN <sha256> <entry> ...    entries counted from 1 in newgame-mNN-r0001.json; the caller holds .cache/capture.lock

For each named entry: the last writes (address, size, value, CS:IP, SP, BP, the chain of callers, the draw) that touched the slot's two bytes before the entry's
1B34, by the guest's instructions (a Unicorn write hook) and by the harness's own writes (Guest.put: interrupt frames and services). The entry's word, draw and
chain must be the week record's. One record per entry, runs/T709/writers-mNN-eNNNN-r0001.json, as it is reached; the run stops at the last.
"""
import collections
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('t709_chain', HERE / 'week_chain.py')
WC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(WC)
ROOT, OUT, sha = WC.ROOT, WC.OUT, WC.sha
KEPT = 24


UP = 2048      # stack bytes kept above BP at each write, for the chain (walked only when an entry is dumped)


def walk(g, cs, ip, bp, up, depth=16):
    """week_chain.chain on a copy of the stack taken at the write: `up` is SS:[BP] onwards."""
    import listing
    out, base = [], bp
    for _ in range(depth):
        form = listing.frame_form((cs - g.load) & 0xFFFF, ip)
        at = bp - base
        if form is None or not bp or at < 0 or at + 6 > len(up):
            out.append('?')
            break
        word = lambda i: int.from_bytes(up[at + i:at + i + 2], 'little')
        ip, cs, bp = word(2), word(4) if form == 'far' else cs, word(0)
        out.append(g.image_address(cs, ip))
    return out


class Done(Exception):
    pass


def main():
    name, digest, entries = sys.argv[1], sys.argv[2], sorted(int(a) for a in sys.argv[3:])
    week = json.loads((HERE / f'newgame-{name}-r0001.json').read_text())
    import oracle
    import scorers
    import snapshot
    from unicorn import UC_HOOK_MEM_WRITE
    raw = (OUT / f'img/newgame-{name}.1-0').read_bytes()
    assert sha(raw) == digest == week['start_image_sha256'], 'not the image'
    assert scorers.block(raw, '[DS:D7D2]')[0xF2] == 1
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    g, w = o.g, o.w
    ss = week['hits'][0]['ss']
    slots = {n: ss * 16 + week['hits'][n - 1]['slot'] for n in entries}
    rings = {a: collections.deque(maxlen=KEPT) for a in set(slots.values())}
    counts, meta, seen = collections.Counter(), {}, [0]

    def note(address, size, data, by):
        for slot, ring in rings.items():
            if address < slot + 2 and address + size > slot:
                counts[slot] += 1
                ss, bp = g.reg('ss'), g.reg('bp')
                ring.append((by, address - slot, size, data, w.draws - meta.get('draws_at_start', w.draws), g.reg('cs'), g.reg('ip'), g.reg('sp'), bp, ss,
                             g.mem(ss * 16 + bp, min(UP, 0x10000 - bp))))

    def guest_write(uc, access, address, size, value, data):
        note(address, size, f'{value & ((1 << 8 * size) - 1):0{2 * size}x}', 'guest')

    for slot in rings:
        g.mu.hook_add(UC_HOOK_MEM_WRITE, guest_write, begin=slot - 3, end=slot + 1)
    put = g.put

    def harness_put(linear, data):
        data = bytes(data)
        put(linear, data)
        if any(linear < s + 2 and linear + len(data) > s for s in rings):
            s = min(rings, key=lambda s: abs(s - linear))
            cut = data[max(0, s - linear):s + 2 - linear]
            note(max(linear, s), len(cut), cut[::-1].hex(), 'harness')
    g.put = harness_put

    def adds(g_):
        seen[0] += 1
        n = seen[0]
        if n not in slots:
            return
        bp = g.reg('bp')
        value = g.word_at(g.reg('ss') * 16 + ((bp - 4) & 0xFFFF))
        hit = week['hits'][n - 1]
        got = [w.draws - meta['draws_at_start'], value, (bp - 4) & 0xFFFF, WC.chain(g)]
        assert got == [hit['draw'], hit['value'], hit['slot'], hit['chain']], f'entry {n} differs: {got[:3]}'
        assert walk(g, g.reg('cs'), g.reg('ip'), bp, g.mem(g.reg('ss') * 16 + bp, UP)) == WC.chain(g, 16), 'the chain from a copy differs'
        last = [{'by': by, 'offset_from_slot': off, 'size': size, 'data': data, 'draw': draw, 'at': g.image_address(cs, ip), 'sp': sp, 'bp': b, 'ss': s_, 'chain': walk(g, cs, ip, b, up)}
                for by, off, size, data, draw, cs, ip, sp, b, s_, up in rings[slots[n]]]
        record = {'schema': 'onenil-arch/t709-writers/1', 'image': name, 'start_image_sha256': digest, 'entry': n, 'draw': hit['draw'], 'value': value, 'slot': hit['slot'], 'ss': g.reg('ss'),
                  'writes_of_the_slot_so_far': counts[slots[n]], 'last_writes': last,
                  'harness': {p: sha((ROOT / p).read_bytes()) for p in ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py', 'runs/T709/week_chain.py', 'runs/T709/writers.py')}}
        with open(HERE / f'writers-{name}-e{n:04d}-r0001.json', 'x') as f:
            f.write(json.dumps(record, separators=(',', ':')) + '\n')
        print('entry', n, 'value', value, 'writes', counts[slots[n]], flush=True)
        if n == entries[-1]:
            raise Done

    g.code_hook('0AB9:1B34', adds)
    path = OUT / f'writers-{name}-{entries[0]}.pkl.gz'
    assert not path.exists()
    try:
        snapshot.run_week(o, path, {}, {}, extra={}, every=10**9, source=sha(raw), into=meta)
    except Done:
        print('done', flush=True)
        return 0
    raise SystemExit('the week ended before the last entry')


if __name__ == '__main__':
    raise SystemExit(main())
