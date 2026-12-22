"""T567: `1B55:5284`, `6557`, `6507`, `67BD` and `678A` as entry points of their own (T513's machine, nothing stubbed)."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t567_t513_oracle', ROOT / 'runs/T513/oracle.py')
BASE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BASE)

ENTRIES = {'5284': 0x5284, '6557': 0x6557, '6507': 0x6507, '67BD': 0x67BD, '678A': 0x678A}
BASE.ENTRY.update(ENTRIES)        # this module's own copy of T513's oracle: T513's is not touched
DS_SEG, SEGS, SIZES, LISTING = BASE.DS_SEG, BASE.SEGS, BASE.SIZES, BASE.LISTING
Machine = BASE.Machine
