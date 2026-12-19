#!/usr/bin/env python3
"""T304: the cross-reference of the match routines that are read but not named by `segment:address` (`findings/F299.md`): its claims against the findings, the task checkers and the record.

    python3 runs/T304/check.py --check       every row of the three tables of F299: the routine is in the week graph; a finding named as a reader has a source list that covers it; a task named as a reader pins an
                                             instruction of it (`CITED` of `runs/T<n>/check.py`); a routine named only by mention is named in each finding or doc given; the tables equal the record
    python3 runs/T304/check.py --record      write xref-r0002.tsv, the derivation (`T304_GRAPH` names the week graph of the commit it is derived at; xref-r0001.tsv is superseded: its derivation missed the CITED lists that are in a module of their own)

The derivation is `derive.py` (the audit's method, `docs/uncited-audit.md`). Nothing of the executable is read.
"""
import argparse
import importlib.util
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't304_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


DERIVE = _load('derive')
FINDING = ROOT / 'findings/F299.md'
RECORD = HERE / 'xref-r0002.tsv'
TABLES = ('range', 'bare-read', 'bare-named')


def parse(text):
    """The rows of the three tables of the finding: {table: [(routine, [readers as written], [tasks as written])]} (a table starts at its `| Routine |` line)."""
    out, current = {}, None
    heads = [i for i, line in enumerate(text.splitlines()) if line.startswith('| Routine |')]
    lines = text.splitlines()
    for k, i in enumerate(heads):
        current = TABLES[k]
        out[current] = []
        for line in lines[i + 2:]:
            m = re.match(r'\| `([0-9A-F]{4}:[0-9A-F]{4})` \| (.*) \|$', line)
            if not m:
                break
            cell = m.group(2)
            first, _, second = cell.partition(' · ')
            readers = [x.strip() for x in first.split(',') if x.strip()]
            tasks = [x.strip() for x in second.split(',') if x.strip()]
            if current == 'bare-read':                       # this table gives the tasks only
                readers, tasks = [], readers + tasks
            out[current].append((m.group(1), readers, tasks))
    return out


def find_text(name, files=None):
    for pattern in (f'findings/{name}.md', f'findings/{name}-*.md', f'docs/{name}.md', f'static/1-0-exe/{name}.md'):
        for path in sorted(ROOT.glob(pattern)):
            return path.read_text()
    return None


def table_problems(tables=None, derive=DERIVE):
    """The problems of the claims of the tables against the repository."""
    problems = []
    tables = parse(FINDING.read_text()) if tables is None else tables
    graph = {r['routine'] for r in derive.graph_rows()}
    texts = derive.findings()
    lists = derive.source_lists(texts)
    pins = derive.checkers()
    for table in TABLES:
        for routine, readers, tasks in tables.get(table, []):
            seg, off = routine.split(':')
            o = int(off, 16)
            if routine not in graph:
                problems.append(f'{routine} is not a routine of the week graph')
            if table == 'bare-named':
                for name in readers:
                    text = find_text(name)
                    if text is None or not re.search(rf'(?<![0-9A-Fa-f]){off}(?![0-9A-Fa-f])', text):
                        problems.append(f'{routine}: {name} does not name it')
                continue
            if table == 'range' and not readers:
                problems.append(f'{routine}: a range row without a finding')
            if table == 'bare-read' and not tasks:
                problems.append(f'{routine}: a bare row without a task')
            for name in readers:
                if not any(lo <= o <= hi and who == name for lo, hi, who in lists.get(seg, [])):
                    problems.append(f'{routine}: the source lists of {name} do not cover it')
            for task in tasks:
                if task not in pins.get(routine, []):
                    problems.append(f'{routine}: the checker of {task} pins no instruction of it')
    return problems


def table_lines(tables):
    out = []
    for table in TABLES:
        for routine, readers, tasks in tables.get(table, []):
            out.append('\t'.join([table, routine, ' '.join(readers), ' '.join(tasks)]))
    return out


def record_problems(tables=None, record=None):
    tables = parse(FINDING.read_text()) if tables is None else tables
    record = RECORD.read_text().splitlines() if record is None else record
    want = table_lines(tables)
    if record != want:
        return [f'the record holds {len(record)} lines, the tables of F299 {len(want)} (or they differ)']
    return []


def derived_lines():
    """The derivation at this commit (what `--record` writes): the tables as F299 lists them."""
    out = []
    for routine, kind, cls, by_range, tasks, bare in DERIVE.derive():
        table = 'range' if kind == 'range' else ('bare-read' if cls == 'read' else 'bare-named')
        readers = by_range if table == 'range' else ([] if table == 'bare-read' else bare[:4])
        out.append('\t'.join([table, routine, ' '.join(readers), ' '.join(tasks if table != 'bare-named' else [])]))
    order = {t: i for i, t in enumerate(TABLES)}
    return sorted(out, key=lambda l: (order[l.split('\t')[0]], l.split('\t')[1]))


def check():
    problems = table_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    tables = parse(FINDING.read_text())
    print('T304 ok: ' + ', '.join(f'{len(tables[t])} {t}' for t in TABLES) + ' routines; every claim holds; the record equals the tables')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    args = ap.parse_args()
    if args.record:
        if RECORD.exists():
            print(f'{RECORD.name} exists: records are never overwritten (rule 13)')
            return 1
        RECORD.write_text('\n'.join(derived_lines()) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
