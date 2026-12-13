#!/usr/bin/env python3
"""T245: the original's seasonal history viewer, run on a crafted save (F241).

    python3 runs/T245/run.py <One-Nil96/SAVE1.1-0 of the cache> <out dir>

Needs `apt-get install -y dosbox-x xdotool` (DOSBox-X 2024.03.01, the version the driver requires) and Xvfb; take the capture
lock first (CLAUDE.md rule 18): `flock .cache/capture.lock python3 -B runs/T245/run.py ...`.
The save is the shipped one with the week byte set to 0x39: PLAY NEXT GAME, two keys, and the game asks the season-end question (F240).
The route: answer `y` (the seasonal save), pass the summaries, walk the menu to `Seasonal history`, Return (the list), Return (the
viewer), Escape twice; screenshots are taken with the emulator's own capture (the driver's savestate screen read aborts DOSBox-X once
the viewer has been opened, so none is taken after it). Keys can be dropped, hence the menu is walked one Down at a time.
"""
import sys, time, json, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'runtime/driver'))
import driver
import screens
WEEK_AT = 144042        # byte 0 of the week-state record [DS:D7D2] in a saved game (tools/data/save.py: block offset 144042)
src = bytearray(Path(sys.argv[1]).read_bytes()); src[WEEK_AT] = 0x39      # the week before the season's end (F240)
save = bytes(src); print('crafted save sha256', __import__('hashlib').sha256(save).hexdigest(), flush=True)
out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
scratch=Path('/tmp/solo-run'); shutil.rmtree(scratch,ignore_errors=True)
class D(driver.Driver):
    def _start_xvfb(self):
        (self.game_dir/'SAVE1.1-0').write_bytes(save)
        return super()._start_xvfb()
    def _wait_window(self,timeout):
        w=super()._wait_window(timeout); time.sleep(3); return w
d=D(workdir=scratch,game_dir=scratch/'game')
d.launch()
n=0
def shot(name):
    before=set((d.workdir/'cap').glob('*.png')); d._hostkey('p')
    t=time.monotonic()+10
    while time.monotonic()<t:
        p=set((d.workdir/'cap').glob('*.png'))-before
        if len(p)==1:
            f=p.pop(); a=f.read_bytes(); time.sleep(.3)
            if a==f.read_bytes() and a.endswith(b'IEND\xaeB`\x82'):
                (out/f'{name}.png').write_bytes(a); print('shot',name,flush=True); return
        time.sleep(.1)
    print('shot timeout',name,flush=True)
def step(keys, wait=1, name=None):
    for k in keys: d.keys(k)
    time.sleep(wait)
    if name: shot(name)

def names(tag):
    st=d.read()[1]
    out={}
    for nm,off,n in (('D731',0xD731,14),('D73E',0xD73E,0x51),('D6EC',0xD6EC,0x53)):
        b=st.ds_bytes(off,n); out[nm]=bytes(b[1:1+b[0]]).decode(); print(tag,nm,out[nm],flush=True)
    return out
def hl():
    s=d.screen(); return screens.highlighted(s), s.text()
for keys,w in [(['y'],1),(['Return'],1),(['space'],1),(['space'],1),(['y'],1)]+[(['space'],1)]*5+[(['Escape'],1)]*3+[([],1)]: step(keys,w)
for _ in range(25):
    h,t=hl()
    if h and h[0][1]=='Seasonal history': break
    step(['Down'],0.6)
print('on',h,flush=True)
assert 'SEASON  1995/96' in t
before=names('before-list')
step(['Return'],2); shot('01-history-list')
step(['Return'],8,'02-viewer')
step(['Escape'],4,'03-after-escape-1')
step(['Escape'],4,'04-after-escape-2')
d.terminate(); print('done')
