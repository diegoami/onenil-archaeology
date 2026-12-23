#!/usr/bin/env python3
"""Which test files one CI chunk runs.

    python3 tools/ci_chunks.py N I          the test files of chunk I (0-based) of N, one per line
    python3 tools/ci_chunks.py N --report   the load of each chunk (seconds) and its files
    python3 tools/ci_chunks.py N --check    every test file is in exactly one chunk (exit 1 if not)

The CI runs the test suite as N parallel jobs (`.github/workflows/ci.yml`). The files are dealt out by weight: the seconds each file took in
`tools/ci_weights.json` (measured 2026-12-23, one pytest process per file, without the original files, as CI runs them), heaviest first, each to
the lightest chunk so far (ties: the lower chunk). A test file the table does not know (a new task's) weighs DEFAULT seconds: new files are usually
heavy mutation suites. The deal is deterministic for a given set of files, so every job computes the same chunks. Refresh the table when the heavy
files change: time `python3 -B -m pytest -q <file>` for each file in a checkout with no `.cache`, and write the rounded seconds.
"""
import heapq
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = 120
MINIMUM = 1


def test_files(root=ROOT):
    return sorted(p.relative_to(root).as_posix() for p in (root / 'tests').rglob('test_*.py'))


def load_weights(root=ROOT):
    return json.loads((root / 'tools' / 'ci_weights.json').read_text())


def deal(files, weights, n):
    """The files of the n chunks (lists of paths) and their loads."""
    heap = [(0, i) for i in range(n)]
    chunks = [[] for _ in range(n)]
    for f in sorted(files, key=lambda f: (-weights.get(f, DEFAULT), f)):
        load, i = heapq.heappop(heap)
        chunks[i].append(f)
        heapq.heappush(heap, (load + max(weights.get(f, DEFAULT), MINIMUM), i))
    loads = [sum(max(weights.get(f, DEFAULT), MINIMUM) for f in c) for c in chunks]
    return [sorted(c) for c in chunks], loads


def main(argv):
    n = int(argv[1])
    files, weights = test_files(), load_weights()
    chunks, loads = deal(files, weights, n)
    if argv[2] == '--report':
        for i, (c, load) in enumerate(zip(chunks, loads)):
            print(f'chunk {i}: {load} s, {len(c)} files: {" ".join(c[:3])}{" ..." if len(c) > 3 else ""}')
        print(f'unknown files (weight {DEFAULT}): {[f for f in files if f not in weights]}')
        return 0
    if argv[2] == '--check':
        flat = [f for c in chunks for f in c]
        ok = sorted(flat) == files and len(flat) == len(set(flat))
        print('ok' if ok else 'FAIL: a test file is in no chunk or in two')
        return 0 if ok else 1
    print('\n'.join(chunks[int(argv[2])]))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
