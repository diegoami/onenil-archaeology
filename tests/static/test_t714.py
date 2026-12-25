import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def run(mode):
    return subprocess.run([sys.executable, str(ROOT / 'runs/T714/check.py'), mode], cwd=ROOT, capture_output=True, text=True)


def test_check():
    r = run('--check')
    assert r.returncode == 0, r.stdout + r.stderr


def test_mutations_are_refused():
    r = run('--mutation')
    assert r.returncode == 0, r.stdout + r.stderr
