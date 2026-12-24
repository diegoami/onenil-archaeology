"""T681 (F676): T649's machine (`runs/T649/oracle.py`), loaded as a module of its own and given the one far pointer more that the fixture list reads: the
attendance records `[DS:DCDC]`. The code is rebuilt from the committed listings; nothing is stubbed."""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t681_t649_oracle', ROOT / 'runs/T649/oracle.py')
T649 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T649)

BASE = T649.BASE
BASE.REGIONS.update({'gate': (0xDCDC, 0x8900)})
REGIONS, DS_SEG, SIZE, LISTING, walk_block, split = T649.REGIONS, T649.DS_SEG, T649.SIZE, T649.LISTING, T649.walk_block, T649.split
CALENDAR_SIZE = T649.CALENDAR_SIZE
# the plain machine of T629: the cup screens' page drawers are not wanted here
Machine = BASE.Machine
