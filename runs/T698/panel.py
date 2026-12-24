#!/usr/bin/env python3
"""T698: what `F` does in the player panel during a match, drawn from the listing on T629's made-up squad with `DS:0D18` set: the cells that differ before and after
the key. Writes `runs/T698/panel-r0001.json` once. No private file is needed."""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t698_t629_check', HERE.parent / 'T629/check.py')
T629 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T629)


def changes():
    """[row, first column, last column, attributes before, attributes after, whether the characters are the same] for each row `F` changes in the player panel."""
    machine = T629.ORACLE.Machine()
    ds, regions = T629.STATES.world(T629.ORACLE, squad=16)
    ds = bytearray(ds)
    ds[0x0D18] = 1                                   # a match is on
    shots = machine.run('0AB9:CBF0', [1], bytes(ds), regions, [0x20, ord('f'), 1, 1])['shots']

    def cells(shot):
        return {(row, col): (code, attr) for row, col, code, attr in T629.ORACLE.split(shot['screen'], shot['origin'])['cells']}
    a, b = cells(shots[1]), cells(shots[2])
    rows = {}
    for row, col in sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)):
        rows.setdefault(row, []).append(col)
    return [[row, cols[0], cols[-1], sorted({str(a.get((row, c), (None, None))[1]) for c in cols}), sorted({str(b.get((row, c), (None, None))[1]) for c in cols}),
             all(a.get((row, c), (None,))[0] == b.get((row, c), (None,))[0] for c in cols)] for row, cols in rows.items()]


if __name__ == '__main__':
    with open(HERE / 'panel-r0001.json', 'x') as out:
        out.write(json.dumps({'task': 'T698', 'changes': changes()}, separators=(',', ':')) + '\n')
    print(changes())
