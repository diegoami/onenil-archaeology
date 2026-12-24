"""T695 (F690): the made-up world the callers of `1B55:724A` are drawn in, on T629's (`runs/T629/states.py`): two made-up squads of sixteen. One player carries the
mark; his current position (`p8+6`, 6: a midfield one) and his first (`p8+7`, 2: a defence one) differ, so the colour of a fit man shows which byte a caller hands on."""
import importlib.util
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t695_t629_states', ROOT / 'runs/T629/states.py')
T629 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T629)

CURRENT, FIRST = 6, 2
SUBJECT, SECOND = 2, 13                       # the second place of the eleven and the second substitute's
RIVAL = T629.RIVALS + SUBJECT                 # the man of the other side who faces him
ESC = 1
DS = 0x8000                                   # the data segment's paragraph, for far pointers into it
FRAME = 0xFF00                                # a made-up caller's frame: the words pushed first lie just below this address
# the marks: (fitness byte `p15+8` or None, status byte `p15+0Bh`)
# `fit` allows no internationals (bit 1, value 1, clear); `international` allows them and is at home; `duty` is the called-up man as the game makes him (values 1 and 2:
# only a man with the clause is called, F674); `duty, no clause` is value 2 alone (a new contract that forbids internationals while he is away: F674, not run there)
MARKS = {'fit': (None, 0), 'injured': (0, 0), 'suspended': (None, 0x80), 'sent off': (None, 0x20), 'duty': (None, 0x03), 'international': (None, 0x01),
         'duty, no clause': (None, 0x02)}


def frame(**at):
    """Sixteen words to push first, so a nested routine finds its caller's frame at `FRAME`: `m6=5` puts 5 at `bp - 6`."""
    words = [0] * 16
    for name, value in at.items():
        words[int(name[1:], 16) // 2 - 1] = value
    return words


def world(oracle, *, mark='fit', marked=(SUBJECT,), match=False, motm=False):
    fitness, status = MARKS[mark]
    marks = [('p8', SUBJECT, 1, 25), ('p8', SUBJECT, 6, CURRENT), ('p8', SUBJECT, 7, FIRST), ('p8', RIVAL, 6, CURRENT), ('p8', RIVAL, 7, FIRST),
             ('p8', SECOND, 6, CURRENT), ('p8', SECOND, 7, FIRST)]
    for pid in marked:
        if fitness is not None:
            marks.append(('p15', pid, 8, fitness))
        marks.append(('p15', pid, 0x0B, status))
    ds, regions = T629.world(oracle, squad=16, marks=marks)
    ds, regions = bytearray(ds), {name: bytearray(data) for name, data in regions.items()}
    regions['initials'] = bytearray(oracle.SIZE)
    for pid in range(1, T629.RIVALS + 17):
        regions['initials'][pid] = ord('A') + pid % 26
    if match:                                  # the match view's line-up: the man `RIVAL` stands against the subject's slot
        ds[0x0D91] = 1
        ds[0xCD03 + 25 * SUBJECT:0xCD03 + 25 * SUBJECT + 2] = struct.pack('<H', RIVAL)
    if motm:
        ds[0xD142:0xD144] = struct.pack('<H', SUBJECT)
    return bytes(ds), {name: bytes(data) for name, data in regions.items()}


def table(**args):
    return {name: ({**args, 'mark': name}, []) for name in MARKS}


# name -> (the routine run, the words pushed, near, its states); a name is the caller of `724A`, `35FB` runs inside `36EA`
SCREENS = {
    '06E8-2FB1': ('06E8:2FB1', [DS, 0x2098, DS, 0x4EDA, SUBJECT], True, table()),
    '06E8-346F': ('06E8:346F', frame(m6=T629.OTHER, m8=T629.HUMAN) + [SUBJECT, FRAME], True, table()),
    '06E8-36EA': ('06E8:36EA', frame(m6=T629.OTHER) + [SUBJECT, FRAME], True, table()),
    '06E8-3B6B': ('06E8:3B6B', [SUBJECT], False, table()),
    '0AB9-8B0B': ('0AB9:8B0B', [SUBJECT], True, table(match=True, marked=(RIVAL,))),
    '0AB9-8D6F': ('0AB9:8D6F', [SUBJECT], True, table()),
    '0AB9-ADD0': ('0AB9:ADD0', [SUBJECT, SECOND], True, table(marked=(SUBJECT, SECOND))),
    '0AB9-C4CD': ('0AB9:C4CD', frame() + [SUBJECT, FRAME], True, table()),
    '1998-045C': ('1998:045C', [1, 0], False, table(motm=True)),
    '1B55-1FF1': ('1B55:1FF1', [SUBJECT, 3, 59], False, table()),
}
