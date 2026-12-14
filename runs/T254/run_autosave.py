#!/usr/bin/env python3
"""T254: the autosave of T252 again, with a stable read of every write and the saved game's blocks compared (review #559, #561).

    python3 runs/T254/run_autosave.py <One-Nil96/SAVE1.1-0 of the cache> <out dir> <auto save byte: 0 or 1>

T252's route (the shipped save with the week byte 0x39 and the byte `+0xF4` of the week-state record set on the host; `y`, Return, two spaces, `y`, the summaries, the menu walked to
`Seasonal history`, Return for the list, Return for the viewer), with the poll changed: a change of a game file's (ctime, size) is accepted only when the file reads the same twice, 0.15 s
apart, with the same (ctime, size) before and after; an unstable read is not taken (it is tried again at the next poll, and counted). Every accepted observation keeps the file's bytes in the
run's scratch folder (never in git) and, in `files.json`, the week-state fields, the digest of the whole file and **the digest (first 16 hex digits) of each of the 28 blocks of the saved game**
(tools/data/save.py BLOCKS). After the run the blocks of the observations are compared in pairs: the number of bytes that differ in each block, and for a block with at most 64 differing bytes each one (block, offset, the two values: decoded numbers, not the original's file).
The record says what the host saw; it does not count the guest's writes.
Needs `apt-get install -y dosbox-x xdotool` (DOSBox-X 2024.03.01) and Xvfb; take the capture lock first (CLAUDE.md rule 18).
"""
import sys, time, json, shutil, threading, hashlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'runtime/driver'))
sys.path.insert(0, str(ROOT / 'tools/data'))
import driver
import screens
import save as savefmt
WEEK_AT = 144042        # byte 0 of the week-state record [DS:D7D2] in a saved game (tools/data/save.py: block offset 144042)
BLOCK_SPANS, _o = [], 0
for _name, _n in savefmt.BLOCKS:
    BLOCK_SPANS.append((_o, _n)); _o += _n
assert _o == 194426
auto = int(sys.argv[3]); assert auto in (0, 1)
AUTO_AT = WEEK_AT + 0xF4        # the byte `Auto save game` of the week-state record (F229)
src = bytearray(Path(sys.argv[1]).read_bytes()); src[WEEK_AT] = 0x39      # the week before the season's end (F240)
src[AUTO_AT] = auto
save = bytes(src); print('crafted save sha256', __import__('hashlib').sha256(save).hexdigest(), flush=True)
out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
scratch=Path('/tmp/solo-run-t254'); shutil.rmtree(scratch,ignore_errors=True)
class D(driver.Driver):
    def _start_xvfb(self):
        (self.game_dir/'SAVE1.1-0').write_bytes(save)
        return super()._start_xvfb()
    def _wait_window(self,timeout):
        w=super()._wait_window(timeout); time.sleep(3); return w
d=D(workdir=scratch,game_dir=scratch/'game')
d.launch()
n=0
events = []                      # every accepted observation of a change of a game file: when, in which step, what the file then is
unstable = {'reads': 0}          # the changes seen whose read was not stable (tried again at the next poll)
captured = []                    # the bytes of each observation (in memory only; the files are never committed)
cur = {'tag': 'launch'}
stop = threading.Event()
t0 = time.monotonic()
def stable_read(f, key):
    """The bytes of `f` when two reads 0.15 s apart agree with each other and with the (ctime, size) before and after, and are as long as the save; else None."""
    st = f.stat()
    if (st.st_ctime_ns, st.st_size) != key or st.st_size != len(save): return None
    a = f.read_bytes(); time.sleep(0.15); b = f.read_bytes(); st2 = f.stat()
    if a != b or (st2.st_ctime_ns, st2.st_size) != key or len(a) != len(save): return None
    return a
def poll():
    last = {}
    while not stop.is_set():
        for nm in ('SAVE1.1-0', 'SAVE1.95'):
            f = d.game_dir / nm
            try:
                st = f.stat(); key = (st.st_ctime_ns, st.st_size)
                if last.get(nm) == key: continue
                b = stable_read(f, key)
            except OSError: continue
            if b is None:
                unstable['reads'] += 1; continue
            last[nm] = key
            captured.append(b)
            events.append({'at': round(time.monotonic() - t0, 1), 'step': cur['tag'], 'file': nm, 'sha256': hashlib.sha256(b).hexdigest(),
                           'week': b[WEEK_AT], 'season': b[WEEK_AT + 1], 'humans': b[WEEK_AT + 3], 'manager': b[WEEK_AT + 4], 'auto': b[AUTO_AT],
                           'blocks': [hashlib.sha256(b[o:o + n]).hexdigest()[:16] for o, n in BLOCK_SPANS]})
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
stop.set()
time.sleep(0.3)
games = [n for n, e in enumerate(events) if e['file'] == 'SAVE1.1-0']
diffs = []
for x, y in zip(games, games[1:]):
    per = [sum(1 for k in range(o, o + n) if captured[x][k] != captured[y][k]) for o, n in BLOCK_SPANS]
    few = [{'block': n, 'offset': k - o, 'from': captured[x][k], 'to': captured[y][k]}
           for n, (o, m), c in zip(range(len(BLOCK_SPANS)), BLOCK_SPANS, per) if 0 < c <= 64 for k in range(o, o + m) if captured[x][k] != captured[y][k]]
    diffs.append({'from': x, 'to': y, 'bytes_per_block': per, 'total': sum(per), 'changes_of_small_blocks': few})
(out/'files.json').write_text(json.dumps({'auto_save_byte':auto,'humans':save[WEEK_AT + 3],'manager':save[WEEK_AT + 4],'crafted_save_sha256':hashlib.sha256(save).hexdigest(),'before':before,'files':files,'events':events,
    'unstable_reads':unstable['reads'],'blocks':[n for n,_ in savefmt.BLOCKS],'diffs':diffs},indent=1)); d.terminate(); print('done')
