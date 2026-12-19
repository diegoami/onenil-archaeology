#!/usr/bin/env python3
"""T367: the cross-reference of the 36 watched-engine routines of onenil T205's A8 list (`findings/F362.md`): its claims against the findings, the task modules and the record.

    python3 runs/T367/check.py --check       every row of the four tables of F362: the routine is in the week graph; a task named as a reader cites 90% of its instructions (partial: 10% to 90%) or pins it whole (`CITED` of a `runs/T<n>` module); a finding named
                                             as a cover has a source list that holds the address; a mention names the four digits; the tables equal the record
    python3 runs/T367/check.py --record      write xref-r0001.tsv, the derivation at this commit (append-only: refuses to overwrite; `T367_GRAPH` names the week graph of the commit it is derived at)

The derivation is `derive.py` (the audit's and T304's method). Nothing of the executable is read.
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
    spec = importlib.util.spec_from_file_location(f't367_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


DERIVE = _load('derive')
FINDING = ROOT / 'findings/F362.md'
RECORD = HERE / 'xref-r0001.tsv'
TABLES = ('read', 'partial', 'covered', 'named')


def parse(text):
    """The rows of the four tables of the finding: {table: [(routine, area, covers, tasks, mentions)]}; a table starts at its `| Routine |` line."""
    out = {}
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if line.startswith('| Routine |')]
    for k, i in enumerate(heads):
        table = TABLES[k]
        out[table] = []
        for line in lines[i + 2:]:
            m = re.match(r'\| `([0-9A-F]{4}:[0-9A-F]{4})` \| (\w+) \| (.*?) \| (.*?) \| (.*?) \|$', line)
            if not m:
                break
            split = lambda cell: [x.strip() for x in cell.split(',') if x.strip() and x.strip() != '-']
            out[table].append((m.group(1), m.group(2), split(m.group(3)), split(m.group(4)), split(m.group(5))))
    return out


def find_text(name):
    for pattern in (f'findings/{name}.md', f'findings/{name}-*.md', f'docs/{name}.md', f'static/1-0-exe/{name}.md'):
        for path in sorted(ROOT.glob(pattern)):
            return path.read_text()
    return None


def table_problems(tables=None, derive=DERIVE):
    """The problems of the claims of the tables against the repository."""
    problems = []
    tables = parse(FINDING.read_text()) if tables is None else tables
    graph = derive.graph()
    texts = {Path(f).name: Path(f).read_text() for f in sorted((ROOT / 'findings').glob('*.md'))}
    lists = derive.source_lists(texts)
    pins = derive.checkers()
    cov = derive.coverage()
    for table in TABLES:
        for routine, area, covers, tasks, mentions in tables.get(table, []):
            seg, off = routine.split(':')
            o = int(off, 16)
            if routine not in graph:
                problems.append(f'{routine} is not a routine of the week graph')
            elif graph[routine]['area'] != area:
                problems.append(f'{routine}: the area is {graph[routine]["area"]}, not {area}')
            if table in ('read', 'partial') and not tasks:
                problems.append(f'{routine}: a {table} row without a task')
            mine = cov.get(routine, {})
            if table == 'read' and not any(mine.get(t, (0, 1))[0] >= derive.FULL * mine[t][1] for t in tasks if t in mine):
                problems.append(f'{routine}: no named task cites 90% of its instructions or pins it whole')
            if table == 'partial' and (any(n >= derive.FULL * tot for n, tot in mine.values()) or not any(mine.get(t, (0, 1))[0] >= derive.PART * mine[t][1] for t in tasks if t in mine)):
                problems.append(f'{routine}: a partial row needs a task citing 10% to 90% and none citing more')
            if table in ('covered', 'named') and any(n >= derive.PART * tot for n, tot in mine.values()):
                problems.append(f'{routine}: a task cites at least 10% of it, the row says {table}')
            if table == 'covered' and (not covers or tasks):
                problems.append(f'{routine}: a covered row needs a cover and no task')
            if table == 'named' and (covers or tasks or not mentions):
                problems.append(f'{routine}: a named row needs mentions only')
            for name in covers:
                if not any(lo <= o <= hi and who == name for lo, hi, who in lists.get(seg, [])):
                    problems.append(f'{routine}: the source lists of {name} do not cover it')
            for task in tasks:
                if task not in cov.get(routine, {}):
                    problems.append(f'{routine}: the module of {task} pins no instruction of it')
            for name in mentions:
                text = find_text(name)
                if text is None or not re.search(rf'(?<![0-9A-Fa-f]){off}(?![0-9A-Fa-f])', text):
                    problems.append(f'{routine}: {name} does not name it')
    return problems


def table_lines(tables):
    out = []
    for table in TABLES:
        for routine, area, covers, tasks, mentions in tables.get(table, []):
            out.append('\t'.join([table, routine, area, ' '.join(covers), ' '.join(tasks), ' '.join(mentions)]))
    return out


def record_problems(tables=None, record=None):
    tables = parse(FINDING.read_text()) if tables is None else tables
    record = RECORD.read_text().splitlines() if record is None else record
    want = table_lines(tables)
    if record != want:
        return [f'the record holds {len(record)} lines, the tables of F362 {len(want)} (or they differ)']
    return []


def derived_lines():
    """The derivation (what `--record` writes): the tables as F362 lists them."""
    rows = {t: [] for t in TABLES}
    for routine, area, status, cls, covers, tasks, mentions, touched in DERIVE.derive():
        table = cls if cls in TABLES else 'named'
        rows[table].append((routine, area, covers if table != 'named' else [], tasks if table in ('read', 'partial') else [], mentions[:4]))
    out = []
    for table in TABLES:
        for routine, area, covers, tasks, mentions in sorted(rows[table]):
            out.append('\t'.join([table, routine, area, ' '.join(covers), ' '.join(tasks), ' '.join(mentions if table == 'named' else [])]))
    return out


def check():
    problems = table_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    tables = parse(FINDING.read_text())
    print('T367 ok: ' + ', '.join(f'{len(tables[t])} {t}' for t in TABLES) + ' routines; every claim holds; the record equals the tables')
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
