#!/usr/bin/env python3
"""T403: the 36 watched-engine routines of onenil T205's A8 list (the main session's list): the findings and checkers that read them (the audit's and T304's method).

    python3 runs/T403/derive.py            print the table (routine, area, class, covers, tasks, mentions)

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
LIST = '''0AB9:0000 0AB9:0577 0AB9:0B53 0AB9:1000 0AB9:10B9 0AB9:13B8 0AB9:1455 0AB9:164F 0AB9:19A0 0AB9:1A4C
0AB9:1AE2 0AB9:1E14 0AB9:293A 0AB9:3155 0AB9:4EAA 0AB9:53D7 0AB9:6E28 0AB9:7C3F 0AB9:7EF0 0AB9:8434
0AB9:8663 0AB9:9FD0 0AB9:A0A4 0AB9:A8A0 0AB9:AEB8 0AB9:B570 0AB9:C3C6 0AB9:C4CD 0AB9:D1DD 0AB9:E008 0AB9:E679
1998:0100 1998:0134 1998:093F 1998:1394 1998:1B99'''.split()
SEG_ROUTINES = {}


def graph():
    out = {}
    path = Path(os.environ.get('T403_GRAPH') or ROOT / 'static/1-0-exe/week-graph.tsv')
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


def instructions(seg, start):
    """The instruction addresses of the routine `seg:start` in the listing."""
    out = []
    for f in sorted(glob.glob(str(CODE / f'seg_{seg}_*.asm'))):
        inside = False
        for line in Path(f).read_text().splitlines():
            m = re.match(r'; ---- routine \w+:([0-9A-F]{4})', line)
            if m:
                inside = int(m.group(1), 16) == start
            elif inside:
                m = re.match(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+', line)
                if m:
                    out.append(m.group(1))
    return out


def coverage():
    """{routine: {task: (instructions cited or 'pinned', instructions of the routine)}}: a task module's `CITED` addresses inside the routine; a `PINS` entry (the sha of the whole listing) counts all."""
    got, total = {}, {}
    for path in sorted(glob.glob(str(ROOT / 'runs/T*/*.py'))):
        task = Path(path).parent.name
        text = Path(path).read_text()
        m = re.search(r'^CITED = \[(.*?)^\]', text, flags=re.S | re.M)
        for fname, address in (re.findall(r"\('(seg_[0-9A-F]{4}_\d\d\.asm)', '([0-9A-F]{4})'", m.group(1)) if m else []):
            seg = fname[4:8]
            start = routine_of(seg, int(address, 16))
            if start is not None:
                got.setdefault(f'{seg}:{start:04X}', {}).setdefault(task, set()).add(address)
        for seg, address in re.findall(r"\('([0-9A-F]{4})', '([0-9A-F]{4})'\): \('seg_", text):
            got.setdefault(f'{seg}:{address}', {}).setdefault(task, set()).add('*')
    out = {}
    for routine, tasks in got.items():
        seg, off = routine.split(':')
        if routine not in total:
            total[routine] = len(instructions(seg, int(off, 16)))
        out[routine] = {t: (total[routine] if '*' in a else len(a), total[routine]) for t, a in tasks.items()}
    return out


FULL, PART = 0.9, 0.1       # a task reads a routine when it cites at least 90% of its instructions (or pins it whole); partly from 10%


def classify(routine, cov, covers, mentions):
    """read (a task runs or cites it whole), partial (a task cites 10% to 90%), covered (a finding's source list holds it), named, unmentioned."""
    mine = cov.get(routine, {})
    if any(n >= FULL * t for n, t in mine.values()):
        return 'read'
    if any(n >= PART * t for n, t in mine.values()):
        return 'partial'
    return 'covered' if covers else ('named' if mentions else 'unmentioned')


def derive():
    texts = {Path(f).name: Path(f).read_text() for f in sorted(glob.glob(str(ROOT / 'findings/*.md')))}
    docs = {Path(f).name: Path(f).read_text() for f in glob.glob(str(ROOT / 'docs/*.md')) + glob.glob(str(ROOT / 'static/1-0-exe/*.md'))
            if not f.endswith('uncited-audit.md') and not f.endswith('week.md')}
    lists, pins, g, cov = source_lists(texts), checkers(), graph(), coverage()
    rows = []
    for r in LIST:
        seg, off = r.split(':')
        o = int(off, 16)
        covers = sorted({n for lo, hi, n in lists.get(seg, []) if lo <= o <= hi})
        tasks = pins.get(r, [])
        everything = {n: t for n, t in {**texts, **docs}.items() if n not in ('F362.md', 'F398.md')}       # the cross-references themselves name them all
        mentions = sorted(n.removesuffix('.md') for n, t in everything.items() if re.search(rf'(?<![0-9A-Fa-f]){off}(?![0-9A-Fa-f])', t))
        cls = classify(r, cov, covers, mentions)
        mine = cov.get(r, {})
        tasks = sorted(t for t, (n, tot) in mine.items() if n >= PART * tot) if cls in ('read', 'partial') else []
        rows.append((r, g.get(r, {}).get('area', '?'), g.get(r, {}).get('status', '?'), cls, covers, tasks, mentions, sorted(set(pins.get(r, [])) - set(tasks))))
    return rows


if __name__ == '__main__':
    for row in derive():
        print('\t'.join([row[0], row[1], row[2], row[3], ' '.join(row[4]), ' '.join(row[5]), ' '.join(row[6][:5]), 'touched: ' + ' '.join(row[7])]))
