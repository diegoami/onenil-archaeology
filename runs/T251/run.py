#!/usr/bin/env python3
"""T251: the history block holds thirty records: a season's end drops the oldest and puts the new record first (F182 item 1; F247).

    python3 runs/T251/run.py <a save of a game in the middle of a season, e.g. the T61 pre-league28 SAVE1.1-0> <out dir>

The save is the given one with its history block replaced by the thirty records of `runs/T251/spec.py` (the years 1996 down to 1967, plain numbers) and the week byte set to
0x39 (the week before the season's end, F240). The run answers the questions as T248's route does (load `y`; the season-end `y`; the new season's screens), walks the menu to
`Seasonal history`, reads the history block from the emulator's memory (through the far pointer `[DS:DCBC]`; no key is pressed), presses Return (the list) and takes a screenshot of
the page at the positions 1, 2, 29, 30 and, after one more Down, the position 30 again. Needs `apt-get install -y dosbox-x xdotool` (DOSBox-X 2024.03.01) and Xvfb; take the capture lock
first (CLAUDE.md rule 18). `out/files.json` holds the digests of the saves, and of each of the thirty records of the block before and after, and the decoded new record's numbers.
"""
import sys, time, json, shutil, hashlib, importlib.util, struct
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'runtime/driver'))
sys.path.insert(0, str(ROOT / 'tools/data'))
import driver
import screens
import save as savefmt
spec = importlib.util.spec_from_file_location('t251_spec', Path(__file__).resolve().parent / 'spec.py')
SPEC = importlib.util.module_from_spec(spec); spec.loader.exec_module(SPEC)
WEEK_AT = 144042        # byte 0 of the week-state record [DS:D7D2] in a saved game (tools/data/save.py: block offset 144042)
RECORD = 0x3B
raw = Path(sys.argv[1]).read_bytes()
offsets, _o = {}, 0
for _d, _s in savefmt.BLOCKS:
    offsets[_d] = _o; _o += _s
at = offsets['[DS:DCBC]']
crafted = bytearray(raw)
crafted[WEEK_AT] = 0x39
crafted[at:at + 30 * RECORD] = b''.join(SPEC.RECORDS)
save = bytes(crafted); print('crafted save sha256', hashlib.sha256(save).hexdigest(), flush=True)
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
scratch = Path('/tmp/solo-run-t251'); shutil.rmtree(scratch, ignore_errors=True)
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
def step(keys, wait=1):
    for k in keys: d.keys(k)
    time.sleep(wait)
def hl():
    s = d.screen(); return screens.highlighted(s), s.text()
for keys, w in [(['y'], 1), (['Return'], 1), (['space'], 1), (['space'], 1), (['y'], 1)] + [(['space'], 1)] * 5 + [(['Escape'], 1)] * 3 + [([], 1)]: step(keys, w)
for _ in range(25):
    h, t = hl()
    if h and h[0][1] == 'Seasonal history': break
    step(['Down'], 0.6)
print('on', h, flush=True)
assert 'SEASON  1995/96' in t
st = d.read()[1]
far = st.ds_bytes(0xDCBC, 4); block_at = int.from_bytes(far[2:4], 'little') * 16 + int.from_bytes(far[:2], 'little')
block = st.memory(block_at, 30 * RECORD)
after = [block[k * RECORD:(k + 1) * RECORD] for k in range(30)]
state_far = st.ds_bytes(0xD7D2, 4)
week_state = st.memory(int.from_bytes(state_far[2:4], 'little') * 16 + int.from_bytes(state_far[:2], 'little'), 8)      # [DS:D7D2]: byte 0 the week, byte 1 the season counter (F240)
print('block', [int.from_bytes(r[0x27:0x29], 'little') for r in after], flush=True)
step(['Return'], 2); shot('p01')
step(['Down'], 1); shot('p02')
for _ in range(27): step(['Down'], 0.5)
shot('p29')
step(['Down'], 1); shot('p30')
step(['Down'], 1); shot('p30-again')
(out / 'files.json').write_text(json.dumps({
    'source_save_sha256': hashlib.sha256(raw).hexdigest(), 'crafted_save_sha256': hashlib.sha256(save).hexdigest(), 'year_base': int.from_bytes(raw[offsets['DS:DCDA']:offsets['DS:DCDA'] + 2], 'little'), 'manager_index': raw[offsets['[DS:D7D2]'] + 4], 'managers': raw[offsets['[DS:D7D2]'] + 3],
    'before': [hashlib.sha256(r).hexdigest() for r in SPEC.RECORDS], 'after': [hashlib.sha256(r).hexdigest() for r in after], 'years_after': [int.from_bytes(r[0x27:0x29], 'little') for r in after],
    'new_record': list(after[0]), 'week_after': week_state[0], 'season_after': week_state[1]}, indent=1))
d.terminate(); print('done')
