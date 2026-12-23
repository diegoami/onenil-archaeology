"""T653: the made-up world (T629's, `runs/T629/states.py`: an invented player, clubs and manager) set up for each routine.

`build(oracle, kind, **world)` -> (routine, words, ds, regions, near, frame)."""
import importlib.util
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t653_t629_states', ROOT / 'runs/T629/states.py')
BASE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BASE)

HUMAN, BUYER, MANAGER, PID, CLUBS = BASE.HUMAN, BASE.OTHER, BASE.MANAGER, BASE.PID, BASE.CLUBS
LIST_AT = 0x3000              # a squad list of 20 words, in the game record's region

# kind -> (routine, near)
ROUTINES = {'offer': ('06E8:36EA', True), 'youth': ('06E8:3B6B', False), 'season': ('06E8:3123', True), 'debt': ('1B55:378A', False)}


def build(oracle, kind, *, weeks=20, funds=50_000_000, age=25, limit=30, code=100, mark=0, flag=1, seed=0x12345678, squad=1, **rest):
    """`weeks` the player's contract weeks left, `funds` the manager's money, `limit` the byte 2 of the player's 8-byte row (3123
    compares the age with it), `mark` the contract row's byte 0x0D, `flag` 3123's caller's byte (1: the list is a manager's)."""
    ds, regions = BASE.world(oracle, owner=HUMAN, age=age, code=code, weeks=weeks, funds=funds, **rest)
    ds = bytearray(ds)
    ds[0xDE84:0xDE88] = struct.pack('<I', seed)
    reg = {name: bytearray(data) for name, data in regions.items()}
    reg['p8'][8 * PID + 2] = limit
    reg['p15'][15 * PID + 0x0D] = mark
    reg['nat'][PID] = ord('E')
    words, frame = [], []
    if kind == 'offer':
        words, frame = [PID, oracle.CALLER_FRAME], [(6, BUYER)]
    elif kind == 'youth':
        words = [PID]
    elif kind == 'season':
        record = 62 * (HUMAN - 1)
        reg['clubs'][record:record + 2] = struct.pack('<H', PID)
        reg['clubs'][record + 0x32] = squad
        reg['game'][LIST_AT:LIST_AT + 2] = struct.pack('<H', PID)
        words, frame = [oracle.REGIONS['game'][1], LIST_AT, oracle.CALLER_FRAME], [(4, flag << 8)]
    elif kind == 'debt':
        record = 62 * (HUMAN - 1)
        reg['clubs'][record:record + 2] = struct.pack('<H', PID)
        reg['clubs'][record + 0x32] = squad
        words = [MANAGER]
    routine, near = ROUTINES[kind]
    return routine, words, bytes(ds), {name: bytes(data) for name, data in reg.items()}, near, frame
