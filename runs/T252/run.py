#!/usr/bin/env python3
"""T252: what writes SAVE1.1-0 after the new season's screens: the Auto save game setting (+0xF4 of the week-state record) queues the save key after a week advance (F248).

    python3 runs/T252/run.py <One-Nil96/SAVE1.1-0 of the cache> <out dir> <auto save byte: 0 or 1>

The run of T246 (the shipped save with the week byte set to 0x39: PLAY NEXT GAME, two keys, the season-end question; `y`, the summaries, three Escapes, the menu walked to
`Seasonal history`, Return for the list, Return for the viewer) with the byte `+0xF4` of the week-state record (`Auto save game`, F229) set on the host to the third argument
before the game starts, and the files of the game directory read at every step (size, digest, week and season bytes, the setting's byte, change time). Nothing after the viewer's
opening is done (the driver's savestate read aborts DOSBox-X once it is open, F241).
Needs `apt-get install -y dosbox-x xdotool` (DOSBox-X 2024.03.01) and Xvfb; take the capture lock first (CLAUDE.md rule 18): `flock .cache/capture.lock python3 -B runs/T252/run.py ...`.
"""
import sys, time, json, shutil, threading, hashlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'runtime/driver'))
import driver
import screens
WEEK_AT = 144042        # byte 0 of the week-state record [DS:D7D2] in a saved game (tools/data/save.py: block offset 144042)
auto = int(sys.argv[3]); assert auto in (0, 1)
AUTO_AT = WEEK_AT + 0xF4        # the byte `Auto save game` of the week-state record (F229)
src = bytearray(Path(sys.argv[1]).read_bytes()); src[WEEK_AT] = 0x39      # the week before the season's end (F240)
src[AUTO_AT] = auto
save = bytes(src); print('crafted save sha256', __import__('hashlib').sha256(save).hexdigest(), flush=True)
out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
scratch=Path('/tmp/solo-run-t252'); shutil.rmtree(scratch,ignore_errors=True)
class D(driver.Driver):
    def _start_xvfb(self):
        (self.game_dir/'SAVE1.1-0').write_bytes(save)
        return super()._start_xvfb()
    def _wait_window(self,timeout):
        w=super()._wait_window(timeout); time.sleep(3); return w
d=D(workdir=scratch,game_dir=scratch/'game')
d.launch()
n=0
events = []                      # every change of a game file, found by a poll of 0.1 s: when, in which step, what the file then is
cur = {'tag': 'launch'}
stop = threading.Event()
t0 = time.monotonic()
def poll():
    last = {}
    while not stop.is_set():
        for nm in ('SAVE1.1-0', 'SAVE1.95'):
            f = d.game_dir / nm
            try:
                st = f.stat(); key = (st.st_ctime_ns, st.st_size)
                if last.get(nm) == key or st.st_size != len(save): continue
                b = f.read_bytes()
            except OSError: continue
            if len(b) != len(save): continue
            last[nm] = key
            events.append({'at': round(time.monotonic() - t0, 1), 'step': cur['tag'], 'file': nm, 'sha256': hashlib.sha256(b).hexdigest(),
                           'week': b[WEEK_AT], 'season': b[WEEK_AT + 1], 'auto': b[AUTO_AT]})
        time.sleep(0.1)
threading.Thread(target=poll, daemon=True).start()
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
    cur['tag'] = 'step%03d-%s' % (len(files), '+'.join(keys))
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
            b=p.read_bytes(); st=p.stat(); o[n]={'ctime_ns':st.st_ctime_ns,'mtime_ns':st.st_mtime_ns,'bytes':len(b),'sha256':__import__('hashlib').sha256(b).hexdigest(),'week_byte':b[WEEK_AT],'season_byte':b[WEEK_AT+1],'year_word':int.from_bytes(b[1:3],'little'),'auto_byte':b[AUTO_AT]}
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
(out/'files.json').write_text(json.dumps({'auto_save_byte':auto,'humans':save[WEEK_AT + 3],'manager':save[WEEK_AT + 4],'crafted_save_sha256':__import__('hashlib').sha256(save).hexdigest(),'before':before,'files':files,'events':events},indent=1)); stop.set(); d.terminate(); print('done')
