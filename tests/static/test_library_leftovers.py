"""F538: the library leftovers (T543), the model against the listing's machine code."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_t543_check_passes():
    out = subprocess.run([sys.executable, '-B', str(ROOT / 'runs/T543/check.py'), '--check'], capture_output=True, text=True, cwd=ROOT)
    assert out.returncode == 0, out.stdout + out.stderr
