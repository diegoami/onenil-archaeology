#!/usr/bin/env python3
"""Mutation probe of a task checker: every candidate mutation of its code must be killed by the task's tests.

    python3 -B tools/mutation_probe.py <runs/T<nn>/check.py> <tests/static/test_<x>.py> [start] [stop]

For the checker's code after its `CITED = [ ... ]` table (up to `def main(`) it makes one mutant per number (+1), comparison, arithmetic operator, `and`/`or`/`not`/`in`/`True`/`False`
and plain string (an `X` appended), runs the tests against each mutant (the mutant is loaded in place of the checker through a hook on `importlib.util.spec_from_file_location`; the heavy
task checkers the file loads with `T<nn> = _load(<nn>)` are loaded once and shared) and prints `KILLED` or `SURVIVED` for each, and the survivors at the end. A survivor is fixed by a test, or by
simplifying the code (an equivalent mutant is a redundant condition or constant: restructure so that nothing is redundant). Zero survivors is a gate (docs/handover.md). The mutant is written
to `<runs dir>/_probe_check.py` while it runs (untracked: never commit it; it is removed at the end). Use `start`/`stop` (indices of the mutants) to run it in parts; run one heavy job at a time
(the memory limit is shared). A mutant that does not compile is skipped.
"""
import sys, io, tokenize, importlib.util, builtins, re, os, time, hashlib
sys.dont_write_bytecode = True
check_path, test_path = sys.argv[1], sys.argv[2]
check_suffix = '/'.join(check_path.split('/')[-3:])             # runs/T<nn>/check.py, whatever the path given
task_key = 't' + re.search(r'T(\d+)', check_path).group(1)         # the key of the checker in sys.modules
start = int(sys.argv[3]) if len(sys.argv) > 3 else 0
stop = int(sys.argv[4]) if len(sys.argv) > 4 else 10**9
src = open(check_path).read()
# cache the loaded task checkers
spec = importlib.util.spec_from_file_location('orig_check', check_path); orig = importlib.util.module_from_spec(spec); spec.loader.exec_module(orig)
builtins._CACHE = {int(n): getattr(orig, f'T{n}') for n in re.findall(r'^T\d+ = _load\((\d+)\)$', src, flags=re.M)}
cached = re.sub(r"^(T\d+) = _load\((\d+)\)$", r"\1 = _CACHE[\2]", src, flags=re.M)
lines = cached.splitlines(keepends=True)
# the code region: after the CITED table, before main()
lo = next(i for i, l in enumerate(lines) if i > next(j for j, m in enumerate(lines) if m.startswith('CITED = ['))and l.startswith(']'))
hi = next(i for i, l in enumerate(lines) if l.startswith('def main('))
toks = list(tokenize.generate_tokens(io.StringIO(cached).readline))
muts = []
OPS = {'==': '!=', '!=': '==', '<=': '<', '>=': '>', '<': '<=', '>': '>=', '+': '-', '-': '+', '|': '&', '&': '|', '>>': '<<', '//': '*', '%': '+', '*': '+'}
KW = {'and': 'or', 'or': 'and', 'not': '', 'in': 'not in', 'True': 'False', 'False': 'True'}
prev_sig = None
for t in toks:
    (r, c), (r2, c2) = t.start, t.end
    if not (lo < r <= hi) or r != r2:
        if t.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT): prev_sig = t
        continue
    s = t.string; new = None
    if t.type == tokenize.NUMBER:
        try:
            v = int(s, 0); new = (hex(v + 1) if s.lower().startswith('0x') else str(v + 1))
        except ValueError: new = None
    elif t.type == tokenize.OP and s in OPS:
        # skip unary minus / star-args / slices heuristics: only when previous token is a name, number, ) or ]
        if prev_sig is not None and (prev_sig.type in (tokenize.NAME, tokenize.NUMBER) or prev_sig.string in (')', ']')):
            new = OPS[s]
    elif t.type == tokenize.NAME and s in KW: new = KW[s]
    elif t.type == tokenize.STRING and not s.startswith(('"""', "'''", 'f', 'r', 'b')) and len(s) > 2:
        new = s[0] + s[1:-1] + 'X' + s[-1]
    if new is not None:
        muts.append((r, c, c2, s, new))
    if t.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT): prev_sig = t
# docstring-only lines skipped already (triple-quoted). Drop mutants on lines that are pure docstring continuation
print(len(muts), 'mutants', flush=True)
import pytest
survivors = []
tmp = os.path.join(os.path.dirname(check_path), '_probe_check.py')
for n, (r, c, c2, old, new) in enumerate(muts):
    if n < start or n >= stop: continue
    ls = list(lines); ls[r - 1] = ls[r - 1][:c] + new + ls[r - 1][c2:]
    text = ''.join(ls)
    try: compile(text, 'x', 'exec')
    except SyntaxError:
        continue
    # write the mutant at the checker's own path through the loader hook
    real = importlib.util.spec_from_file_location
    def hook(name, location=None, *a, **k):
        if location is not None and str(location).endswith(check_suffix):
            open(tmp, 'w').write(text); return real(name, tmp, *a, **k)
        return real(name, location, *a, **k)
    importlib.util.spec_from_file_location = hook
    for m in [k for k in sys.modules if k.startswith(os.path.splitext(os.path.basename(test_path))[0]) or k.startswith(task_key)]: del sys.modules[m]
    t0 = time.time()
    rc = pytest.main(['-x', '-q', '-p', 'no:cacheprovider', '--no-header', '-o', 'console_output_style=classic', test_path], plugins=[])
    importlib.util.spec_from_file_location = real
    status = 'KILLED' if rc != 0 else 'SURVIVED'
    print(f'[{n}] {status} line {r}: {old!r} -> {new!r}  ({time.time()-t0:.1f}s)', flush=True)
    if rc == 0: survivors.append((n, r, old, new))
if os.path.exists(tmp): os.remove(tmp)
print('SURVIVORS', len(survivors)); [print(x) for x in survivors]
