#!/usr/bin/env python3
"""Mutation probe of a task's MODEL (the rule a finding states, `runs/T<nn>/model.py`) against the routine's machine code (T256 to T260).

    python3 -B tools/model_probe.py runs/T<nn>/check.py <function> [<function> ...]

The task's `check.py` loads `model.py` as `MODEL` and has functions `<function>(model=MODEL, cases=None)` that return the list of problems found when
`model` is compared with the routine run by Unicorn (`comparison_problems` in T256 to T259, `apply_problems`, `accept_problems`, `take_problems`, `leave_problems`,
`setup_problems` in T260). For every comparison (its operator flipped), integer constant (+1) and `and`/`or` of the model's source this makes a mutant, runs the named functions
with it and prints KILLED (a problem was found or the mutant failed) or SURVIVED, and the survivors at the end. A survivor is an equivalent mutant (a redundant constant, default or
branch: restructure the model so that nothing is redundant) or a case the random states never reach (add it to the generator). The runs of the machine code do not depend on the
model, so they are cached: the first mutant pays for them. Run one heavy job at a time (the memory limit is shared). Zero survivors is the gate (docs/handover.md).
"""
import ast
import copy
import importlib.util
import json
import os
import signal
import sys

sys.dont_write_bytecode = True
check_path, names = sys.argv[1], sys.argv[2:]
spec = importlib.util.spec_from_file_location('probe_check', check_path)
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)
cache = {}
TIMEOUT = int(os.environ.get('MODEL_PROBE_TIMEOUT', '300'))


class MutantTimeout(BaseException):          # not an Exception: the checkers' own `except Exception` must not swallow it
    pass


def _timeout(signum, frame):
    raise MutantTimeout('mutant timed out')


signal.signal(signal.SIGALRM, _timeout)


def memo(owner, name):
    func = getattr(owner, name)

    def cached(*args, **kwargs):
        key = (owner.__name__, name, repr(args), repr(kwargs))
        if key not in cache:
            cache[key] = func(*args, **kwargs)
        return cache[key]
    setattr(owner, name, cached)


for name in ('machine',):
    if hasattr(check, name):
        memo(check, name)
for name in dir(check.ORACLE):
    if callable(getattr(check.ORACLE, name)) and not name.startswith('_') and getattr(getattr(check.ORACLE, name), '__module__', '') == check.ORACLE.__name__ \
            and not isinstance(getattr(check.ORACLE, name), type):
        memo(check.ORACLE, name)
model_path = check.HERE / 'model.py'
source = model_path.read_text()
tree = ast.parse(source)
sites = [(kind, node) for node in ast.walk(tree)
         for kind, ok in (('cmp', isinstance(node, ast.Compare)), ('int', isinstance(node, ast.Constant) and type(node.value) is int), ('bool', isinstance(node, ast.BoolOp))) if ok]
SWAP = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.In: ast.NotIn, ast.NotIn: ast.In,
        ast.Is: ast.IsNot, ast.IsNot: ast.Is}
lines = source.splitlines()
survivors = []
for k, (kind, node) in enumerate(sites):
    mutant_tree = copy.deepcopy(tree)
    target = next(n for n in ast.walk(mutant_tree) if hasattr(n, 'lineno') and (type(n), n.lineno, n.col_offset) == (type(node), node.lineno, node.col_offset))
    if kind == 'cmp':
        target.ops = [SWAP[type(op)]() for op in target.ops]
    elif kind == 'int':
        target.value += 1
    else:
        target.op = ast.Or() if isinstance(target.op, ast.And) else ast.And()
    module = type(sys)('mutant')
    signal.alarm(TIMEOUT)                    # a mutant that loops (or crawls) for longer than TIMEOUT seconds fails the comparison: it is killed, not a survivor
    try:
        exec(compile(ast.fix_missing_locations(mutant_tree), 'mutant', 'exec'), module.__dict__)
        killed = any(getattr(check, name)(model=module) for name in names)
    except BaseException as e:
        if isinstance(e, KeyboardInterrupt):
            raise
        killed = True
    finally:
        signal.alarm(0)
    print(k, kind, node.lineno, 'KILLED' if killed else 'SURVIVED', '' if killed else lines[node.lineno - 1].strip()[:90], flush=True)
    if not killed:
        survivors.append((k, node.lineno))
print(f'{len(sites)} mutants, {len(survivors)} survivors', survivors)
sys.exit(1 if survivors else 0)
