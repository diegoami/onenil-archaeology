#!/usr/bin/env python3
"""T531: the whole-program reading census: every routine of `static/1-0-exe/code/` with how it has been read, over main and the queued branches (F526).

    python3 runs/T531/census.py --record   write census-r0001.tsv and meta-r0001.json (never overwritten)
    python3 runs/T531/census.py --check    derive both again from the commits meta-r0001.json names and compare; without those commits in the clone, the record's own tables are checked

Classes (T367's, with `machine` split from `read`, and the range test over instructions):
  machine  a task whose code runs Unicorn pins the routine whole or cites at least 90% of its instructions;
  listing  a task that runs no machine code pins it or cites at least 90%;
  partial  a task cites 10% to 90%;
  covered  a finding's source list (`seg_SSSS_NN.asm A-B`) holds at least half of its instructions;
  named    a finding or note names it (`SSSS:OOOO`, or `OOOO` in a finding that names the segment);
  unmentioned
The inventory findings (F311, F362, F431, F439 and F526) do not count: they list routines without reading them.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TSV, META = HERE / 'census-r0001.tsv', HERE / 'meta-r0001.json'
INVENTORY = ('F311.md', 'F362.md', 'F431.md', 'F439.md', 'F526.md')
NOTE_SKIP = ('uncited-audit.md', 'week.md')
COUNTED_AS_RUN = re.compile(r'\bunicorn\b|\bUC_|T256/oracle|/oracle\.py|_oracle\b|import oracle|\bORACLE\b')
ROUTINE = re.compile(r'; ---- routine (\w+):([0-9A-F]{4})')
INSTR = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+')


def git(*args, binary=False):
    out = subprocess.run(['git', *args], cwd=ROOT, check=True, stdout=subprocess.PIPE).stdout
    return out if binary else out.decode()


def blobs(commit, paths):
    """{path: text} of the files `paths` at `commit` (one `git cat-file --batch`)"""
    proc = subprocess.run(['git', 'cat-file', '--batch'], cwd=ROOT, input=''.join(f'{commit}:{p}\n' for p in paths).encode(), check=True, stdout=subprocess.PIPE).stdout
    out, pos = {}, 0
    for path in paths:
        end = proc.index(b'\n', pos)
        size = int(proc[pos:end].split()[2])
        out[path] = proc[end + 1:end + 1 + size].decode('utf-8', 'replace')
        pos = end + 1 + size + 1
    return out


def tree(commit, prefix):
    return [p for p in git('ls-tree', '-r', '--name-only', commit, '--', prefix).splitlines()]


def queued(main):
    """the remote branches ahead of `main` that add a finding main does not have: {branch: commit}"""
    out = {}
    have = set(tree(main, 'findings'))
    for line in git('for-each-ref', '--format=%(refname:short) %(objectname)', 'refs/remotes/origin', f'--no-merged={main}').splitlines():
        name, commit = line.split()
        if name.endswith('/HEAD') or name.endswith('t531-census'):
            continue
        base = subprocess.run(['git', 'merge-base', main, commit], cwd=ROOT, stdout=subprocess.PIPE).stdout.decode().strip()
        if not base:
            continue
        added = git('diff', '--name-only', '--diff-filter=A', base, commit, '--', 'findings').split()
        if any(f not in have for f in added):
            out[name] = commit
    return dict(sorted(out.items()))


def inputs(main, branches):
    """{path: text} of the listings, findings, notes and task files: main's, then each queued branch's new files (and its changes to its own task files)"""
    paths = [p for p in tree(main, 'static/1-0-exe/code') if p.endswith('.asm')] + [p for p in tree(main, 'findings') if p.endswith('.md')]
    paths += [p for p in tree(main, 'docs') if p.count('/') == 1 and p.endswith('.md')] + [p for p in tree(main, 'static/1-0-exe') if p.count('/') == 2 and p.endswith('.md')]
    paths += [p for p in tree(main, 'runs') if re.match(r'runs/T\d+/[^/]+\.(py|json)$', p)] + ['static/1-0-exe/week-graph.tsv', 'static/1-0-exe/calls.tsv']
    out = blobs(main, paths)
    for name, commit in branches.items():
        base = git('merge-base', main, commit).strip()
        new = [p for p in git('diff', '--name-only', '--diff-filter=AM', base, commit, '--', 'findings', 'runs').split()
               if (p.startswith('findings/') and p.endswith('.md') and p not in out) or re.match(r'runs/T\d+/[^/]+\.(py|json)$', p) and p not in out]
        out.update(blobs(commit, new))
    return out


def derive(files):
    listing = {p.rsplit('/', 1)[1]: t for p, t in files.items() if p.startswith('static/1-0-exe/code/')}
    routines, starts, part_of = {}, {}, {}
    for name, text in sorted(listing.items()):
        current = None
        for line in text.splitlines():
            m = ROUTINE.match(line)
            if m:
                current = f'{m.group(1)}:{m.group(2)}'
                routines.setdefault(current, [])
                starts.setdefault(m.group(1), []).append(int(m.group(2), 16))
                part_of[current] = name
            elif current:
                m = INSTR.match(line)
                if m:
                    routines[current].append(m.group(1))
    starts = {s: sorted(v) for s, v in starts.items()}

    def routine_at(seg, address):
        best = None
        for s in starts.get(seg, []):
            if s <= address:
                best = s
        return None if best is None else f'{seg}:{best:04X}'

    # ---- the task files ------------------------------------------------------------------------------------------------------------------------------------------
    by_task = {}
    for path, text in files.items():
        m = re.match(r'runs/(T\d+)/[^/]+\.(py|json)$', path)
        if m:
            by_task.setdefault(m.group(1), []).append((path, text))
    cited, pinned, runs, stubbed = {}, {}, set(), {}
    for task, parts in by_task.items():
        code = ''.join(t for p, t in parts if p.endswith('.py'))
        if COUNTED_AS_RUN.search(code):
            runs.add(task)
        for path, text in parts:
            if path.endswith('.py'):
                m = re.search(r'^CITED\b[^=]*= \[(.*?)^\]', text, flags=re.S | re.M)
                for fname, address in (re.findall(r"\(\s*'(seg_[0-9A-F]{4}_\d\d\.asm)',\s*'([0-9A-F]{4})'", m.group(1)) if m else []):
                    r = routine_at(fname[4:8], int(address, 16))
                    if r:
                        cited.setdefault(r, {}).setdefault(task, set()).add(address)
                for seg, address in re.findall(r"\('([0-9A-F]{4})', '([0-9A-F]{4})'\): \('seg_", text):
                    pinned.setdefault(f'{seg}:{address}', set()).add(task)
                if 'oracle' in path or 'STUBS' in text:
                    for seg, address in re.findall(r"\(0x([0-9A-F]{4}), 0x([0-9A-F]{4})[,)]", text):
                        stubbed.setdefault(f'{seg}:{address}', set()).add(task)
                    for seg, address in re.findall(r"'[\w]+': \(0x([0-9A-F]{4}), 0x([0-9A-F]{4}), b'\\x[0-9a-f]{2}", text):
                        stubbed.setdefault(f'{seg}:{address}', set()).add(task)
            else:
                try:
                    data = json.loads(text)
                except ValueError:
                    continue
                pins = data.get('pins') if isinstance(data, dict) else None
                if isinstance(pins, dict):
                    segs = {r.split(':')[0] for r in data.get('routines', []) if ':' in str(r)}
                    for key in pins:
                        if ':' in key:
                            pinned.setdefault(key, set()).add(task)
                        elif len(segs) == 1 and re.fullmatch(r'[0-9A-F]{4}', key):
                            pinned.setdefault(f'{segs.pop()}:{key}', set()).add(task)
                            segs = {r.split(':')[0] for r in data.get('routines', []) if ':' in str(r)}

    # ---- the findings --------------------------------------------------------------------------------------------------------------------------------------------
    findings = {p.rsplit('/', 1)[1]: t for p, t in files.items() if p.startswith('findings/') and p.rsplit('/', 1)[1] not in INVENTORY}
    notes = {p.rsplit('/', 1)[1]: t for p, t in files.items() if p.endswith('.md') and (p.startswith('docs/') or p.startswith('static/')) and p.rsplit('/', 1)[1] not in NOTE_SKIP}
    lists = {}
    for name, text in findings.items():
        for m in re.finditer(r'seg_([0-9A-F]{4})_\d\d\.asm([^\]\n;]*)', text):
            for a, b in re.findall(r'\b([0-9A-F]{4})\s*[-–]\s*([0-9A-F]{4})\b', m.group(2)):
                lists.setdefault(m.group(1), []).append((int(a, 16), int(b, 16), name[:-3].split('-')[0]))
    full, bare, segs_in = {}, {}, {}
    for name, text in {**findings, **notes}.items():
        for seg, address in set(re.findall(r'(?<![0-9A-Fa-f])([0-9A-F]{4}):([0-9A-F]{4})(?![0-9A-Fa-f])', text)):
            full.setdefault(f'{seg}:{address}', set()).add(name[:-3].split('-')[0])
        segs_in[name] = {s for s in starts if re.search(rf'(?<![0-9A-F]){s}:', text) or f'seg_{s}_' in text}
        for address in set(re.findall(r'`([0-9A-F]{4})`', text)):
            for seg in segs_in[name]:
                bare.setdefault(f'{seg}:{address}', set()).add(name[:-3].split('-')[0])
    graph = {}
    for line in files['static/1-0-exe/week-graph.tsv'].splitlines():
        if not line.startswith(';') and not line.startswith('routine\t'):
            f = line.split('\t')
            graph[f[0]] = f[3]
    callers = {}
    for line in files['static/1-0-exe/calls.tsv'].splitlines():
        if not line.startswith(';') and '\t' in line:
            a, b = line.split('\t')[:2]
            if re.fullmatch(r'[0-9A-F]{4}:[0-9A-F]{4}', a):
                callers.setdefault(b, set()).add(a)

    citing = {t for tasks in cited.values() for t in tasks}
    rows = []
    for r in sorted(routines):
        seg, off = r.split(':')
        instrs = routines[r]
        total = len(instrs)
        mine = {t: len(a) for t, a in cited.get(r, {}).items()}
        # a task with a CITED list reads what it cites (its pins may name a callee it only stubs: the return instruction, nothing else); one without pins what it runs
        whole = {t for t in pinned.get(r, ()) if t not in citing} | {t for t, n in mine.items() if total and n >= 0.9 * total}
        part = {t for t, n in mine.items() if total and 0.1 * total <= n < 0.9 * total}
        offsets = [int(i, 16) for i in instrs]
        covers = sorted({n for lo, hi, n in lists.get(seg, []) if offsets and sum(lo <= o <= hi for o in offsets) * 2 >= len(offsets)})
        named = sorted(full.get(r, set()) | bare.get(r, set()))
        run = sorted(whole & runs)
        if run:
            cls, tasks = 'machine', run
        elif whole:
            cls, tasks = 'listing', sorted(whole)
        elif part:
            cls, tasks = 'partial', sorted(part)
        else:
            cls, tasks = ('covered' if covers else 'named' if named else 'unmentioned'), []
        rows.append({'routine': r, 'instructions': total, 'area': graph.get(r, 'library' if seg in ('232A', '245A', '24BC', '26B8', '26C9') else '-'), 'class': cls, 'tasks': tasks,
                     'findings': sorted({*covers, *[n for n in named if n.startswith('F')]}), 'stubbed_by': sorted(stubbed.get(r, ())), 'callers': sorted(callers.get(r, ()))})
    return rows


def table(rows):
    """the record's lines: routine, instructions, area, class, tasks and findings (the first three of each), the number of tasks that stub it, the callers of a routine no task runs"""
    out = ['routine\tinstructions\tarea\tclass\ttasks\tfindings\tstubbed_by\tcallers']
    for x in rows:
        out.append('\t'.join([x['routine'], str(x['instructions']), x['area'], x['class'], ' '.join(x['tasks'][:3]), ' '.join(x['findings'][:3]), str(len(x['stubbed_by'])),
                              ' '.join(x['callers'][:6]) if x['class'] != 'machine' else '']))
    return '\n'.join(out) + '\n'


def summary(rows):
    classes = ('machine', 'listing', 'partial', 'covered', 'named', 'unmentioned')
    count = {c: [0, 0] for c in classes}
    for x in rows:
        count[x['class']][0] += 1
        count[x['class']][1] += x['instructions']
    only_stubbed = [x['routine'] for x in rows if x['stubbed_by'] and x['class'] != 'machine']
    no_finding = [x['routine'] for x in rows if not x['findings'] and x['class'] not in ('machine', 'listing', 'partial')]
    segments = {}
    for x in rows:
        s = segments.setdefault(x['routine'][:4], {c: 0 for c in classes})
        s[x['class']] += 1
    return {'routines': len(rows), 'instructions': sum(x['instructions'] for x in rows), 'classes': count, 'by_segment': segments, 'only_stubbed': only_stubbed, 'no_finding': no_finding}


def build(main, branches):
    rows = derive(inputs(main, branches))
    return table(rows), {'schema': 'reading-census/1', 'main': main, 'branches': branches, **summary(rows)}


def internal_problems():
    meta, text = json.loads(META.read_text()), TSV.read_text()
    rows = [dict(zip(text.splitlines()[0].split('\t'), line.split('\t'))) for line in text.splitlines()[1:]]
    problems = []
    if len(rows) != meta['routines'] or sum(int(r['instructions']) for r in rows) != meta['instructions']:
        problems.append('the table and the totals differ')
    for c, (n, instructions) in meta['classes'].items():
        mine = [r for r in rows if r['class'] == c]
        if (len(mine), sum(int(r['instructions']) for r in mine)) != (n, instructions):
            problems.append(f'class {c}: the table holds {len(mine)}, the totals say {n}')
    return problems


def check():
    problems = internal_problems()
    meta = json.loads(META.read_text())
    have = all(subprocess.run(['git', 'cat-file', '-e', f'{c}^{{commit}}'], cwd=ROOT, stderr=subprocess.DEVNULL).returncode == 0 for c in [meta['main'], *meta['branches'].values()])
    note = 'the record alone (the commits it names are not all in this clone)'
    if have:
        text, fresh = build(meta['main'], meta['branches'])
        if text != TSV.read_text():
            problems.append('the table is not what the commits give')
        if fresh != meta:
            problems.append('the totals are not what the commits give')
        note = 'derived again from the commits'
    for p in problems:
        print('FAIL', p)
    if problems:
        return 1
    c = meta['classes']
    print(f"T531 ok: {meta['routines']} routines, {note}: " + ', '.join(f'{k} {v[0]}' for k, v in c.items()) + f"; {len(meta['only_stubbed'])} only stubbed, {len(meta['no_finding'])} in no finding")
    return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--record', action='store_true')
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    if a.record:
        if META.exists() or TSV.exists():
            raise SystemExit('the records exist: they are never overwritten')
        head = git('rev-parse', 'origin/main').strip()
        text, meta = build(head, queued(head))
        TSV.write_text(text)
        META.write_text(json.dumps(meta, indent=1) + '\n')
        print('wrote', TSV.name, META.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
