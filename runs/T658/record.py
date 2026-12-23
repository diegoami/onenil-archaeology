#!/usr/bin/env python3
"""T658: the tracked records from the private outputs: decoded values, saved bytes by block and offset, digests. No screen text.

    python3 runs/T658/record.py --stadium       writes runs/T658/stadium-r0001.json (never overwritten)
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as h  # noqa: E402

HERE = Path(__file__).resolve().parent


def head():
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=h.ROOT, text=True).strip()


def stadium():
    docs = {p.stem[len('stadium-'):]: json.loads(p.read_text()) for p in sorted(h.OUT.glob('stadium-*.json'))}
    for name, doc in docs.items():
        for week in doc['weeks']:
            if name == 'control':
                continue
            control = h.OUT / f"control-{week['week']:02d}.1-0"
            mine = h.OUT / f"{name}-{week['week']:02d}.1-0"
            week['changes_from_control'] = h.diff(control.read_bytes(), mine.read_bytes())
    return {'task': 'T658', 'what': 'stadium work', 'code_commit': head(), 'start_image_sha256': h.sha((h.OUT / 'start.1-0').read_bytes()), 'watch': 0, 'team_policy': h.POLICY,
            'save': 'One-Nil96/SAVE1.1-0 with Watch match set to 0 through Game configuration', 'scenarios': docs}


def menu():
    docs = {p.stem[len('menu-'):]: json.loads(p.read_text()) for p in sorted(h.OUT.glob('menu-*.json'))}
    control = next(w for w in json.loads((h.OUT / 'stadium-control.json').read_text())['weeks'])
    return {'task': 'T658', 'what': 'transfer market, scout, watch mark, job application', 'code_commit': head(), 'start_image_sha256': h.sha((h.OUT / 'start.1-0').read_bytes()),
            'watch': 0, 'team_policy': h.POLICY, 'control_week': {k: control[k] for k in ('week', 'draws', 'image_sha256')}, 'scenarios': docs}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stadium', action='store_true')
    ap.add_argument('--menu', action='store_true')
    a = ap.parse_args()
    for name, build in (('menu', menu),):
        if a.menu:
            path = HERE / f'{name}-r0001.json'
            if path.exists():
                print(f'{path.name} exists: records are never overwritten (rule 13)')
                return 1
            path.write_text(json.dumps(build(), separators=(',', ':')) + '\n')
            print('wrote', path.name, path.stat().st_size)
    if a.stadium:
        path = HERE / 'stadium-r0001.json'
        if path.exists():
            print(f'{path.name} exists: records are never overwritten (rule 13)')
            return 1
        path.write_text(json.dumps(stadium(), separators=(',', ':')) + '\n')
        print('wrote', path.name, path.stat().st_size)
    return 0


if __name__ == '__main__':
    sys.exit(main())
