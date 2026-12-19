#!/usr/bin/env python3
"""T316: the week graph's uncited routines of the finance, transfers, career, squad and unknown areas (the 39 of the main session's list): the findings and checkers that read them (the audit's and T304's method).

    python3 runs/T316/derive.py            print the table (routine, area, class, covers, tasks, mentions)

Per routine: its **covers** (the findings whose `seg_SSSS_NN.asm A-B` source list holds its address), its **tasks** (the task modules `runs/T*/*.py` whose `CITED` list pins an instruction of it: the routine is run as
machine code or read instruction by instruction), its **mentions** (findings and docs naming its four digits, or its `SEG:ADDR`). The class: **read** (a task pins an instruction), **covered** (a source list holds
the address, no task pins it), **named** (only mentions), **unmentioned**.
"""
import glob
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / 'static/1-0-exe/code'
LIST = '''06E8:0278 06E8:04DB 06E8:051B 06E8:0657 1B55:3673 06E8:2B23 06E8:2D45 06E8:35FB 1B55:38CA 1B55:5B7E
1B55:7B63 01EF:1043 01EF:10B1 01EF:113B 01EF:119D 01EF:1207 01EF:1278
01EF:39F7 01EF:3A21 01EF:3930
0AB9:BD5B 1B55:4DC2
0AB9:AC87 1B55:364E 01EF:0626 06E8:08A3 06E8:1D94 06E8:1E05 1B55:535B 1B55:5C2F 1B55:5E5C 1B55:6507 1B55:6557 1B55:7826 1B55:3C82 1B55:678A 06E8:1650 1B55:1A8B 0AB9:8973'''.split()
SEG_ROUTINES = {}


def graph():
    out = {}
    path = Path(os.environ.get('T316_GRAPH') or ROOT / 'static/1-0-exe/week-graph.tsv')
    for ln in path.read_text().splitlines():
        if ln.startswith(';') or ln.startswith('routine\t'):
            continue
        f = ln.split('\t')
        out[f[0]] = {'area': f[3], 'status': f[6]}
    return out


def routine_of(seg, address):
    if seg not in SEG_ROUTINES:
        starts = []
        for f in sorted(glob.glob(str(CODE / f'seg_{seg}_*.asm'))):
            for line in Path(f).read_text().splitlines():
                m = re.match(r'; ---- routine \w+:([0-9A-F]{4})', line)
                if m:
                    starts.append(int(m.group(1), 16))
        SEG_ROUTINES[seg] = sorted(starts)
    best = None
    for s in SEG_ROUTINES[seg]:
        if s <= address:
            best = s
    return best


def source_lists(texts):
    got = {}
    for name, text in texts.items():
        for m in re.finditer(r'seg_([0-9A-F]{4})_\d\d\.asm([^\]\n;]*)', text):
            for a, b in re.findall(r'\b([0-9A-F]{4})\s*[-–]\s*([0-9A-F]{4})\b', m.group(2)):
                got.setdefault(m.group(1), []).append((int(a, 16), int(b, 16), name.split('-')[0].removesuffix('.md')))
    return got


def checkers():
    got = {}
    for path in sorted(glob.glob(str(ROOT / 'runs/T*/*.py'))):
        task = Path(path).parent.name
        m = re.search(r'^CITED = \[(.*?)^\]', Path(path).read_text(), flags=re.S | re.M)
        if not m:
            continue
        for fname, address in re.findall(r"\('(seg_[0-9A-F]{4}_\d\d\.asm)', '([0-9A-F]{4})'", m.group(1)):
            seg = fname[4:8]
            start = routine_of(seg, int(address, 16))
            if start is not None:
                got.setdefault(f'{seg}:{start:04X}', set()).add(task)
    return {k: sorted(v) for k, v in got.items()}


def derive():
    texts = {Path(f).name: Path(f).read_text() for f in sorted(glob.glob(str(ROOT / 'findings/*.md')))}
    docs = {Path(f).name: Path(f).read_text() for f in glob.glob(str(ROOT / 'docs/*.md')) + glob.glob(str(ROOT / 'static/1-0-exe/*.md'))
            if not f.endswith('uncited-audit.md') and not f.endswith('week.md')}
    lists, pins, g = source_lists(texts), checkers(), graph()
    rows = []
    for r in LIST:
        seg, off = r.split(':')
        o = int(off, 16)
        covers = sorted({n for lo, hi, n in lists.get(seg, []) if lo <= o <= hi})
        tasks = pins.get(r, [])
        everything = {n: t for n, t in {**texts, **docs}.items() if n != 'F311.md'}       # the cross-reference itself names them all
        mentions = sorted(n.removesuffix('.md') for n, t in everything.items() if re.search(rf'(?<![0-9A-Fa-f]){off}(?![0-9A-Fa-f])', t))
        cls = 'read' if tasks else ('covered' if covers else ('named' if mentions else 'unmentioned'))
        rows.append((r, g.get(r, {}).get('area', '?'), g.get(r, {}).get('status', '?'), cls, covers, tasks, mentions))
    return rows


if __name__ == '__main__':
    for row in derive():
        print('\t'.join([row[0], row[1], row[2], row[3], ' '.join(row[4]), ' '.join(row[5]), ' '.join(row[6][:5])]))
