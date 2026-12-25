#!/usr/bin/env python3
"""T714: what stands on the screen when the week advance of week 58 asks the save question (a note in F523).

    python3 runs/T714/probe.py OUT.json    needs the originals and T692's private image; refuses to overwrite

T692's call that ends the season (career a, step 21) is played to the question, five ways. `no club` sets DS:DCBA's first byte to 0 in the image
and `no sale list` sets the word DS:D686 to 0 at the entry of 06E8:3A1D: both are declared interventions. Only headings and digests are recorded.
"""
import fcntl
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / x) for x in ('runs/T692', 'runtime/emul', 'runtime/driver', 'tools/data')]
CASES = {'watch off': (0, True, False), 'watch on': (1, True, False), 'no club, watch off': (0, False, False), 'no club, watch on': (1, False, False),
         'no sale list, watch off': (0, True, True)}
HOOKS = {'0AB9:EAB6': 'matchday', '06E8:067E': 'finance', '1998:16B1': 'squad', '1998:15FA': 'injuries', '01EF:01B2': 'market', '06E8:3A1D': 'sales',
         '1B55:36B5': 'debt test', '232A:06E5': 'question'}


class Reached(Exception):
    pass


def heading(lines):
    for mark in ('CASH FLOW', 'TRANSFER', 'PLAYER SKILLS'):
        if any(mark in line.replace('─', ' ') for line in lines[:2]):
            return mark
    return 'main menu' if 'F10-Quit' in lines[-1] or 'INS-Change information' in lines[-1] else 'other'


def main():
    out = Path(sys.argv[1])
    assert not out.exists(), 'a record is never overwritten'
    import run as careers
    import configuration as cfg
    import oracle
    import save
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    step = json.loads((ROOT / 'runs/T692/a/step-021.json').read_text())
    raw = careers.fetch('oracle/T692/a/step-021.1-0', careers.OUT / 'a/step-021.1-0', step['image_sha256'])
    at = 0
    for dest, size in save.BLOCKS:
        if dest == 'DS:DCBA':
            break
        at += size
    doc = {'task': 'T714', 'start_image_sha256': step['image_sha256'], 'cases': {}}
    for case, (watch, club, empty) in CASES.items():
        body = bytearray(raw)
        if not club:
            body[at] = 0
        o = oracle.Oracle(bytes(body), team_policy=careers.POLICY)
        g = o.w.g
        cfg.set_watch(o, watch)
        seen, base = [], o.w.draws

        def mark(name):
            def fn(g):
                lines = g.screen().text().splitlines()
                if empty and name == 'sales':
                    g.put(g.DS * 16 + 0xD686, bytes(2))
                seen.append([name, o.w.draws - base, heading(lines), hashlib.sha256('\n'.join(lines).encode()).hexdigest()])
                if name == 'question':
                    raise Reached
            return fn
        for address, name in HOOKS.items():
            g.code_hook(address, mark(name))
        try:
            o.week()
            raise SystemExit('no question')
        except Reached:
            pass
        doc['cases'][case] = {'watch': watch, 'club': club, 'sale_list_emptied': empty, 'at': seen}
        print(case, [(n, h) for n, _, h, _ in seen], flush=True)
    out.write_text(json.dumps(doc, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    main()
