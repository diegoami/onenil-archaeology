#!/usr/bin/env python3
"""T247: the seasonal history viewer when the season-end question was answered `n` (F241 item 5.2, F240): the message `Cannot find seasonal info for this year...`.

    python3 runs/T247/run.py <One-Nil96/SAVE1.1-0 of the cache> <out dir>

Needs `apt-get install -y dosbox-x xdotool` (DOSBox-X 2024.03.01) and Xvfb; take the capture lock first (CLAUDE.md rule 18):
`flock .cache/capture.lock python3 -B runs/T247/run.py ...`. The save is the shipped one with the week byte set to 0x39 (as T245, T246): PLAY NEXT GAME, two keys,
the question; the answer is `n` (no seasonal file is written), the summaries are passed, the menu is walked to `Seasonal history`, Return opens the list, Return on its
first record asks for the file `SAVE1.95`, which does not exist: the red bar and the notice are read (no viewer has opened, so the driver's screen read still works); the keys
at them are Escape then a letter, then a letter then Escape; the files of the game directory and the names `DS:D731`, `DS:D73E`, `DS:D6EC` are read at each step.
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
scratch=Path('/tmp/solo-run-t247'); shutil.rmtree(scratch,ignore_errors=True)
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
for keys,w in [(['y'],1),(['Return'],1),(['space'],1),(['space'],1),(['n'],1)]+[(['space'],1)]*5+[(['Escape'],1)]*3+[([],1)]: step(keys,w)
for _ in range(25):
    h,t=hl()
    if h and h[0][1]=='Seasonal history': break
    step(['Down'],0.6)
print('on',h,flush=True)
assert 'SEASON  1995/96' in t
before=names('before-list'); snap('before-list')
screens_={}
def look(tag, keys, wait, shotname):
    step(keys, wait); shot(shotname); snap(tag); t=d.screen().text(); screens_[tag]=t.splitlines(); print(tag, repr(t.splitlines()[24].rstrip()), repr(t.splitlines()[0].strip()[:60]), flush=True)
look('list', ['Return'], 2, '01-history-list')
look('error', ['Return'], 3, '02-error-bar')
look('notice', ['Escape'], 2, '03-notice')            # Escape at the red bar: the notice still follows
look('list-again', ['space'], 2, '04-list-again')      # a key that is not Escape at the notice: the list goes on
look('error-2', ['Return'], 3, '05-error-bar-2')
look('notice-2', ['space'], 2, '06-notice-2')
look('menu', ['Escape'], 2, '07-after-escape')         # Escape at the notice: the list ends too
after=names('after')
(out/'files.json').write_text(json.dumps({'crafted_save_sha256':__import__('hashlib').sha256(save).hexdigest(),'before':before,'after':after,'files':files,'screens':screens_},indent=1)); d.terminate(); print('done')
