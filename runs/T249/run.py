#!/usr/bin/env python3
"""T249: the seasonal history list with two records and the viewer of each (F241, F244); a second season's end on the game that T248's route leaves.

    python3 runs/T249/run.py <SAVE1.1-0 after a first season's end> <SAVE1.95 of that season> <out dir>

The first save is the game file after the first season's rollover (the game of T248's runs: week 0, season 2, with one history record); the second is the
seasonal file that the first season's `y` wrote. The run sets the week byte to 0x39 (the week before the season's end, F240), starts the game with both
files in its directory, answers the season-end question with `y` (which writes `SAVE1.96`), walks to `Seasonal history`, and takes screenshots of the list
(two records: `1995/96` newest, `1994/95`), of the cursor's keys, of the viewer of each record and of its league table.
Needs `apt-get install -y dosbox-x xdotool` (DOSBox-X 2024.03.01) and Xvfb; take the capture lock first (CLAUDE.md rule 18).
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
raw = Path(sys.argv[1]).read_bytes(); first_seasonal = Path(sys.argv[2]).read_bytes()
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
out=Path(sys.argv[3]); out.mkdir(parents=True,exist_ok=True)
scratch=Path('/tmp/solo-run-t249'); shutil.rmtree(scratch,ignore_errors=True)
class D(driver.Driver):
    def _start_xvfb(self):
        (self.game_dir/'SAVE1.1-0').write_bytes(save); (self.game_dir/'SAVE1.95').write_bytes(first_seasonal)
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
    for n in ('SAVE1.1-0','SAVE1.95','SAVE1.96'):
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
assert 'SEASON  1996/97' in t
before=names('before-list'); snap('before-list')
step(['Return'],2,'01-list-newest'); snap('list')
step(['Down'],1,'02-list-older'); step(['Down'],1,'03-list-older-again'); step(['Up'],1,'04-list-newest-again'); step(['Up'],1,'05-list-newest-top')
step(['Return'],8,'06-viewer-newest'); snap('viewer-newest')
step(['Return'],4,'07-table-newest'); step(['Escape'],3,'08-back-newest'); step(['Escape'],4,'09-list-after-newest')
step(['Down'],1,'10-list-older'); step(['Return'],8,'11-viewer-older'); snap('viewer-older')
step(['Return'],4,'12-table-older'); step(['Escape'],3,'13-back-older'); step(['Escape'],4,'14-list-after-older'); step(['Escape'],4,'15-menu')
final = (d.game_dir/'SAVE1.1-0').read_bytes(); block = offsets['[DS:DCBC]']       # the history records of the game now (F182: 30 records of 0x3B bytes)
history = [{'index': k + 1, 'year': struct.unpack('<H', final[block + 0x3B * k + 0x27:][:2])[0]} for k in range(30) if final[block + 0x3B * k + 0x18]]
(out/'files.json').write_text(json.dumps({'history': history, 'table_first': premier_table(first_seasonal), 'table_second': premier_table((d.game_dir/'SAVE1.96').read_bytes()),
    'source_save_sha256': hashlib.sha256(raw).hexdigest(), 'seasonal_save_sha256': hashlib.sha256(first_seasonal).hexdigest(), 'crafted_save_sha256': hashlib.sha256(save).hexdigest(),
    'source_week_byte': raw[WEEK_AT], 'before': before, 'files': files}, indent=1)); d.terminate(); print('done')
