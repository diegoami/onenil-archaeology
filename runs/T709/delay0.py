#!/usr/bin/env python3
"""T709 (F701): week 1 of new game m93, watched, with ONE declared change, up to the first entry of 2BDF by way A (5D4D).

    python3 runs/T709/delay0.py            the caller holds .cache/capture.lock (or shares it with this session's other replay)

The change: the byte [DS:D7D2]+2 (the watched match's speed) is set to 0 after the load, before the week is started; every write of it is logged. Entries of 1AE2
through 1B34 are recorded as in week_chain.py. Write hooks (writers.py's) sit on the way-A slots of the first and second half; the last writers of the low and of the
high byte are given. The run stops at the first 2BDF entry by 5D4D, or at draw 60,000. Record: runs/T709/delay0-m93-r0001.json.
"""
import collections
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('t709_writers', HERE / 'writers.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
WC, ROOT, OUT, sha, walk, UP = W.WC, W.ROOT, W.OUT, W.sha, W.walk, W.UP
DIGEST = '21d827b741a93d224626c602f8b081f0bdbf6541d26b84691cd9b513a3d02e69'
SLOTS, LIMIT, KEPT = (15950, 15944), 60000, 24


class Stop(Exception):
    pass


def main():
    import oracle
    import scorers
    import snapshot
    from unicorn import UC_HOOK_MEM_WRITE
    raw = (OUT / 'img/newgame-m93.1-0').read_bytes()
    assert sha(raw) == DIGEST
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    g, w = o.g, o.w
    speed = g.far(0xD7D2) + 2
    before = g.mem(speed, 1)[0]
    assert before == scorers.block(raw, '[DS:D7D2]')[2]
    g.put(speed, b'\0')
    ss = 16447
    rings = {ss * 16 + s: collections.deque(maxlen=KEPT) for s in SLOTS}
    counts, meta, hits, speed_writes = collections.Counter(), {}, [], []
    keep = {'calls': 0, 'r': None, 'push': None, 'previous': None}

    def draws():
        return w.draws - meta.get('draws_at_start', w.draws)

    def note(address, size, data, by):
        for slot, ring in rings.items():
            if address < slot + 2 and address + size > slot:
                counts[slot] += 1
                s_, bp = g.reg('ss'), g.reg('bp')
                ring.append((by, address - slot, size, data, draws(), g.reg('cs'), g.reg('ip'), g.reg('sp'), bp, s_, g.mem(s_ * 16 + bp, min(UP, 0x10000 - bp))))

    def guest_write(uc, access, address, size, value, data):
        note(address, size, f'{value & ((1 << 8 * size) - 1):0{2 * size}x}', 'guest')

    for slot in rings:
        g.mu.hook_add(UC_HOOK_MEM_WRITE, guest_write, begin=slot - 3, end=slot + 1)

    def speed_written(uc, access, address, size, value, data):
        if address <= speed < address + size:
            speed_writes.append({'draw': draws(), 'at': g.where(), 'size': size, 'value': value, 'by': 'guest'})
    g.mu.hook_add(UC_HOOK_MEM_WRITE, speed_written, begin=speed - 3, end=speed)
    put = g.put

    def harness_put(linear, data):
        data = bytes(data)
        put(linear, data)
        if linear <= speed < linear + len(data):
            speed_writes.append({'draw': draws(), 'at': g.where(), 'value': data[speed - linear], 'by': 'harness'})
        for s in rings:
            if linear < s + 2 and linear + len(data) > s:
                cut = data[max(0, s - linear):s + 2 - linear]
                note(max(linear, s), len(cut), cut[::-1].hex(), 'harness')
    g.put = harness_put

    def word(off):
        return int.from_bytes(g.mem(g.reg('ss') * 16 + (off & 0xFFFF), 2), 'little')

    def entry(g_):
        keep['calls'] += 1

    def drawn(g_):
        keep['r'] = g.reg('ax')

    def pushed(g_):
        keep['push'] = [(g.reg('sp') - 2) & 0xFFFF, g.reg('di')]

    def done(g_):
        keep['previous'] = {'from': f"{word(g.reg('bp') + 2):04X}", 's': word(g.reg('bp') - 6), 'result': word(g.reg('bp') - 2),
                            'slot_s': (g.reg('bp') - 6) & 0xFFFF, 'slot_result': (g.reg('bp') - 2) & 0xFFFF}

    def adds(g_):
        bp, frames = g.reg('bp'), []
        up = bp
        for _ in range(4):
            frames.append(f'{word(up + 2):04X}')
            up = word(up)
        hits.append({'chain': WC.chain(g), 'draw': draws(), 'from': frames[0], 'above': frames[1:], 'slot': (bp - 4) & 0xFFFF, 'value': word(bp - 4), 'r_of_1BD6': keep['r'],
                     'last_1F33_push': keep['push'], 'previous_call': keep['previous'], 'cs': g.reg('cs'), 'ss': g.reg('ss'), 'sp_bp': bp,
                     'segments': {f'{a:04X}': g.rd(a + 2) for a in (0xD7BA, 0xD7BE, 0xD7C2, 0xD7CA, 0xD7CE, 0xD7D2)}})
        h = hits[-1]
        if h['from'] == '2BDF' and '0AB9:5D50' in h['chain']:
            finish(h)
            raise Stop

    def finish(h):
        record = {'schema': 'onenil-arch/t709-delay0/1', 'image': 'm93', 'start_image_sha256': DIGEST, 'declared_change': {'byte': '[DS:D7D2]+2', 'from': before, 'to': 0},
                  'speed_writes': speed_writes, 'speed_at_end': g.mem(speed, 1)[0], 'entry': len(hits) if h else None, 'stopped_at_draw': draws(), 'calls_of_1AE2': keep['calls']}
        if h:
            record.update({k: h[k] for k in ('draw', 'slot', 'value', 'chain')})
            linear = h['ss'] * 16 + h['slot']
            if linear in rings:
                ring = [{'by': by, 'offset_from_slot': off, 'size': size, 'data': data, 'draw': d, 'at': g.image_address(cs, ip), 'sp': sp, 'bp': b, 'ss': s_, 'chain': walk(g, cs, ip, b, up)}
                        for by, off, size, data, d, cs, ip, sp, b, s_, up in rings[linear]]
                for name, byte in (('writer_low', 0), ('writer_high', 1)):
                    record[name] = next((x for x in reversed(ring) if x['offset_from_slot'] <= byte < x['offset_from_slot'] + x['size']), None)
                record['last_writes'], record['writes_of_the_slot_so_far'] = ring, counts[linear]
        record['hits'] = hits
        record['harness'] = {p: sha((ROOT / p).read_bytes()) for p in ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py', 'runs/T709/week_chain.py', 'runs/T709/writers.py', 'runs/T709/delay0.py')}
        with open(HERE / 'delay0-m93-r0001.json', 'x') as f:
            f.write(json.dumps(record, separators=(',', ':')) + '\n')
        print('landed', record['entry'], record['stopped_at_draw'], record.get('value'), record.get('slot'), len(speed_writes), flush=True)

    def bound(g_):
        d = draws()
        if d % 1000 == 0 and d:
            print('draw', d, 'entries', len(hits), flush=True)
        if d >= LIMIT:
            finish(None)
            raise Stop

    for address, fn in (('0AB9:1AE2', entry), ('0AB9:1BF1', drawn), ('0AB9:1F3B', pushed), ('0AB9:1B34', adds), ('0AB9:1BCF', done), ('24BC:0CFD', bound)):
        g.code_hook(address, fn)
    try:
        snapshot.run_week(o, OUT / 'delay0-m93.pkl.gz', {}, {}, extra={}, every=10**9, source=DIGEST, into=meta)
    except Stop:
        return 0
    raise SystemExit('the week ended with no entry by way A before draw 60,000')


if __name__ == '__main__':
    raise SystemExit(main())
