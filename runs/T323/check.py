#!/usr/bin/env python3
"""T323: the new-game oracle record's checker (the entry CI and the task's Done-when run).

    python3 runs/T323/check.py --check

Validates runs/T323/newgame-r0001.jsonl without the original's files; with the pinned title state and the
game files under .cache it also repeats the first row byte for byte (run.py's check). See run.py."""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("t323run", HERE / "run.py")
run = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run)

if __name__ == "__main__":
    if sys.argv[1:] != ["--check"]:
        raise SystemExit(__doc__)
    run.check()
