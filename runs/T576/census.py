#!/usr/bin/env python3
"""T576 (F571): the reading census again, with what ran taken from the runs themselves: T531's classes over main and the queued branches, and every instruction
the checkers execute in Unicorn (runs/T576/trace.py).

    python3 runs/T576/census.py --record WORKDIR   write census-r0001.tsv, executed-r0001.tsv and meta-r0001.json from trace.py's WORKDIR (never overwritten)
    python3 runs/T576/census.py --check            derive the table and totals again from the record and main's listings; with the named commits in the clone,
                                                   derive T531's classes again from them too

Status of a routine (over every task):
  run      a task executed at least 90% of its instructions;
  partial  executed, more than its entry instruction, less than 90%;
  stub     only the entry instruction was reached (a callee stubbed there) in a routine of more than one instruction;
  none     never reached.
`where` is `main` when main's own tasks give that status, else `pending` (it needs a queued branch)."""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import common  # noqa: E402

T531, git = common.T531, common.git
TSV, RAN, META = HERE / 'census-r0001.tsv', HERE / 'executed-r0001.tsv', common.META
LINE = re.compile(r'^([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)')
STATUSES = ('run', 'partial', 'stub', 'none')
RELOCATED = {0x9A, 0xEA, *range(0xB8, 0xC0), 0x68, 0xC7}
# Lists other sessions hold and have not pushed (T568: the branch holds no commit yet).
IN_PROGRESS = {'T568': ('01EF', '2D98 2FF3 311D 32DE 3332 3352 3377 36E5 37A6 3DD9 467A')}
HEADER = ['routine', 'instructions', 'area', 't531_rule', 'status', 'where', 'executed', 'executed_main', 'tasks', 'holder', 'callers', 'missing']


def listings(commit=None):
    """{segment: {offset: bytes}}, {routine: [offsets]} of the listings: at `commit` when the clone has it, else the checkout's"""
    code, routines = {}, {}
    if commit and T531.subprocess.run(['git', 'cat-file', '-e', f'{commit}^{{commit}}'], cwd=ROOT, stderr=T531.subprocess.DEVNULL).returncode == 0:
        texts = T531.blobs(commit, [p for p in T531.tree(commit, 'static/1-0-exe/code') if p.endswith('.asm')])
    else:
        texts = {str(p): p.read_text() for p in (ROOT / 'static/1-0-exe/code').glob('seg_*.asm')}
    for _, text in sorted(texts.items()):
        current = None
        for line in text.splitlines():
            m = T531.ROUTINE.match(line)
            if m:
                current = f'{m.group(1)}:{m.group(2)}'
                routines.setdefault(current, [])
                continue
            m = LINE.match(line)
            if m and current:
                off = int(m.group(1), 16)
                code.setdefault(current[:4], {})[off] = bytes.fromhex(m.group(2))
                routines[current].append(off)
    return code, routines


def same(listed, ran):
    if listed == b'\xcd\x21' and ran == b'\x90':
        return True                                   # T507/T511's stand-in for `int 21h`: two nops watched by a hook
    return listed == ran or (len(listed) == len(ran) and listed[0] == ran[0] and listed[0] in RELOCATED)


def mapped(trace, code):
    """{(segment, offset)} of one trace file: each CS of each machine is the segment its bytes agree with best"""
    groups = {}
    for line in trace.read_text().splitlines():
        name, cs, address, raw = line.split()
        groups.setdefault((name, int(cs, 16)), []).append((int(address, 16), bytes.fromhex(raw)))
    out, lost = set(), 0
    for (_, cs), records in groups.items():
        best, hits = None, []
        for seg, instrs in code.items():
            mine = [a - cs * 16 for a, raw in records if a - cs * 16 in instrs and same(instrs[a - cs * 16], raw)]
            if len(mine) > len(hits) or (len(mine) == len(hits) and mine and abs(int(seg, 16) - cs) < abs(int(best, 16) - cs)):
                best, hits = seg, mine
        if hits and len(hits) * 2 >= len(records):
            out.update((best, o) for o in hits)
        else:
            lost += len(records)
    return out, lost


def ranges(offsets, order):
    """`order` (a routine's offsets) restricted to `offsets`, as `AAAA-BBBB` runs of consecutive instructions"""
    runs, last = [], None
    for i, o in enumerate(order):
        if o in offsets:
            if last == i - 1 and runs:
                runs[-1][1] = o
            else:
                runs.append([o, o])
            last = i
    return ' '.join(f'{a:04X}' if a == b else f'{a:04X}-{b:04X}' for a, b in runs)


def offsets_of(text, order):
    out = set()
    for part in text.split():
        a, _, b = part.partition('-')
        out.update(o for o in order if int(a, 16) <= o <= int(b or a, 16))
    return out


def status(got, order):
    if not got:
        return 'none'
    if len(got) >= 0.9 * len(order):
        return 'run'
    return 'stub' if got == {order[0]} else 'partial'


def table(rule, executed, main_tasks, routines):
    """the census rows from T531's rows (`rule`: {routine: {instructions, area, class, callers}}) and `executed`: {(task, routine): set of offsets}"""
    by_routine = {}
    for (task, r), got in executed.items():
        by_routine.setdefault(r, {})[task] = got
    held = {f'{seg}:{o}': t for t, (seg, offs) in IN_PROGRESS.items() for o in offs.split()}
    rows = []
    for r in sorted(routines):
        order, tasks = routines[r], by_routine.get(r, {})
        every = set().union(*tasks.values()) if tasks else set()
        main = set().union(set(), *[g for t, g in tasks.items() if t in main_tasks])
        s = status(every, order)
        where = '' if s in ('none', 'stub') else 'main' if status(main, order) == s and main >= every else 'pending'
        best = sorted((t for t in tasks if len(tasks[t]) > 1 or len(order) == 1), key=lambda t: (-len(tasks[t]), t))
        holder = held.get(r, '') if s != 'run' else ''
        x = rule[r]
        rows.append({'routine': r, 'instructions': len(order), 'area': x['area'], 't531_rule': x['class'], 'status': s, 'where': where, 'executed': len(every),
                     'executed_main': len(main), 'tasks': ' '.join(best[:4]), 'holder': holder, 'callers': x['callers'] if s != 'run' else '',
                     'missing': ranges(set(order) - every, order) if s == 'partial' or (s == 'run' and len(every) < len(order)) else ''})
    return rows


def render(rows):
    return '\t'.join(HEADER) + '\n' + ''.join('\t'.join(str(r[h]) for h in HEADER) + '\n' for r in rows)


def parse(text):
    return [dict(zip(HEADER, line.split('\t'))) for line in text.splitlines()[1:]]


def totals(rows):
    out = {'routines': len(rows), 'instructions': sum(int(r['instructions']) for r in rows)}
    for key, pick in [('status', lambda r: r['status']), ('status_where', lambda r: f"{r['status']}/{r['where']}" if r['where'] else r['status'])]:
        counts = {}
        for r in rows:
            c = counts.setdefault(pick(r), [0, 0])
            c[0] += 1
            c[1] += int(r['instructions'])
        out[key] = dict(sorted(counts.items()))
    out['left'] = [r['routine'] for r in rows if r['status'] != 'run' and not r['holder']]
    return out


def read_executed(text, routines):
    out = {}
    for line in text.splitlines()[1:]:
        task, r, part = line.split('\t')
        out[(task, r)] = offsets_of(part, routines[r])
    return out


def rule_rows(main, branches):
    rows = T531.derive(T531.inputs(main, branches))
    return {x['routine']: {'instructions': x['instructions'], 'area': x['area'], 'class': x['class'], 'callers': ' '.join(x['callers'][:6])} for x in rows}


def record(work):
    main, branches = common.heads()
    code, routines = listings()
    commands = json.loads((work / 'commands.json').read_text())
    executed, unmapped = {}, 0
    for c in commands:
        m = re.search(r'runs/(T\d+)/', c['command'])
        trace = work / f"trace/{c['n']}.txt"
        if not m or not trace.exists():
            continue
        hits, lost = mapped(trace, code)
        unmapped += lost
        for r, order in routines.items():
            got = {o for o in order if (r[:4], o) in hits}
            if got:
                executed.setdefault((m.group(1), r), set()).update(got)
    main_tasks = sorted({p.split('/')[1] for p in git('ls-tree', '-r', '--name-only', main, '--', 'runs').split() if re.match(r'runs/T\d+/', p)} & {t for t, _ in executed})
    RAN.write_text('task\troutine\texecuted\n' + ''.join(f'{t}\t{r}\t{ranges(got, routines[r])}\n' for (t, r), got in sorted(executed.items())))
    rows = table(rule_rows(main, branches), executed, set(main_tasks), routines)
    TSV.write_text(render(rows))
    meta = {'schema': 'reading-census/2', 'main': main, 'branches': branches, 'main_tasks': main_tasks, 'in_progress': {t: f'{s}: {o}' for t, (s, o) in IN_PROGRESS.items()},
            'commands': len(commands), 'failed': [f"{c['command']} -> {c['exit']}" for c in commands if c['exit'] != 0], 'unmapped_instructions': unmapped, **totals(rows)}
    META.write_text(json.dumps(meta, indent=1) + '\n')


def problems_and_note():
    meta = json.loads(META.read_text())
    _, routines = listings(meta['main'])
    rows = parse(TSV.read_text())
    problems = []
    if [r['routine'] for r in rows] != sorted(routines):
        problems.append('the table does not hold the routines of the listings')
        return problems, ''
    rule = {r['routine']: {'area': r['area'], 'class': r['t531_rule'], 'callers': r['callers']} for r in rows}
    executed = read_executed(RAN.read_text(), routines)
    fresh = table(rule, executed, set(meta['main_tasks']), routines)
    for r in fresh:
        if r['status'] == 'run':
            r['callers'] = ''
    if render(fresh) != TSV.read_text():
        problems.append('the table is not what the executed record and the listings give')
    if any(meta[k] != v for k, v in totals(rows).items()):
        problems.append('the totals are not the table\'s')
    note = 'from the record and the listings'
    commits = [meta['main'], *meta['branches'].values()]
    if all(T531.subprocess.run(['git', 'cat-file', '-e', f'{c}^{{commit}}'], cwd=ROOT, stderr=T531.subprocess.DEVNULL).returncode == 0 for c in commits):
        again = rule_rows(meta['main'], meta['branches'])
        if any(again[r['routine']]['class'] != r['t531_rule'] or again[r['routine']]['area'] != r['area'] for r in rows):
            problems.append('T531\'s classes are not what the commits give')
        note += ', and T531\'s classes from the commits'
    return problems, note


def check():
    problems, note = problems_and_note()
    for p in problems:
        print('FAIL', p)
    if problems:
        return 1
    meta = json.loads(META.read_text())
    print(f"T576 ok: {meta['routines']} routines, {note}: " + ', '.join(f'{k} {v[0]}' for k, v in meta['status_where'].items()))
    return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--record', type=Path)
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    if a.record:
        if META.exists() or TSV.exists() or RAN.exists():
            raise SystemExit('the records exist: they are never overwritten')
        record(a.record)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
