#!/usr/bin/env python3
"""T549 (F544): who last wrote the stack word `0AB9:1AE2` adds to before it is ever set (`1B34`), observed in the oracle.

    python3 runs/T549/observe.py --record N      a quick week of the league10 save (writers, picks, forced words) and
                                                 DS:D7C4 at 86E9 in every save; writes quick-r000N.json (append-only)
    python3 runs/T549/observe.py --fill N       the week twice with the stack below SP at `86E9` filled with two
                                                patterns; writes fill-r000N.json
    python3 runs/T549/observe.py --watched SECONDS   the same week with Watch match on, for SECONDS; prints the writers

The branch is reached by force: every computer club's players get confidence 32 in the loaded save, and at `8884` the
byte `DS:D1CE` of the computer side is set to 0. The capture lock is taken (rule 18). Everything else is the original.
"""
import argparse
import collections
import fcntl
import hashlib
import json
import struct
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
POLICY = 'first-eligible-remaining-v2'
SAVES = ['league8', 'league10', 'league12-cup-qf', 'league16', 'league24', 'post-league30', 'new-season']
STACK_LOW, STACK_HIGH = 0x1000, 0x3FFF


class Enough(Exception):
    pass


def raw_save(name):
    return bytearray((ROOT / '.cache/saves' / name / 'SAVE1.1-0').read_bytes())


def machine(watched=False, force_word=None):
    """An oracle on the league10 save with the branch forced."""
    import oracle
    import configuration as cfg
    raw = raw_save('league10')
    human = raw[144577]
    for club in range(1, 177):
        if club != human:
            for player in struct.unpack_from('<20H', raw, 90186 + 62 * (club - 1)):
                if player:
                    raw[31371 + 15 * player + 6] = 32
    o = oracle.Oracle(bytes(raw), team_policy=POLICY)
    if watched:
        cfg.set_watch(o, 1)

    def force(g):
        ds = g.DS * 16
        for side in (0, 1):
            if g.word_at(ds + 0xD6E4 + 2 * side) != human:
                g.put(ds + 0xD1CE + side, b'\0')

    o.w.g.code_hook('0AB9:8884', force)
    return o


def trace(o, stop_after=None):
    """Hook the writes of the stack and every read at `1B34`; returns (counts by caller and writer, the picks)."""
    from unicorn import UC_HOOK_MEM_WRITE
    last, out, picks, state = {}, collections.defaultdict(collections.Counter), [], {}

    def install(g):
        if state:
            return
        state['base'] = base = g.reg('ss') * 16

        def write(uc, access, address, size, value, data):
            cs, ip = g.reg('cs'), g.reg('ip')
            for at in range(address, address + size):
                last[at] = (cs, ip)

        g.mu.hook_add(UC_HOOK_MEM_WRITE, write, begin=base + STACK_LOW, end=base + STACK_HIGH)

    def read(g):
        base, bp = g.reg('ss') * 16, g.reg('bp')
        at = base + ((bp - 4) & 0xFFFF)
        caller = '%04X' % g.word_at(base + bp + 2)
        writer = last.get(at)
        out[(caller, g.image_address(*writer) if writer else None)][g.word_at(at)] += 1

    o.w.g.code_hook('0AB9:86E9', install)
    o.w.g.code_hook('0AB9:1B34', read)
    o.w.g.code_hook('0AB9:1528', lambda g: picks.append((g.reg('di'), g.reg('cx'))))
    if stop_after:
        start = time.time()

        def stop(g):
            if time.time() - start > stop_after:
                raise Enough

        o.w.g.code_hook('24BC:0CFD', stop)
    return out, picks


def writers(out):
    return [{'return': caller, 'writer': writer, 'reads': sum(values.values()),
             'values': [[value, count] for value, count in values.most_common(4)]}
            for (caller, writer), values in sorted(out.items(), key=str)]


def forced_run(word):
    """The quick week with the word replaced by `word` at every read."""
    o = machine()
    picks = []

    def replace(g):
        g.put(g.reg('ss') * 16 + ((g.reg('bp') - 4) & 0xFFFF), struct.pack('<H', word))

    o.w.g.code_hook('0AB9:1B34', replace)
    o.w.g.code_hook('0AB9:1528', lambda g: picks.append((g.reg('di'), g.reg('cx'))))
    image, _ = o.week()
    return picks, bytes(image)


def segment_per_save():
    """`DS:D7C4` at the first `86E9` of the next week of every save (none when that week has no human match)."""
    import oracle
    found = {}
    for name in SAVES:
        o = oracle.Oracle(bytes(raw_save(name)), team_policy=POLICY)
        seen = []

        def at_setup(g, seen=seen):
            seen.append(g.rd(0xD7C4))
            raise Enough

        o.w.g.code_hook('0AB9:86E9', at_setup)
        try:
            o.week()
        except Enough:
            pass
        found[name] = seen[0] if seen else None
    return found


def filled_run(pattern):
    """The quick week with every stack byte below SP at `86E9` set to `pattern`; the words read at `1B34`."""
    o = machine()
    words = []

    def fill(g):
        base, sp = g.reg('ss') * 16, g.reg('sp')
        g.put(base + STACK_LOW, bytes([pattern]) * (sp - STACK_LOW))

    o.w.g.code_hook('0AB9:86E9', fill)
    o.w.g.code_hook('0AB9:1B34', lambda g: words.append(g.word_at(g.reg('ss') * 16 + ((g.reg('bp') - 4) & 0xFFFF))))
    image, _ = o.week()
    return words, bytes(image)


def fill_record():
    """Item 3: the chain from `86E9`, real, with two stack patterns below SP."""
    first, second = filled_run(0x55), filled_run(0xAA)
    return {'schema': 't549-fill/1', 'save': 'league10', 'patterns': [0x55, 0xAA], 'reads': [len(first[0]), len(second[0])],
            'words_that_differ': sum(a != b for a, b in zip(first[0], second[0])) + abs(len(first[0]) - len(second[0])),
            'week_images_equal': first[1] == second[1],
            'sha256_of_the_words': hashlib.sha256(json.dumps(first[0]).encode()).hexdigest()}


def quick_record():
    o = machine()
    out, picks = trace(o)
    image, _ = o.week()
    forced = {}
    for label, word in (('word_0', 0), ('word_1234', 0x1234)):
        other_picks, other_image = forced_run(word)
        forced[label] = {'picks': len(other_picks),
                         'picks_that_differ': sum(a != b for a, b in zip(picks, other_picks))
                         + abs(len(picks) - len(other_picks)),
                         'week_image_equal': other_image == bytes(image)}
    return {'schema': 't549-quick/1', 'save': 'league10', 'writers': writers(out), 'picks': len(picks),
            'forced': forced, 'd7c4_at_86E9_by_save': segment_per_save()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--record', type=int)
    parser.add_argument('--watched', type=int)
    parser.add_argument('--fill', type=int)
    args = parser.parse_args()
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    if args.fill:
        with open(HERE / f'fill-r{args.fill:04d}.json', 'x') as handle:
            json.dump(fill_record(), handle, separators=(',', ':'))
            handle.write('\n')
    elif args.watched:
        o = machine(watched=True)
        out, _ = trace(o, stop_after=args.watched)
        try:
            o.week()
        except Enough:
            pass
        print(json.dumps(writers(out)))
    else:
        record = quick_record()
        with open(HERE / f'quick-r{args.record:04d}.json', 'x') as handle:
            json.dump(record, handle, separators=(',', ':'))
            handle.write('\n')


if __name__ == '__main__':
    main()
