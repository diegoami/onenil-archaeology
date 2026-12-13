#!/usr/bin/env python3
"""T248: the six items of the seasonal history viewer on a seasonal game with a played season (F241, F244); the route of T246 on a mid-season save.

    python3 runs/T248/run.py <a save of a game in the middle of a season, e.g. the T61 pre-league28 SAVE1.1-0> <out dir>

Needs `apt-get install -y dosbox-x xdotool` (DOSBox-X 2024.03.01, the version the driver requires) and Xvfb; take the capture
lock first (CLAUDE.md rule 18): `flock .cache/capture.lock python3 -B runs/T248/run.py ...`.
The save is the given one with the week byte set to 0x39: PLAY NEXT GAME, two keys, and the game asks the season-end question (F240);
`y` writes the seasonal file, which is that game as it was. The route then walks the menu to `Seasonal history`, Return (the list), Return (the
viewer), and for each of the six items Return, a screenshot, Escape, a screenshot, Down; on item 6 (the clubs) it also presses Return, Down, the
space bar and Escape; at last Escape twice. Screenshots are taken with the emulator's own capture (the driver's savestate screen read aborts
DOSBox-X once the viewer has been opened, so none is taken after it). The league table of the save (the 16 rows of the premier league, as the
screen of item 1 shows them) is decoded from the file and written to files.json: numbers only, no name.
"""
import sys, time, json, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'runtime/driver'))
import driver
import screens
WEEK_AT = 144042        # byte 0 of the week-state record [DS:D7D2] in a saved game (tools/data/save.py: block offset 144042)
import hashlib, struct
sys.path.insert(0, str(ROOT / 'tools/data'))
import save as savefmt
raw = Path(sys.argv[1]).read_bytes()
src = bytearray(raw); src[WEEK_AT] = 0x39      # the week before the season's end (F240)
save = bytes(src); print('crafted save sha256', hashlib.sha256(save).hexdigest(), flush=True)
offsets, _o = {}, 0
for _d, _s in savefmt.BLOCKS:
    offsets[_d] = _o; _o += _s
def premier_table(b, level=1):
    """F217 item 1, 3: the 16 rows of the league of the level, in the order array DS:D7D6, each the 12-byte record (DS:D7C6 + 12 club - 12): P HW HD HL AW AD AL F A PTS."""
    rows = []
    for i in range(16 * level, 16 * level + 16):
        club = b[offsets['DS:D7D6'] + i]; r = b[offsets['[DS:D7C6]'] + 12 * club - 12:][:12]
        rows.append([r[0], r[2], r[4], r[6], r[3], r[5], r[7], *struct.unpack('<HH', r[8:12]), r[1]])
    return rows
out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
scratch=Path('/tmp/solo-run-t248'); shutil.rmtree(scratch,ignore_errors=True)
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
for i in range(1,7):
    step(['Return'],4,'item%d'%i)
    if i==6:
        step(['Return'],3,'item6-return'); step(['Down'],1,'item6-down'); step(['space'],4,'item6-space'); step(['Escape'],3,'item6-space-esc'); step(['Return'],3,'item6-return-2')
    step(['Escape'],3,'item%d-back'%i)
    step(['Down'],1)
step(['Escape'],4,'end-1'); step(['Escape'],4,'end-2')
(out/'files.json').write_text(json.dumps({'source_save_sha256':hashlib.sha256(raw).hexdigest(),'crafted_save_sha256':hashlib.sha256(save).hexdigest(),'source_week_byte':raw[WEEK_AT],'table':premier_table(save),'before':before,'files':files},indent=1)); d.terminate(); print('done')
