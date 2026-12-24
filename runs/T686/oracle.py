"""T686 (F681): T629's machine (`runs/T629/oracle.py`), loaded as a module of its own, with the far pointers the market and the scout read besides: the players'
country bytes `[DS:D7AE]`, the clubs' `[DS:D7B6]` and the name initials `[DS:D7AA]`. The code is rebuilt from the committed listings; nothing is stubbed."""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t686_t629_oracle', ROOT / 'runs/T629/oracle.py')
BASE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BASE)

BASE.REGIONS.update({'nation': (0xD7AE, 0x7100), 'country': (0xD7B6, 0x7500), 'initials': (0xD7AA, 0x7900)})
REGIONS, DS_SEG, SIZE, LISTING, split, walk_block, Machine = BASE.REGIONS, BASE.DS_SEG, BASE.SIZE, BASE.LISTING, BASE.split, BASE.walk_block, BASE.Machine


def plain_machine():
    """The same machine without the hook that records where each cell came from: much quicker, for the key trials, which need no origins."""
    uc = BASE.unicorn.Uc
    add = uc.hook_add
    uc.hook_add = lambda self, kind, *a, **k: None if kind == BASE.unicorn.UC_HOOK_MEM_WRITE else add(self, kind, *a, **k)
    try:
        return Machine()
    finally:
        uc.hook_add = add
