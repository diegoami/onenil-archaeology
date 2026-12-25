#!/usr/bin/env python3
"""T708: onenil's state for the goalkeeper's rating bar, on T651's harness with the original's four league files, the seed pointer null and set; and the call graph of the
box's routine.

    python3 runs/T708/rating.py           writes runs/T708/rating-r0001.json (never overwritten); needs the private cache
    python3 runs/T708/rating.py --check   without the originals: the record holds what F646 states, and no draw entry is reached from 0AB9:9702 in the listings

The record holds keys, digests, attributes and counts; no name and no byte of the league files."""
import argparse
import collections
import glob
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
KEYS = [110, 103, 97, 109, 101, 2, 6, 6, 5, 10, 9, 12, 11, 6, 2, 8, 7, 6, 5, 10, 9, 2, 6, 6, 5, 5, 5, 12, 11, 8, 8, 8, 8]
# after them: every view of the middle box (Insert), the squad (Space) and back (Escape)
MORE = [13, 6, 13, 6, 13, 0x20, 1, 8, 13, 13, 13]
DRAWS = {'232A:076D', '24BC:0D01', '24BC:0D1C', '24BC:0D3F', '24BC:0CDC'}


def calls():
    out = collections.defaultdict(set)
    indirect = collections.defaultdict(list)
    for name in sorted(glob.glob(str(ROOT / 'static/1-0-exe/code/seg_*.asm'))):
        segment, at = re.search(r'seg_([0-9A-F]{4})_', name)[1], None
        for line in open(name):
            head = re.match(r'; ---- routine ([0-9A-F]{4}:[0-9A-F]{4})', line)
            if head:
                at = head[1]
                continue
            found = at and re.match(r'[0-9A-F]{4}  [0-9A-F ]+?\s{2,}l?call\s+(?:far\s+)?(.*)', line)
            if not found:
                continue
            target = found[1].strip()
            far, near = re.match(r'([0-9A-F]{4}:[0-9A-F]{4})', target), re.match(r'0x([0-9a-f]+)$', target)
            if far:
                out[at].add(far[1])
            elif near:
                out[at].add(f'{segment}:{int(near[1], 16) & 0xFFFF:04X}')
            else:
                indirect[at].append(target)
    return out, indirect


def reach(root):
    out, indirect = calls()
    seen, todo = {root}, [root]
    while todo:
        for callee in out[todo.pop()]:
            if callee not in seen:
                seen.add(callee)
                todo.append(callee)
    return seen, [r for r in seen if indirect.get(r)], sorted(r for r in out if root in out[r])


def run():
    spec = importlib.util.spec_from_file_location('t708_t651_check', ROOT / 'runs/T651/check.py')
    check = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = check
    spec.loader.exec_module(check)
    oracle = check.ORACLE
    import unicorn
    machine = oracle.Machine()
    reads, draws = [0], collections.Counter()
    machine.uc.hook_add(unicorn.UC_HOOK_CODE, lambda *a: draws.update([reads[0]]), None, 0x24BC0 + 0x0CDC, 0x24BC0 + 0x0CDC)
    machine.uc.hook_add(unicorn.UC_HOOK_CODE, lambda *a: reads.__setitem__(0, reads[0] + 1), None, oracle.KEY_READ, oracle.KEY_READ)
    files = {p.name: p.read_bytes() for p in sorted((ROOT / '.cache/One-Nil96').glob('*.DAT'))}
    record = {'task': 'T708', 'files': {n: hashlib.sha256(b).hexdigest() for n, b in files.items()}, 'keys': KEYS, 'more_keys': MORE, 'runs': {}}
    for label, patches in (('pointer null', ((oracle.DS + 0xDE84, b'\0\0\0\0'),)), ('pointer at A51C, clock 0C1E:1E32', ())):
        reads[0] = 0
        draws.clear()
        result = machine.start(files, KEYS, patches)
        shot = result['shots'][-1]
        screen = shot['screen']
        entry = {'on': shot['on'], 'cursor': shot['cursor']['browser'], 'view': shot['cursor']['view'], 'draws_by_read': dict(draws),
                 'row_9_columns_37_to_53_characters': [screen[(8 * 80 + c) * 2] for c in range(36, 53)],
                 'row_9_columns_37_to_53_attributes': [screen[(8 * 80 + c) * 2 + 1] for c in range(36, 53)],
                 'screen_sha256': hashlib.sha256(screen).hexdigest()}
        reads[0] = 0
        draws.clear()
        machine.start(files, KEYS + MORE, patches)
        entry['with_the_other_views'] = {'reads': reads[0], 'draws_by_read': dict(draws)}
        record['runs'][label] = entry
    return record


def problems(record=None):
    record = record or json.loads((HERE / 'rating-r0001.json').read_text())
    out = []
    null, set_ = record['runs']['pointer null'], record['runs']['pointer at A51C, clock 0C1E:1E32']
    at = 52 - 37
    if (null['row_9_columns_37_to_53_attributes'][at], set_['row_9_columns_37_to_53_attributes'][at]) != (0x70, 0x05):
        out.append('column 52 is not 70h with the pointer null and 05h with it set')
    for run_ in (null, set_):
        both = run_['with_the_other_views']
        if len(run_['draws_by_read']) != 1 or both['draws_by_read'] != run_['draws_by_read'] or both['reads'] <= 40:
            out.append('a draw outside the build of the world')
    seen, indirect, callers = reach('0AB9:9702')
    if seen & DRAWS or indirect:
        out.append('a draw entry or an indirect call is reached from 0AB9:9702')
    if callers != ['0006:07A1', '0AB9:D5D6']:
        out.append(f'the callers of 0AB9:9702 are {callers}')
    if not reach('01EF:3CDA')[0] & DRAWS:
        out.append('the call graph misses the draws of the builder')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    if ap.parse_args().check:
        found = problems()
        print('T708 check:', '; '.join(found) or 'ok')
        sys.exit(bool(found))
    record = run()
    with open(HERE / 'rating-r0001.json', 'x') as handle:
        handle.write(json.dumps(record, separators=(',', ':')) + '\n')
    for label, entry in record['runs'].items():
        print(label, entry['draws_by_read'], entry['row_9_columns_37_to_53_attributes'], entry['with_the_other_views'])


if __name__ == '__main__':
    main()
