"""T576: what trace.py and census.py share: the commits, and T531's census module."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
META = HERE / 'meta-r0001.json'
sys.dont_write_bytecode = True

_spec = importlib.util.spec_from_file_location('t576_t531', ROOT / 'runs/T531/census.py')
T531 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T531)
T531.INVENTORY = (*T531.INVENTORY, 'F571.md')
git = T531.git


def heads():
    """(main, {branch: commit}): the record's, else origin's now (T531's rule, without this task's branch)"""
    if META.exists():
        meta = json.loads(META.read_text())
        return meta['main'], meta['branches']
    main = git('rev-parse', 'origin/main').strip()
    branches = {k: v for k, v in T531.queued(main).items() if not k.endswith(('T576-census', 't531-census'))}
    return main, branches
