"""T650 (F645): the made-up histories the season-end screens are drawn from.

No name or byte of the original's data files is used: clubs, divisions, seasons and the manager are made up here."""
import importlib.util
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t650_t629_states', ROOT / 'runs/T629/states.py')
T629 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T629)


def world(oracle):
    ds, regions = T629.world(oracle)
    return bytes(ds), dict(regions)


# Keys (the queue's codes, F241): 1 Esc, 2 Return; a letter is its character.
ESC, RETURN = 1, 2
Y, N, SMALL_Y, SMALL_N = (ord(c) for c in 'YNyn')

# the week-58 question `01EF:4E83`: `232A:06E5` with the string at `01EF:4CB6`, a far pointer pushed segment first
QUESTION = ('232A:06E5', [0x01EF, 0x4CB6], False, {
    'yes': ({}, [Y]),
    'yes, small': ({}, [SMALL_Y]),
    'no': ({}, [N]),
    'no, small': ({}, [SMALL_N]),
    'Escape is no': ({}, [ESC]),
    'other keys are not answers': ({}, [RETURN, ord('X'), ord(' '), N]),
})
SCREENS = {'question': QUESTION}
