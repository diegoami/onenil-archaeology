#!/usr/bin/env python3
"""T254: the control of T253 (review #559, #562): the same game, the same save, the folder mounted writable.

    python3 runs/T254/run_control.py <a saved game, e.g. the T61 pre-league28 SAVE1.1-0> <out dir>

T253 mounted the game folder read-only (`mount c <dir> -ro`) and the game showed `ERROR: File access denied` at its start and on a load. This run is the same image and the same host-placed
`SAVE1.1-0` with the usual writable mount (`mount c <dir>`): the game reaches the title at launch (no bar), asks `Do you want to load a saved game? (Y/N)`, and `y` loads the game to its main menu.
After each step the bottom row of the screen (as the emulator's text reader gives it) and a screenshot are recorded.
Needs `apt-get install -y dosbox-x xdotool` (DOSBox-X 2024.03.01) and Xvfb; take the capture lock first (CLAUDE.md rule 18).
"""
import sys, time, json, shutil, hashlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'runtime/driver'))
import driver
save = Path(sys.argv[1]).read_bytes()
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
scratch = Path('/tmp/solo-run-t254c'); shutil.rmtree(scratch, ignore_errors=True)
class D(driver.Driver):
    def _start_xvfb(self):
        (self.game_dir / 'SAVE1.1-0').write_bytes(save)
        return super()._start_xvfb()
    def _wait_window(self, timeout):
        w = super()._wait_window(timeout); time.sleep(3); return w
d = D(workdir=scratch, game_dir=scratch / 'game')
d.launch()                         # raises when the title screen is not seen within 30 s: this is the control's claim
steps = []
def lines():
    return d.screen().text().splitlines()
def shot(name):
    before = set((d.workdir / 'cap').glob('*.png')); d._hostkey('p'); t = time.monotonic() + 10
    while time.monotonic() < t:
        p = set((d.workdir / 'cap').glob('*.png')) - before
        if len(p) == 1:
            f = p.pop(); a = f.read_bytes(); time.sleep(.3)
            if a == f.read_bytes() and a.endswith(b'IEND\xaeB`\x82'):
                (out / f'{name}.png').write_bytes(a); return hashlib.sha256(a).hexdigest()
        time.sleep(.1)
    raise SystemExit('screenshot timeout ' + name)
def record(key, name):
    ls = lines()
    steps.append({'key': key, 'bottom': ls[-1].strip() if ls else '', 'error_rows': [l.strip() for l in ls if 'ERROR' in l], 'shot': name, 'sha256': shot(name)}); print(steps[-1], flush=True)
record(None, '00-launch')
d.keys('y'); time.sleep(8); record('y', '01-after-y')
(out / 'files.json').write_text(json.dumps({'save_sha256': hashlib.sha256(save).hexdigest(), 'steps': steps}, indent=1)); d.terminate(); print('done', flush=True)
