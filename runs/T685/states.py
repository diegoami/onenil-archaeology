"""T685 (F680): T629's made-up squad (`runs/T629/states.py`: sixteen players a club, `PLAYER A` ... `PLAYER P`), with what the release, the sale, the market and the
youth player's screens read besides."""
import importlib.util
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t685_t629_states', ROOT / 'runs/T629/states.py')
T629 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T629)

YOUTH, YOUTH_END = 0xDC0, 0xF52                 # the ids a youth player is drawn from


def world(oracle, *, marks=(), squad=16, **more):
    """`marks`: (table, player, byte, value) as T629's; the other arguments are T629's."""
    ds, regions = T629.world(oracle, squad=squad, marks=marks, **more)
    regions = {name: bytearray(data) for name, data in regions.items()}
    for name in ('nation', 'country', 'initials'):
        regions[name] = bytearray(oracle.SIZE)
    for name, size in oracle.BIG.items():
        regions[name] += bytes(size - len(regions[name]))
    at = 0x2000
    for pid in range(YOUTH, YOUTH_END):
        label = f'YOUTH {pid - YOUTH:03d}'.encode()
        regions['offsets'][2 * pid:2 * pid + 4] = struct.pack('<HH', at, at + len(label))
        regions['names'][at:at + len(label)] = label
        regions['initials'][pid] = ord('Y')
        at += len(label)
    for place in range(more.get('own_list', 0)):           # names for the manager's own list, when a state gives him one
        pid, label = 2 * T629.RIVALS + 1 + place, f'SPARE {place + 1:02d}'.encode()
        regions['offsets'][2 * pid:2 * pid + 4] = struct.pack('<HH', at, at + len(label))
        regions['names'][at:at + len(label)] = label
        at += len(label)
    return ds, {name: bytes(data) for name, data in regions.items()}


ESC, RETURN, UP, DOWN, HOME, END, INS, SPACE = 1, 2, 5, 6, 9, 10, 13, 0x20
F, S, U, H, Y, N = (ord(c) for c in 'FSUHYN')


def mark(pid, table, byte, value):
    return [table, pid, byte, value]


TRIALIST = lambda pid: [mark(pid, 'p15', 0x0D, 3), mark(pid, 'p15', 0x0C, 0)]
PICKED = 3                       # the player on row 2 once the screen has sorted the squad
LISTED = lambda pid: [mark(pid, 'p15', 0x0D, 2)]
ENOUGH = {'marks': [m for pid in range(2, 13) for m in TRIALIST(pid)]}          # eleven trialists
POOR = {'funds': -5_000_000}

ROUTINE, WORDS = '0AB9:CBF0', [1]

# screen -> the states: {state: (world arguments, the keys, one a capture)}; every screen is opened from the squad list `0AB9:CBF0`, the cursor on row 1
TABLES = {
    'release': {
        'a contracted player, asked twice': ({}, [DOWN, F, Y, Y, ESC]),
        'no weeks left: one question': ({'marks': [mark(PICKED, 'p15', 0x0C, 0)]}, [DOWN, F, Y, ESC]),
        'a trialist': ({'marks': TRIALIST(PICKED)}, [DOWN, F, ESC, ESC]),
        'the chairman refuses': (POOR, [DOWN, F, Y, Y, ESC, ESC]),
    },
    'sell': {
        'sold': ({}, [DOWN, S, Y, ESC, ESC]),
        'under 18': ({'marks': [mark(PICKED, 'p8', 1, 17)]}, [DOWN, S, ESC, ESC]),
        'listed already: nothing': ({'marks': LISTED(PICKED)}, [DOWN, S, ESC]),
    },
    'unlist': {
        'taken off': ({'marks': LISTED(PICKED)}, [DOWN, U, ESC]),
        'the chairman refuses': ({'marks': LISTED(PICKED), **POOR}, [DOWN, U, ESC, ESC]),
        'under 18: nothing': ({'marks': [mark(PICKED, 'p8', 1, 17), *LISTED(PICKED)]}, [DOWN, U, ESC]),
        'not listed, weeks left: nothing to see': ({}, [DOWN, U, ESC]),
    },
    'youth': {
        'the third position, the panel turned, two weeks': ({}, [H, DOWN, DOWN, RETURN, INS, DOWN, RETURN, ESC]),
        'a goalkeeper, the first length': ({}, [H, RETURN, RETURN, ESC]),
        'the position left by Esc': ({}, [H, ESC, ESC]),
        'the length screen ignores Esc': ({}, [H, RETURN, ESC, ESC, RETURN, ESC]),
        'enough trialists': (ENOUGH, [H, ESC, ESC]),
        'a full squad': ({'squad': 20, 'own_list': 20}, [H, ESC, ESC]),
    },
}
SCREENS = {name: (ROUTINE, WORDS, False, table) for name, table in TABLES.items()}          # T649's form
