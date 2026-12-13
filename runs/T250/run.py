#!/usr/bin/env python3
"""T250: the seasonal history list's drawing: eight crafted history records, one screenshot of the list for each (F246).

    python3 runs/T250/run.py <a save of a game in the middle of a season, e.g. the T61 pre-league28 SAVE1.1-0> <out dir>

The save is the given one with its history block replaced by the eight records of `runs/T250/spec.py` (plain numbers: clubs, colours, levels, places, rounds; no
byte of the original's), the newest first. The run answers `y` to the load question, walks the menu to `Seasonal history`, presses Return (the list) and takes a
screenshot of each record: the first, then Down and a screenshot for the others, then Down again at the last record. Needs `apt-get install -y dosbox-x xdotool`
(DOSBox-X 2024.03.01) and Xvfb; take the capture lock first (CLAUDE.md rule 18): `flock .cache/capture.lock python3 -B runs/T250/run.py ...`.
`out/files.json` holds the digests of the given and the crafted save and the texts read from the screen are NOT written (names are the game's data).
"""
import sys, time, json, shutil, hashlib, importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'runtime/driver'))
sys.path.insert(0, str(ROOT / 'tools/data'))
import driver
import screens
import save as savefmt
spec = importlib.util.spec_from_file_location('t250_spec', Path(__file__).resolve().parent / 'spec.py')
SPEC = importlib.util.module_from_spec(spec); spec.loader.exec_module(SPEC)
raw = Path(sys.argv[1]).read_bytes()
offsets, _o = {}, 0
for _d, _s in savefmt.BLOCKS:
    offsets[_d] = _o; _o += _s
at = offsets['[DS:DCBC]']
crafted = bytearray(raw)
crafted[at:at + 30 * SPEC.RECORD_SIZE] = bytes(30 * SPEC.RECORD_SIZE)
for k, rec in enumerate(SPEC.SPEC):
    crafted[at + k * SPEC.RECORD_SIZE:at + (k + 1) * SPEC.RECORD_SIZE] = SPEC.record_bytes(rec)
save = bytes(crafted); print('crafted save sha256', hashlib.sha256(save).hexdigest(), flush=True)
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
scratch = Path('/tmp/solo-run-t250'); shutil.rmtree(scratch, ignore_errors=True)
class D(driver.Driver):
    def _start_xvfb(self):
        (self.game_dir / 'SAVE1.1-0').write_bytes(save)
        return super()._start_xvfb()
    def _wait_window(self, timeout):
        w = super()._wait_window(timeout); time.sleep(3); return w
d = D(workdir=scratch, game_dir=scratch / 'game')
d.launch()
def shot(name):
    before = set((d.workdir / 'cap').glob('*.png')); d._hostkey('p')
    t = time.monotonic() + 10
    while time.monotonic() < t:
        p = set((d.workdir / 'cap').glob('*.png')) - before
        if len(p) == 1:
            f = p.pop(); a = f.read_bytes(); time.sleep(.3)
            if a == f.read_bytes() and a.endswith(b'IEND\xaeB`\x82'):
                (out / f'{name}.png').write_bytes(a); print('shot', name, flush=True); return
        time.sleep(.1)
    print('shot timeout', name, flush=True)
d.keys('y'); time.sleep(2)
for _ in range(25):
    h = screens.highlighted(d.screen())
    if h and h[0][1] == 'Seasonal history': break
    d.keys('Down'); time.sleep(.6)
print('on', h, flush=True)
d.keys('Return'); time.sleep(2)
for n in range(1, len(SPEC.SPEC) + 1):
    shot('r%02d' % n)
    if n == len(SPEC.SPEC):
        d.keys('Down'); time.sleep(1); shot('r%02d-again' % n)
    else:
        d.keys('Down'); time.sleep(1)
(out / 'files.json').write_text(json.dumps({'source_save_sha256': hashlib.sha256(raw).hexdigest(), 'crafted_save_sha256': hashlib.sha256(save).hexdigest(), 'records': len(SPEC.SPEC), 'manager_index': raw[offsets['[DS:D7D2]'] + 4], 'managers': raw[offsets['[DS:D7D2]'] + 3]}, indent=1))
d.terminate(); print('done')
