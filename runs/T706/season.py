#!/usr/bin/env python3
"""T706: the season's end with `y`, as T692's yes.py, to get a save with one past season and that season's file. Private output in .cache/oracle/T706."""
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
import guest      # noqa: E402
import oracle     # noqa: E402
import configuration as cfg  # noqa: E402

OUT = ROOT / '.cache/oracle/T706'
START = 'fede5bad7cbd989178c2a2a1025aed451935814866d2aede0cc469f6e8812455'    # T692 career a, step 21
END = '8a08d8fba48fdd5dddfcf76e740c699e144111e461711390b20a6eef705fef3d'      # T692's season-end-yes-r0001
PAST = '7a72fc1575a3ff42d5b0533cc3ee1c514304687d363d182cac44f8f2d4307c58'


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    start = OUT / 'step-021.1-0'
    if not start.exists():
        subprocess.run(['rclone', 'copyto', 'onenildrive:oracle/T692/a/step-021.1-0', str(start)], check=True)
    raw = start.read_bytes()
    assert sha(raw) == START
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    g = o.w.g
    cfg.set_watch(o, 0)
    asked = []

    def wait(g):
        if not asked and not g.scancodes and g.image_address(g.stack_word(2), g.stack_word(0)) == guest.READKEY_LOOP and 'seasonal information' in g.screen().text():
            asked.append(1)
            g.press('y')
    g.code_hook(guest.KEYPRESSED, wait)
    before = {n: sha(b) for n, b in g.files.items()}
    image, info = o.week()
    print(info['draws'], sha(image), sha(image) == END)
    (OUT / 'after.1-0').write_bytes(image)
    for name, body in g.files.items():
        if before.get(name) != sha(body):
            print(name, len(body), sha(body), sha(body) == PAST)
            (OUT / f'file-{name}').write_bytes(bytes(body))


if __name__ == '__main__':
    main()
