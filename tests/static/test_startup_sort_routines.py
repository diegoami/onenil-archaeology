"""F481: the qualification step, the sorts, the timer interrupt, the card step and the start-up allocations (T486), the model against the listing's machine code."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_t486_check_passes():
    out = subprocess.run([sys.executable, '-B', str(ROOT / 'runs/T486/check.py'), '--check'], capture_output=True, text=True, cwd=ROOT)
    assert out.returncode == 0, out.stdout + out.stderr
