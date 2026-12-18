#!/usr/bin/env python3
"""T289: the uncited match routines of 0AB9:0000-5FFF and 1998 that a finding names bare (the audit's method, docs/uncited-audit.md): graph-uncited, in no `seg_SSSS_NN.asm A-B` range of a finding, the four hex digits standing alone in a finding or doc."""
import glob, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]


def rows():
    out = []
    for ln in (ROOT / 'static/1-0-exe/week-graph.tsv').read_text().splitlines():
        if ln.startswith(';') or ln.startswith('routine\t'):
            continue
        f = ln.split('\t')
        out.append(dict(routine=f[0], area=f[3], status=f[6]))
    return out


def ranges():
    """{segment: [(lo, hi)]} from every `seg_SSSS_NN.asm A-B` source list of a finding."""
    got = {}
    for path in glob.glob(str(ROOT / 'findings/*.md')):
        text = Path(path).read_text()
        for m in re.finditer(r'seg_([0-9A-F]{4})_\d\d\.asm([^\]\n;]*)', text):
            for a, b in re.findall(r'\b([0-9A-F]{4})\s*[-–]\s*([0-9A-F]{4})\b', m.group(2)):
                got.setdefault(m.group(1), []).append((int(a, 16), int(b, 16)))
    return got


def texts():
    files = glob.glob(str(ROOT / 'findings/*.md')) + glob.glob(str(ROOT / 'docs/*.md')) + glob.glob(str(ROOT / 'static/1-0-exe/*.md'))
    return {Path(f).name: Path(f).read_text() for f in files if not f.endswith('uncited-audit.md') and not f.endswith('week.md')}


def derive():
    rg, tx = ranges(), texts()
    out = []
    for r in rows():
        if r['status'] != 'uncited':
            continue
        seg, off = r['routine'].split(':')
        o = int(off, 16)
        if not ((seg == '0AB9' and o <= 0x5FFF) or seg == '1998'):
            continue
        if any(lo <= o <= hi for lo, hi in rg.get(seg, [])):
            continue
        hits = sorted(n for n, t in tx.items() if re.search(rf'(?<![0-9A-Fa-f]){off}(?![0-9A-Fa-f])', t))
        if hits:
            out.append((r['routine'], r['area'], hits))
    return out


if __name__ == '__main__':
    d = derive()
    for r, a, h in d:
        print(r, a, ' '.join(h))
    print(len(d), file=sys.stderr)
