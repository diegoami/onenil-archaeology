#!/usr/bin/env python3
"""T304: the week graph's uncited routines of the match area that are read but not named by `segment:address` (the audit's method, docs/uncited-audit.md), each with the findings that read it.

    python3 runs/T304/derive.py            print the table (routine, class, readers)
    python3 runs/T304/derive.py --tsv      the table as tab-separated lines

A routine is in the class when the week graph calls it `uncited` (its `SEG:ADDR` is in no finding or static doc), it is in the match area and either a finding's `seg_SSSS_NN.asm A-B` source list covers its
address (*range*) or its four hex digits stand alone in a finding or doc (*bare*). Its readers: the findings whose source list covers it, the task checkers (`runs/T*/check.py`) that pin one of its instructions
(`CITED`), and for a bare routine the findings and docs that name it. The class: **read** when a task checker pins an instruction of it (the routine is run as machine code); **covered** when only a source list holds its address (a cover is not a reading);
**named** when only a bare mention names it (the other numbers, `CONFIG:0058`, a step id ..., are not told apart here).
"""
import glob
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / 'static/1-0-exe/code'
EXCLUDED = {'0AB9:7A02', '0AB9:72BB', '0AB9:60CA', '0AB9:D5D6', '0AB9:B6BD', '0AB9:B271', '0AB9:B42E', '0AB9:BBE2', '0AB9:ADD0', '0AB9:DA41',      # the T268 session's list
            '06E8:0596', '1B55:53C6', '0AB9:19CD', '1B55:6EDF', '01EF:0EA4'}                                                                           # the T279 session's list
SEG_ROUTINES = {}


def graph_rows():
    out = []
    graph = Path(os.environ.get('T304_GRAPH') or ROOT / 'static/1-0-exe/week-graph.tsv')       # the graph of the commit the table is derived at (F299: `main` at e4cb2a7d)
    for ln in graph.read_text().splitlines():
        if ln.startswith(';') or ln.startswith('routine\t'):
            continue
        f = ln.split('\t')
        out.append({'routine': f[0], 'area': f[3], 'status': f[6]})
    return out


def findings():
    return {Path(f).name: Path(f).read_text() for f in sorted(glob.glob(str(ROOT / 'findings/*.md')))}


def source_lists(texts):
    """{segment: [(low, high, finding)]} from every `seg_SSSS_NN.asm A-B` source list of a finding."""
    got = {}
    for name, text in texts.items():
        for m in re.finditer(r'seg_([0-9A-F]{4})_\d\d\.asm([^\]\n;]*)', text):
            for a, b in re.findall(r'\b([0-9A-F]{4})\s*[-–]\s*([0-9A-F]{4})\b', m.group(2)):
                got.setdefault(m.group(1), []).append((int(a, 16), int(b, 16), name.split('-')[0].removesuffix('.md')))
    return got


def routine_of(seg, address):
    """The start of the routine of the listing that holds `address` (instruction address) in the segment `seg`, or None."""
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


def checkers():
    """{routine 'SEG:ADDR': [task]} for the routines of which a task checker pins an instruction (`CITED`: (listing file, address, text))."""
    got = {}
    for path in sorted(glob.glob(str(ROOT / 'runs/T*/*.py'))):                  # the CITED list is in check.py or, in some tasks, in a module of its own (`pins.py`)
        task = Path(path).parent.name
        text = Path(path).read_text()
        m = re.search(r'^CITED = \[(.*?)^\]', text, flags=re.S | re.M)
        if not m:
            continue
        for fname, address in re.findall(r"\('(seg_[0-9A-F]{4}_\d\d\.asm)', '([0-9A-F]{4})'", m.group(1)):
            seg = fname[4:8]
            start = routine_of(seg, int(address, 16))
            if start is not None:
                got.setdefault(f'{seg}:{start:04X}', set()).add(task)
    return {k: sorted(v) for k, v in got.items()}


def derive():
    texts = findings()
    docs = {Path(f).name: Path(f).read_text() for f in glob.glob(str(ROOT / 'docs/*.md')) + glob.glob(str(ROOT / 'static/1-0-exe/*.md'))
            if not f.endswith('uncited-audit.md') and not f.endswith('week.md')}
    lists, pins = source_lists(texts), checkers()
    everything = {n: t for n, t in {**texts, **docs}.items() if n != 'F299.md'}       # the cross-reference itself names them all
    rows = []
    for r in graph_rows():
        if r['status'] != 'uncited' or r['area'] != 'match' or r['routine'] in EXCLUDED:
            continue
        seg, off = r['routine'].split(':')
        o = int(off, 16)
        by_range = sorted({name for lo, hi, name in lists.get(seg, []) if lo <= o <= hi})
        bare = sorted(n.removesuffix('.md') for n, t in everything.items() if re.search(rf'(?<![0-9A-Fa-f]){off}(?![0-9A-Fa-f])', t))
        if not by_range and not bare:
            continue
        tasks = pins.get(r['routine'], [])
        kind = 'range' if by_range else 'bare'
        cls = 'read' if tasks else ('covered' if by_range else 'named')
        rows.append((r['routine'], kind, cls, by_range, tasks, bare if kind == 'bare' else []))
    return rows


def lines(rows=None):
    out = []
    for routine, kind, cls, by_range, tasks, bare in (derive() if rows is None else rows):
        readers = ' '.join(by_range + tasks) if cls != 'named' else ' '.join(bare[:4])
        out.append(f'{routine}\t{kind}\t{cls}\t{readers}')
    return out


if __name__ == '__main__':
    for line in lines():
        print(line)
    print(len(derive()), file=sys.stderr)
