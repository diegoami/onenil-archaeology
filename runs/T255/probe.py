#!/usr/bin/env python3
"""T255 probe: after which key does the human club's squad list close up? (the 12 bytes of review #559's block comparison, F248 limit)

    python3 runs/T255/probe.py <save> <out dir> [<auto save byte, default 1>]

T252's route with, after every key and before the seasonal history list opens, a read of the human club's 62-byte record from the emulator's memory (`[DS:D7C2]` far pointer, club 130, index 129):
the 20 squad words (+0) and the squad size (+0x32). Prints and records them per step (`club.json`). Nothing is pressed after the last Down.
Needs `apt-get install -y dosbox-x xdotool` (DOSBox-X 2024.03.01) and Xvfb; take the capture lock first (CLAUDE.md rule 18).
"""
import sys, time, json, shutil, threading, hashlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'runtime/driver'))
import driver
import screens
WEEK_AT = 144042        # byte 0 of the week-state record [DS:D7D2] in a saved game (tools/data/save.py: block offset 144042)
auto = int(sys.argv[3]) if len(sys.argv) > 3 else 1; assert auto in (0, 1)
AUTO_AT = WEEK_AT + 0xF4        # the byte `Auto save game` of the week-state record (F229)
src = bytearray(Path(sys.argv[1]).read_bytes()); src[WEEK_AT] = 0x39      # the week before the season's end (F240)
src[AUTO_AT] = auto
save = bytes(src); print('crafted save sha256', __import__('hashlib').sha256(save).hexdigest(), flush=True)
out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
scratch=Path('/tmp/solo-run-t255'); shutil.rmtree(scratch,ignore_errors=True)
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
clubs = {}
def club(tag):
    st = d.read()[1]
    far = st.ds_bytes(0xD7C2, 4); at = int.from_bytes(far[2:4], 'little') * 16 + int.from_bytes(far[:2], 'little')
    rec = st.memory(at + 129 * 62, 62)
    words = [int.from_bytes(rec[2 * k:2 * k + 2], 'little') for k in range(20)]
    text = d.screen().text()
    txt = text.splitlines()
    bottom = txt[-1].strip() if txt else ''
    clubs[tag] = {'words': words, 'size': rec[0x32], 'main_menu': bottom.startswith('INS-Change information'), 'players_screen': 'PLAYER DETAILS' in text and '-move player' in text,
                  'player_details': 'PLAYER DETAILS' in text, 'transfer_news': 'TRANSFER' in text and 'NEWS' in text, 'press_key': 'press any key' in text or 'press a' in text}
    print('club', tag, words[:12], rec[0x32], {k: v for k, v in clubs[tag].items() if v is True}, flush=True)
def step(keys, wait=1, name=None):
    cur['tag'] = 'step%03d-%s' % (len(files), '+'.join(keys))
    for k in keys: d.keys(k)
    time.sleep(wait)
    snap('step%03d-%s'%(len(files),'+'.join(keys)))
    club('step%03d-%s'%(len(files),'+'.join(keys)))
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
(out/'club.json').write_text(json.dumps(clubs, indent=1)); stop.set(); d.terminate(); print('done')
