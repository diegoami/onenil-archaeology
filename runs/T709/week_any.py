#!/usr/bin/env python3
"""T709: week.py for a further start image onenil names, without touching week.py while its runs are going.

    python3 runs/T709/week_any.py mNN <sha256>

The image is read from .cache/oracle/T709/img/newgame-mNN.1-0 (copy it from the Drive, `oracle/T709/newgame-mNN.1-0`). The caller holds .cache/capture.lock. The record
is runs/T709/newgame-mNN-r0001.json, in the form of m01's and m02's; private output and the snapshot (every 15 minutes, a restart goes on) are in .cache/oracle/T709.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import week  # noqa: E402

if __name__ == '__main__':
    name, digest = sys.argv[1], sys.argv[2]
    week.IMAGES[name] = digest
    week.main()
