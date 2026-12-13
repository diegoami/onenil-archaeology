#!/usr/bin/env python3
"""T246: the viewer saves the current game over its own file and reloads it (F241, F240); the run of T245 with the files of the game directory read at each step.

    python3 runs/T246/run.py <One-Nil96/SAVE1.1-0 of the cache> <out dir> [season byte]

With a season byte (1 ... 255) the run edits byte 1 of the week-state record of `SAVE1.1-0` on the host after the viewer has opened, before the
first Escape: the game that the viewer's final load shows then tells whether it read that file (the label of the season follows the byte, F240 item 4).

Needs `apt-get install -y dosbox-x xdotool` (DOSBox-X 2024.03.01, the version the driver requires) and Xvfb; take the capture
lock first (CLAUDE.md rule 18): `flock .cache/capture.lock python3 -B runs/T246/run.py ...`.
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
edit=int(sys.argv[3]) if len(sys.argv)>3 else None
out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
scratch=Path('/tmp/solo-run-t246'); shutil.rmtree(scratch,ignore_errors=True)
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
    snap('step%03d-%s'%(len(files),'+'.join(keys)))
    if name: shot(name)

files={}
def snap(tag):
    g=d.game_dir; o={}
    for n in ('SAVE1.1-0','SAVE1.95'):
        p=g/n
        if p.exists():
            b=p.read_bytes(); st=p.stat(); o[n]={'ctime_ns':st.st_ctime_ns,'mtime_ns':st.st_mtime_ns,'bytes':len(b),'sha256':__import__('hashlib').sha256(b).hexdigest(),'week_byte':b[WEEK_AT],'season_byte':b[WEEK_AT+1],'year_word':int.from_bytes(b[1:3],'little')}
    files[tag]=o; print('files',tag,json.dumps(o),flush=True)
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
before=names('before-list'); snap('before-list')
step(['Return'],2); shot('01-history-list'); snap('list')
step(['Return'],8,'02-viewer'); snap('viewer')
if edit is not None:
    f=d.game_dir/'SAVE1.1-0'; b=bytearray(f.read_bytes()); b[WEEK_AT+1]=edit; f.write_bytes(bytes(b)); snap('edited')
step(['Escape'],4,'03-after-escape-1'); snap('after-escape-1')
step(['Escape'],4,'04-after-escape-2'); snap('after-escape-2')
(out/'files.json').write_text(json.dumps({'edit_season_byte':edit,'crafted_save_sha256':__import__('hashlib').sha256(save).hexdigest(),'before':before,'files':files},indent=1)); d.terminate(); print('done')
