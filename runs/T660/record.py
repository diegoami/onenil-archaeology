#!/usr/bin/env python3
"""T660/T661: the record from the private capture, as runs/T656/record.py builds it (digests, decoded values, the draws from 8434's entry or the last 5,000), with drive.py's script record.

    python3 runs/T660/record.py --task T660|T661        writes runs/<task>/run-r0001.json
"""
import argparse
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--task', required=True, choices=('T660', 'T661'))
    a = ap.parse_args()
    path = ROOT / 'runs' / a.task / 'run-r0001.json'
    if path.exists():
        print(f'{path.name} exists: records are never overwritten (rule 13)')
        return 1
    spec = importlib.util.spec_from_file_location('t660_t656_record', ROOT / 'runs/T656/record.py')
    t656 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t656)
    t656.OUT = ROOT / '.cache/oracle' / a.task / 'run'
    record = t656.build()
    result = json.loads((t656.OUT / 'result.json').read_text())
    record['schema'] = 'scripted-watched-week/1'
    record['script_record'] = {k: result[k] for k in ('script', 'keys', 'polls', 'ticks', 'goals', 'notices', 'screen_waits', 'view_changes', 'loop_keys')}
    path.write_text(json.dumps(record, separators=(',', ':')) + '\n')
    print('wrote', path.relative_to(ROOT))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
