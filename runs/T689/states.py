"""T689: the manager's own list, on T685's made-up squad (`runs/T685/states.py`). Two players stand on it: a youth player hired by `H` in the visit itself (an outfield
role), and a grown outfield player bought earlier, reached by code 7. The cursor is on the list's first row."""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t689_t685_states', ROOT / 'runs/T685/states.py')
T685 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T685)
world, ROUTINE, WORDS = T685.world, T685.ROUTINE, T685.WORDS
ESC, RETURN, DOWN, H, Y, SPACE, INS = T685.ESC, T685.RETURN, T685.DOWN, T685.H, T685.Y, T685.SPACE, T685.INS
LEFT, RIGHT = 7, 8

SPARE = 41                              # the grown player's id (T629's first of the manager's own list)
GROWN = {'own_list': 3, 'marks': [T685.mark(SPARE, 'p8', 6, 4), T685.mark(SPARE, 'p8', 7, 6), T685.mark(SPARE, 'p15', 9, 100)]}
# who: (world arguments, the keys that bring his row under the cursor)
ON = {'youth': ({}, [H, DOWN, RETURN, RETURN]), 'grown': (GROWN, [LEFT])}
# the key, then the answers its boxes ask for, then `Esc` out
KEYS = {'S': [ord('S'), Y, ESC], 'F': [ord('F'), Y, Y, ESC], 'U': [ord('U'), ESC], 'T': [ord('T'), ESC], 'r': [ord('r'), ESC], 'R': [ord('R'), ESC],
        'C': [ord('C'), ESC], 'N': [ord('N'), ESC], 'Space': [SPACE, ESC], 'H': [H, RETURN, RETURN], 'INS': [INS]}
TABLES = {
    'turning': {
        'Return picks a row, a second Return swaps': (ON['youth'][0], ON['youth'][1] + [RETURN, DOWN, RETURN, ESC]),
        'codes 7 and 8 turn between the lists': (ON['youth'][0], ON['youth'][1] + [LEFT, LEFT, RIGHT, RIGHT, ESC]),
    },
    **{f'own-{who}': {name: (args, before + keys + [ESC, ESC]) for name, keys in KEYS.items()} for who, (args, before) in ON.items()},
}
SCREENS = {name: (ROUTINE, WORDS, False, table) for name, table in TABLES.items()}          # T649's form
