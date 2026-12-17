#!/usr/bin/env python3
"""Whether a change needs the heavy CI jobs (the test chunks and the run checkers).

    git diff --name-only HEAD^1 HEAD | python3 tools/ci_scope.py        prints `heavy=true` or `heavy=false`

A change is docs-only, and `heavy=false`, when every changed file is under `docs/` or is `CLAUDE.md` or `README.md` at the root. Nothing the tests or the
checkers read lives there (no test reads the contents of `docs/`), and `tools/check_originals.py` and the generated-file checks still run in the `fast` job.
`findings/`, `static/`, `runs/`, `tests/`, `tools/` and `.github/` are never docs-only: the week graph reads the findings and the static documents (#590 failed on
that). An empty list is heavy.
"""
import sys


def docs_only(path):
    return path.startswith('docs/') or path in ('CLAUDE.md', 'README.md')


def heavy(paths):
    paths = [p.strip() for p in paths if p.strip()]
    return not paths or not all(docs_only(p) for p in paths)


if __name__ == '__main__':
    print('heavy=' + ('true' if heavy(sys.stdin.read().splitlines()) else 'false'))
