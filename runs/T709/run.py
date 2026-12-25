#!/usr/bin/env python3
"""T709 (F701): every time `0AB9:1AE2` adds to its unwritten word [bp-4] (1B34), in week 1 of the shipped save watched.

The path needs a player of confidence 32 (row +6) on a side with DS:D1CE = 0 (F536), which no tick of this week reaches by itself early on: DECLARED INTERVENTION,
at every entry of 1AE2 the record's player gets row +6 = 20h and both bytes DS:D1CE become 0. The stack arithmetic does not depend on either.

    python3 runs/T709/run.py N      stop after N draws (the caller holds .cache/capture.lock); private .cache/oracle/T709/hits.json is rewritten every few hits,
                                    the record runs/T709/hits-rNNNN.json is written at the end (addresses and numbers only)

Code hooks only. At each hit: the return address of the call, the slot (SS:BP-4) and the word in it, the last `push di` of `1F33` (1F3B) with that push's slot,
and, for the four calls of `0AB9:3663`, its candidate index [bp-4] and the earlier calls' [bp-6].
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
OUT = ROOT / '.cache/oracle/T709'
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
SLOTS = (15698, 15700, 15888, 15898, 15912, 15918, 15930, 15932, 15934, 15946, 15952, 15956, 15958, 15960)
FOUR = ('37BC', '37D1', '37E5', '37FA')       # where the four calls of 3663 come back


class Enough(Exception):
    pass


def main():
    limit = int(sys.argv[1])
    watched = '--writers' in sys.argv                     # also keep the last instruction that wrote each slot the hits showed
    import oracle
    import configuration as cfg
    o = oracle.Oracle(SAVE.read_bytes(), team_policy='first-eligible-remaining-v2')
    g, w = o.g, o.w
    writer = {}
    if watched:                                           # hooked before the machine runs an instruction (runs/T706: added later it crashes)
        from unicorn import UC_HOOK_MEM_WRITE
        from unicorn.x86_const import UC_X86_REG_CS, UC_X86_REG_IP
        stack = g.reg('ss') * 16

        def wrote(mu, kind, address, size, value, slot):
            writer[slot] = [g.image_address(mu.reg_read(UC_X86_REG_CS), mu.reg_read(UC_X86_REG_IP)), value & 0xFFFF, size, address - stack - slot]
        for slot in SLOTS:
            g.mu.hook_add(UC_HOOK_MEM_WRITE, wrote, slot, stack + slot - 1, stack + slot + 1)
    cfg.set_watch(o, 1)
    base = w.draws
    hits, calls, last, results, previous, seen = [], {}, {}, {}, {}, {}

    def word(off):
        return g.rd_linear(g.reg('ss') * 16 + (off & 0xFFFF)) if hasattr(g, 'rd_linear') else int.from_bytes(g.mem(g.reg('ss') * 16 + (off & 0xFFFF), 2), 'little')

    def where():
        """The offset the call returns to, in the routine's own segment."""
        return f"{word(g.reg('bp') + 2):04X}"

    def pushed(g_):
        sp = (g.reg('sp') - 2) & 0xFFFF
        last[sp] = (w.draws - base, g.reg('di'))

    def entry(g_):
        at = where()
        calls[at] = calls.get(at, 0) + 1
        ss, bp = g.reg('ss') * 16, g.reg('bp')            # before ENTER: the far pointer to the record stands at SP+4
        sp = g.reg('sp')
        off, seg = (int.from_bytes(g.mem(ss + sp + k, 2), 'little') for k in (4, 6))
        player = int.from_bytes(g.mem(seg * 16 + off + 0xE, 2), 'little')
        row = g.far(0xD7BE) + 15 * player
        g.put(row + 6, b'\x20')
        g.put(g.DS * 16 + 0xD1CE, b'\x00\x00')

    def adds(g_):
        bp = g.reg('bp')
        slot = (bp - 4) & 0xFFFF
        at = where()
        hit = {'draw': w.draws - base, 'from': at, 'slot': slot, 'value': word(slot), 'last_1F33_push': last.get(slot), 'parent_n': None, 'previous_call': dict(previous), 'r_of_1BD6': seen.get('r'), 'last_writer': writer.get(slot), 'ss': g.reg('ss')}
        if at in FOUR:
            parent = word(bp)
            hit['parent_n'] = word(parent - 4)
            hit['earlier_s'] = dict(results)
        hits.append(hit)
        if len(hits) % 20 == 1 or watched and len(hits) % 100 == 0:
            (OUT / ('writers.json' if watched else 'hits.json')).write_text(json.dumps({'calls': calls, 'hits': hits}) + '\n')

    def drawn(g_):                                        # 1BD6 has just made its draw: AX is r
        seen['r'] = g.reg('ax')
    g.code_hook('0AB9:1BF1', drawn)

    def done(g_):
        at = where()
        if at in FOUR:
            results[at] = word(g.reg('bp') - 6)
        previous.update(at=at, s=word(g.reg('bp') - 6), result=word(g.reg('bp') - 2), slot_s=(g.reg('bp') - 6) & 0xFFFF, slot_result=(g.reg('bp') - 2) & 0xFFFF)

    for address, fn in (('0AB9:1F3B', pushed), ('0AB9:1AE2', entry), ('0AB9:1B34', adds), ('0AB9:1BCF', done)):
        g.code_hook(address, fn)

    def stop(g_):
        if w.draws - base >= limit:
            raise Enough
    g.code_hook('24BC:0CFD', stop)
    try:
        o.week()
    except Enough:
        pass
    record = {'schema': 'onenil-arch/t709-unwritten-word/1', 'save_sha256': hashlib.sha256(SAVE.read_bytes()).hexdigest(), 'draws': w.draws - base, 'calls_by_return': calls, 'hits': hits,
              'harness': {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py', 'runs/T709/run.py')}}
    n = 1
    while (HERE / f'{"writers" if watched else "hits"}-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'{"writers" if watched else "hits"}-r{n:04d}.json', 'x') as f:
        f.write(json.dumps(record, separators=(',', ':')) + '\n')
    print('landed', len(hits), flush=True)


if __name__ == '__main__':
    main()
