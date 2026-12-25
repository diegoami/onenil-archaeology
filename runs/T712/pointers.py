#!/usr/bin/env python3
"""T712: the far pointers whose bytes `DS:DCB9 + id` can reach, on two machines with different load segments: a cold start of the unpacked program to its first key wait
(runs/T408's `cold_guest`, before a new game or a load is chosen) and the oracle with a save loaded. Takes .cache/capture.lock. Writes runs/T712/pointers-r0001.json
(addresses only).   python3 runs/T712/pointers.py
"""
import fcntl
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'tools/static')]
CELLS = (0xDCB6, 0xDCBC, 0xDCC0, 0xDCC4, 0xDCC8, 0xDCCC, 0xDCD0, 0xDCD4, 0xDCDC, 0xDCE2, 0xDD58, 0xDD5C, 0xDD60)


def read(g):
    out = {}
    for cell in CELLS:
        offset, segment = g.rd(cell, 2), g.rd(cell + 2, 2)
        out[f'{cell:04X}'] = {'offset': offset, 'segment': segment, 'segment_less_load': (segment - g.load) & 0xFFFF}
    return {'load': g.load, 'DS': g.DS, 'DD56': g.rd(0xDD56, 1), 'cells': out}


def main():
    import oracle
    path = HERE / 'pointers-r0001.json'
    assert not path.exists(), 'records are never overwritten (rule 13)'
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    spec = importlib.util.spec_from_file_location('t712_t408', ROOT / 'runs/T408/run.py')
    t408 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t408)
    data = ROOT / '.cache/One-Nil96'
    files = {n.upper(): (data / n).read_bytes() for n in os.listdir(data)}
    cold, _ = t408.cold_guest(files)
    assert cold.run(max_steps=400_000_000)
    # the same cold start with the program loaded higher: the check of `segment = load + constant`
    import savestate
    real = savestate.Savestate.program
    import types
    savestate.Savestate.program = lambda self: types.SimpleNamespace(load=0x1000)
    moved, _ = t408.cold_guest(files)
    savestate.Savestate.program = real
    assert moved.load == 0x1000 and moved.run(max_steps=400_000_000)
    loaded = oracle.Oracle((ROOT / '.cache/oracle/T619/images/week-56-56.1-0').read_bytes(), team_policy='first-eligible-remaining-v2')
    record = {'task': 'T712', 'cold_start_at_the_first_key_wait': read(cold), 'cold_start_loaded_at_1000h': read(moved), 'save_loaded': read(loaded.g)}
    path.write_text(json.dumps(record, separators=(',', ':')) + '\n')
    for name, s in record.items():
        if name != 'task':
            print(name, 'load', hex(s['load']), 'DD56', s['DD56'])
            for c, v in s['cells'].items():
                print('  ', c, v['offset'], hex(v['segment']), hex(v['segment_less_load']))


if __name__ == '__main__':
    main()
