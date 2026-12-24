"""T687 (F682): T649's machine (`runs/T649/oracle.py`) with the two far pointers more the staff browser reads: the staff's countries `[DS:DCD0]` and initials `[DS:DCD4]`.
The code is rebuilt from the committed listings; nothing is stubbed."""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t687_t649_oracle', ROOT / 'runs/T649/oracle.py')
T649 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T649)

BASE = T649.BASE
BASE.REGIONS.update({'country': (0xDCD0, 0x8900), 'initial': (0xDCD4, 0x7900)})
REGIONS, DS_SEG, SIZE, LISTING, walk_block, split = T649.REGIONS, T649.DS_SEG, T649.SIZE, T649.LISTING, T649.walk_block, T649.split
Machine = BASE.Machine


class KeyMachine(BASE.Machine):
    """The same machine for the key codes alone: no cell's origin is kept, a capture is the screen buffer's 4,000 bytes."""

    def __init__(self):
        import unicorn
        real = unicorn.Uc.hook_add
        unicorn.Uc.hook_add = lambda uc, kind, *a, **k: None if kind == unicorn.UC_HOOK_MEM_WRITE else real(uc, kind, *a, **k)
        try:
            super().__init__()
        finally:
            unicorn.Uc.hook_add = real
