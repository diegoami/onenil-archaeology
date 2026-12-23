#!/usr/bin/env python3
"""T576: run every checker of main and the queued branches under the tracer, in an export of their files (nothing is checked out or merged).

    python3 runs/T576/trace.py WORKDIR [--jobs 3] [--only T123,T456]

WORKDIR (outside the repository) gets tree/ (main's files with each branch's new files), trace/<n>.txt and log/<n>.txt for each command, and commands.json
(the command, its task, where its files come from, its exit code). A command already there with exit code 0 is not run again.
The commands are the `python3 ...` lines of every tree's ci.yml, and `check.py --check` of a task directory that imports Unicorn and has no line."""
import argparse
import concurrent.futures
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import common  # noqa: E402


def export(work, main, branches):
    tree = work / 'tree'
    origin = {}
    if not tree.exists():
        tree.mkdir(parents=True)
        data = subprocess.run(['git', 'archive', main], cwd=ROOT, check=True, stdout=subprocess.PIPE).stdout
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            tar.extractall(tree, filter='tar')
        for name, commit in branches.items():
            base = common.git('merge-base', main, commit).strip()
            for path in common.git('diff', '--name-only', '--diff-filter=AM', base, commit, '--', 'findings', 'runs', 'tools', 'static', 'tests').split():
                if not (tree / path).exists():
                    (tree / path).parent.mkdir(parents=True, exist_ok=True)
                    (tree / path).write_bytes(subprocess.run(['git', 'cat-file', 'blob', f'{commit}:{path}'], cwd=ROOT, check=True, stdout=subprocess.PIPE).stdout)
                    origin[path] = name
        subprocess.run('git init -q && git add -A && git -c user.name=t576 -c user.email=t576@localhost commit -qm export', cwd=tree, shell=True, check=True)
        (work / 'origin.json').write_text(json.dumps(origin))
    return tree


def commands(work, main, branches):
    lines = []
    for commit in [main, *branches.values()]:
        for line in common.git('show', f'{commit}:.github/workflows/ci.yml').splitlines():
            m = re.match(r'\s*python3 ((?:-B )?(?:runs|tools)/\S+\.py(?: .*)?)$', line)
            if m and m.group(1) not in lines and 'ci_' not in m.group(1):
                lines.append(m.group(1))
    have = {m.group(1) for line in lines for m in [re.search(r'runs/(T\d+)/', line)] if m}
    for d in sorted((work / 'tree/runs').glob('T*')):
        if d.name not in have and (d / 'check.py').exists() and any('unicorn' in p.read_text(errors='replace') for p in d.glob('*.py')):
            lines.append(f'runs/{d.name}/check.py --check')
    return lines


def run(work, n, line):
    trace, log = work / f'trace/{n}.txt', work / f'log/{n}.txt'
    trace.unlink(missing_ok=True)
    env = dict(os.environ, PYTHONPATH=str(HERE), T576_TRACE=str(trace), PYTHONDONTWRITEBYTECODE='1')
    start = time.time()
    with open(log, 'w') as out:
        try:
            code = subprocess.run(['python3', *line.split()], cwd=work / 'tree', env=env, stdout=out, stderr=subprocess.STDOUT, timeout=7200).returncode
        except subprocess.TimeoutExpired:
            code = 'timeout'
    return code, round(time.time() - start)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('work', type=Path)
    p.add_argument('--jobs', type=int, default=3)
    p.add_argument('--only')
    a = p.parse_args()
    work = a.work.resolve()
    head, branches = common.heads()
    export(work, head, branches)
    (work / 'trace').mkdir(exist_ok=True)
    (work / 'log').mkdir(exist_ok=True)
    state = work / 'commands.json'
    done = {c['command']: c for c in json.loads(state.read_text())} if state.exists() else {}
    todo = []
    for line in commands(work, head, branches):
        if a.only and not any(f'runs/{t}/' in line for t in a.only.split(',')):
            continue
        if done.get(line, {}).get('exit') != 0:
            n = done.get(line, {}).get('n', len(done))
            done[line] = {'n': n, 'command': line, 'exit': None}
            todo.append((n, line))
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        futures = {pool.submit(run, work, n, line): line for n, line in todo}
        for f in concurrent.futures.as_completed(futures):
            line = futures[f]
            done[line]['exit'], done[line]['seconds'] = f.result()
            state.write_text(json.dumps(sorted(done.values(), key=lambda c: c['n']), indent=1))
            print(done[line]['n'], done[line]['exit'], done[line]['seconds'], line, flush=True)


if __name__ == '__main__':
    main()
