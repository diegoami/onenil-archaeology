"""The CI's two small helpers: `tools/ci_chunks.py` (the test files dealt into parallel chunks) and `tools/ci_scope.py` (a docs-only change skips the heavy jobs)."""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'tools' / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


chunks = _load('ci_chunks')
scope = _load('ci_scope')
WORKFLOW = (ROOT / '.github/workflows/ci.yml').read_text()


@pytest.mark.parametrize('n', [1, 2, 6, 7, 8, 40])
def test_every_test_file_is_in_exactly_one_chunk(n):
    files = chunks.test_files()
    dealt, _ = chunks.deal(files, chunks.load_weights(), n)
    flat = [f for c in dealt for f in c]
    assert sorted(flat) == files and len(flat) == len(set(flat))


def test_the_chunks_are_balanced_within_the_heaviest_file():
    files, weights = chunks.test_files(), chunks.load_weights()
    n = int(re.search(r'ci_chunks\.py (\d+) ', WORKFLOW).group(1))
    _, loads = chunks.deal(files, weights, n)
    heaviest = max(weights.get(f, chunks.DEFAULT) for f in files)
    assert max(loads) <= sum(loads) / n + heaviest


def test_the_deal_is_deterministic():
    files, weights = chunks.test_files(), chunks.load_weights()
    assert chunks.deal(files, weights, 6) == chunks.deal(list(reversed(files)), weights, 6)


def test_a_file_the_table_does_not_know_weighs_the_default():
    files, weights = chunks.test_files() + ['tests/static/test_a_new_task.py'], chunks.load_weights()
    dealt, loads = chunks.deal(files, weights, 6)
    assert sum(1 for c in dealt if 'tests/static/test_a_new_task.py' in c) == 1
    assert sum(loads) == sum(max(weights.get(f, chunks.DEFAULT), chunks.MINIMUM) for f in files)


def test_the_workflow_uses_the_chunk_count_it_deals():
    assert len(re.findall(r'ci_chunks\.py (\d+) ', WORKFLOW)) == 1
    n = int(re.search(r'ci_chunks\.py (\d+) ', WORKFLOW).group(1))
    listed = re.search(r'chunk: \[([0-9, ]+)\]', WORKFLOW).group(1)
    assert [int(x) for x in listed.split(',')] == list(range(n))


def test_every_checker_line_runs_in_exactly_one_shard():
    listed = [int(x) for x in re.search(r'shard: \[([0-9, ]+)\]', WORKFLOW).group(1).split(',')]
    shards = int(re.search(r'SHARDS: "(\d+)"', WORKFLOW).group(1))
    assert listed == list(range(shards))
    # the workflow's own python3 function, run over its own checker lines with a `command python3` that only records them
    job = WORKFLOW[WORKFLOW.index('          line=0\n'):]
    script = '\n'.join(line[10:] for line in job.splitlines() if line.startswith('          '))
    lines = [line.strip() for line in script.splitlines() if line.startswith('python3 ')]
    ran = []
    for shard in listed:
        stub = 'command() { shift; echo "RAN $*"; }\n'
        out = subprocess.run(['bash', '-c', stub + script], capture_output=True, text=True, env={'SHARD': str(shard), 'SHARDS': str(shards), 'PATH': '/usr/bin:/bin'}, cwd=ROOT)
        assert out.returncode == 0, out.stderr
        ran += ['python3 ' + line[4:] for line in out.stdout.splitlines() if line.startswith('RAN ')]
    assert lines and sorted(ran) == sorted(lines)


def test_the_chunk_script_prints_the_files_of_a_chunk():
    out = subprocess.run([sys.executable, str(ROOT / 'tools/ci_chunks.py'), '6', '0'], capture_output=True, text=True, cwd=ROOT)
    assert out.returncode == 0 and out.stdout.split() == chunks.deal(chunks.test_files(), chunks.load_weights(), 6)[0][0]


@pytest.mark.parametrize('paths,expected', [
    (['docs/handover.md'], False),
    (['docs/tasks/T270.md', 'docs/uncited-audit.md', 'CLAUDE.md', 'README.md'], False),
    (['docs/handover.md', 'findings/F262.md'], True),
    (['findings/F262.md'], True),                      # the week graph reads the findings
    (['static/1-0-exe/week.md'], True),
    (['runs/T267/check.py'], True),
    (['.github/workflows/ci.yml'], True),
    (['tools/ci_scope.py'], True),
    (['notes/README.md'], True),                       # only the root README is docs
    (['docsx/readme.md'], True),
    ([], True),
])
def test_only_docs_changes_skip_the_heavy_jobs(paths, expected):
    assert scope.heavy(paths) is expected


def test_the_scope_script_reads_the_file_list_from_stdin():
    for text, want in (('docs/a.md\nCLAUDE.md\n', 'heavy=false'), ('docs/a.md\nruns/T1/x.py\n', 'heavy=true'), ('', 'heavy=true')):
        out = subprocess.run([sys.executable, str(ROOT / 'tools/ci_scope.py')], input=text, capture_output=True, text=True)
        assert out.stdout.strip() == want
