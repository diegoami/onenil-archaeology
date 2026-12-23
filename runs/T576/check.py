#!/usr/bin/env python3
"""T576 (F571): the record's check (the entry CI and the task's Done-when run): `python3 runs/T576/check.py --check`. See census.py."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import census  # noqa: E402

if __name__ == '__main__':
    if sys.argv[1:] != ['--check']:
        raise SystemExit(__doc__)
    sys.exit(census.check())
