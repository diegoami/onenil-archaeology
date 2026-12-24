"""T684 (F679): T649's machine (`runs/T649/oracle.py`), loaded as a module of its own and given the far pointers the statistics and history screens read besides:
the league records `[DS:D7C6]`, the clubs' history records `[DS:DCC0]` and `[DS:D7AA]`. The code is rebuilt from the committed listings; nothing is stubbed."""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t684_t649_oracle', ROOT / 'runs/T649/oracle.py')
T649 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T649)

BASE = T649.BASE
BASE.REGIONS.update({'history': (0xDCC0, 0x7900), 'league': (0xD7C6, 0x8800), 'initials': (0xD7AA, 0x8C00)})
REGIONS, DS_SEG, SIZE, LISTING, walk_block, split = T649.REGIONS, T649.DS_SEG, T649.SIZE, T649.LISTING, T649.walk_block, T649.split
CALENDAR_SIZE = T649.CALENDAR_SIZE
Machine = BASE.Machine          # T629's plain machine: the cup screens' page drawers are not wanted here
