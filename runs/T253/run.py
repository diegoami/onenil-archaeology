#!/usr/bin/env python3
"""T253: the game on a read-only drive: the red bars `ERROR: File access denied` (DOS error 5 of an open for read and write, F243), the retry question (F239 item 6) and the end of the program.

    python3 runs/T253/run.py <a saved game, e.g. the T61 pre-league28 SAVE1.1-0> <out dir>

The game folder is mounted read-only (`mount c <dir> -ro`), `SAVE1.1-0` put into it by the host before the emulator starts. The game reads `1-0.TFN` and `1-0.PAL` at the start
(`232A:0008`, `232A:005E`, each through `232A:1284`, which opens the file for read and write): on a read-only drive each gives a bar and waits for a key; then the title
shows. `y` (load a saved game) opens the game file the same way: a bar, then the question `try again? (Y/N)` (`232A:1194`, flag 1); `y` tries again (the bar again), `n` ends the program.
The steps are keys; after each one the bottom row of the screen (as the emulator's text reader gives it) and a screenshot are recorded; after the last key the emulator has ended.
Needs `apt-get install -y dosbox-x xdotool` (DOSBox-X 2024.03.01) and Xvfb; take the capture lock first (CLAUDE.md rule 18): `flock .cache/capture.lock python3 -B runs/T253/run.py ...`.
"""
import sys, time, json, shutil, hashlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'runtime/driver'))
import driver
save = Path(sys.argv[1]).read_bytes()
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
scratch = Path('/tmp/solo-run-t253'); shutil.rmtree(scratch, ignore_errors=True)
class D(driver.Driver):
    def conf_text(self):
        t = super().conf_text(); a = f'mount c {self.game_dir}'
        assert a in t
        return t.replace(a, a + ' -ro')
    def _start_xvfb(self):
        (self.game_dir / 'SAVE1.1-0').write_bytes(save)
        return super()._start_xvfb()
    def _wait_window(self, timeout):
        w = super()._wait_window(timeout); time.sleep(3); return w
d = D(workdir=scratch, game_dir=scratch / 'game')
try:
    d.launch()
    raise SystemExit('the title screen was seen at launch: the drive is not read-only')
except RuntimeError as e:
    assert 'title screen' in str(e), e
steps = []
def bottom():
    lines = d.screen().text().splitlines()
    return lines[-1].strip() if lines else ''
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
    steps.append({'key': key, 'bottom': bottom(), 'shot': name, 'sha256': shot(name)}); print(steps[-1], flush=True)
record(None, '00-bar-1')
for key, name in [('space', '01-bar-2'), ('space', '02-title'), ('y', '03-load-bar'), ('space', '04-question'), ('y', '05-retry-bar'), ('space', '06-question-again')]:
    d.keys(key); time.sleep(3); record(key, name)
d.keys('n'); time.sleep(4)
try:
    d.screen(); ended = False
except Exception as e:
    ended = 'exited with code 0' in str(e); print('end:', e, flush=True)
(out / 'files.json').write_text(json.dumps({'save_sha256': hashlib.sha256(save).hexdigest(), 'steps': steps, 'last_key': 'n', 'ended_with_code_0': ended}, indent=1))
d.terminate(); print('done', flush=True)
