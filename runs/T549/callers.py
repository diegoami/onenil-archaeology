#!/usr/bin/env python3
"""T549 follow-up (F544): the callers of `0AB9:1AE2` that no run reached, run alone from the committed listings.

    python3 runs/T549/callers.py --record N     callers-r000N.json (append-only)
    python3 runs/T549/callers.py --check        run every scenario again and compare with the newest record

Each scenario runs a routine that reaches the caller, on random records and globals, with the listing's code and the
data segment's initial bytes (no save, no private cache), and notes which instruction last wrote the word 6 bytes below
the stack pointer at `1AE2`'s entry (its `[BP-4]`); when another instruction wrote the
high byte, both are named. Two routines that only draw are replaced by a return: `0F94`
(`ret 8`), which runs below the word looked at, and `1DB7` (`ret 2`). The capture lock is taken for the emulator
(rule 18). Values that are stack offsets or segments are this harness's own.
"""
import argparse, bisect, collections, fcntl, gc, glob, importlib.util, json, random, re, struct, sys
from pathlib import Path
import unicorn
from unicorn import x86_const as X
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('o', ROOT/'runs/T256/oracle.py'); O = importlib.util.module_from_spec(spec); spec.loader.exec_module(O)
segs = collections.defaultdict(list)
for f in sorted(glob.glob(str(ROOT/'static/1-0-exe/code/seg_*.asm'))):
    n = Path(f).name; segs[int(n[4:8], 16)].append(n)
img = {}
for s, parts in segs.items(): img.update(O.listing_bytes(s, parts))
DS, SS, CS = 0x2864, 0x9000, 0x0AB9
data = O.data_bytes(0, 0x10000)
addrs = sorted(img); runs=[]
for a in addrs:
    if runs and runs[-1][0]+len(runs[-1][1]) == a: runs[-1][1].append(img[a])
    else: runs.append((a, bytearray([img[a]])))
routine = []
for s, parts in segs.items():
    for p in parts:
        for l in (ROOT/'static/1-0-exe/code'/p).read_text().splitlines():
            m = re.match(r'; ---- routine (\w{4}):(\w{4})', l)
            if m: routine.append((int(m[1],16)*16+int(m[2],16), m[1]+':'+m[2]))
routine.sort()
def where(a):
    i = bisect.bisect_right(routine, (a, 'zzzz:zzzz'))-1
    base, name = routine[i]; seg = int(name[:4],16)
    return f'{seg:04X}:{a-seg*16:04X} in {name[5:]}'
SENT = 0x8000
last = {}; hits = collections.defaultdict(collections.Counter); state = {'sites': set()}
def onwrite(u, access, address, size, value, d):
    cs, ip = u.reg_read(X.UC_X86_REG_CS), u.reg_read(X.UC_X86_REG_IP)
    for at in range(address, address+size): last[at] = cs*16+ip
def on_1ae2(u, address, size, d):
    sp = u.reg_read(X.UC_X86_REG_SP)
    ret = struct.unpack('<H', bytes(u.mem_read(SS*16+sp, 2)))[0]
    if ret in state['sites']:
        at = SS*16 + sp - 6
        w = last.get(at)
        high = last.get(at + 1)
        name = where(w) if w is not None else 'older than the entry'
        if high != w:     # the two bytes of the word come from different instructions
            name += ', high byte ' + (where(high) if high is not None else 'older than the entry')
        hits[ret][(name, struct.unpack('<H', bytes(u.mem_read(at, 2)))[0] if state.get('values') else None)] += 1
        if state.get('stop', True): u.emu_stop()
def build():
    global uc
    uc = None
    gc.collect()
    uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
    uc.mem_map(0, 0x100000)
    for a, r in runs: uc.mem_write(a, bytes(r))
    uc.mem_write(SENT*16, b'\xf4'*16)
    uc.mem_write(CS*16+0x0F94, b'\xc2\x08\x00')     # 0F94 (drawing), runs only below the word looked at: `ret 8`
    uc.mem_write(CS*16+0x1DB7, b'\xc2\x02\x00')     # 1DB7 (sound/drawing), never before a site: stubbed as `ret 2`
    uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, onwrite, begin=SS*16, end=SS*16+0xFFFF)
    uc.hook_add(unicorn.UC_HOOK_CODE, on_1ae2, begin=CS*16+0x1AE2, end=CS*16+0x1AE2)

def setup(rng, glob_):
    uc.mem_write(DS*16, data)
    uc.mem_write(SS*16, bytes([0xCC])*0x10000)
    w = lambda off, b: uc.mem_write(DS*16+off, bytes(b))
    for k, off in enumerate((0xD7BA, 0xD7BE, 0xD7C2, 0xD7C6, 0xD7CA, 0xD7CE, 0xD7D2, 0xD7D6, 0xD0C0, 0xD08A, 0xD092)):
        seg = 0x4000 + 0x300*k
        uc.mem_write(seg*16, bytes(0x3000))
        w(off, struct.pack('<HH', 0, seg))
    players = bytearray()
    for i in range(256): players += bytes([rng.randrange(2)*1+1, 25, 0, 0, rng.randrange(100,250), rng.randrange(1,15), rng.randrange(14), rng.randrange(14)])
    uc.mem_write(0x40000, bytes(players))
    rows = bytearray()
    for i in range(256): rows += bytes([rng.randrange(0,30) for _ in range(15)])
    uc.mem_write(0x43000, bytes(rows))
    for i in range(1, 23):
        cx, cy = rng.randrange(-8, 9) & 255, rng.randrange(-37, 38) & 255
        rec = bytearray(25)
        rec[0], rec[1], rec[2], rec[3] = cx, cy, cx, cy
        rec[7] = i; rec[14] = i; rec[0x10] = 5; rec[0x13] = 5
        w(0xCCEF + 25*i, rec)
    w(0xD09F, [rng.randrange(1,23)]); w(0x0D56, [11, 0]); w(0xD6E4, [2, 0]); w(0xD6E6, [1, 0])
    w(0xD0AC, [45]); w(0xD0AE, [rng.randrange(90),0]); w(0xD1CE, [1,1])
    ball = [rng.randrange(-8,9)&255, rng.randrange(-37,38)&255]
    w(0xCF46, ball + ball); w(0xCF51, [rng.randrange(1,40), 0]); w(0xCF4D, [1,0,1,0])
    for off, v in glob_.items(): w(off, v)

def run(entry, pushes, sites, far=True, glob_=None, n=300, seed=1, bp=0x8000, frame=None, fix=None):
    state['sites'] = sites; hits.clear(); rng = random.Random(seed); errors = collections.Counter()
    for it in range(n):
        g = glob_(rng) if callable(glob_) else (glob_ or {})
        setup(rng, g)
        if fix: fix(rng)
        sp = 0x7000
        if frame: frame(rng)
        for v in pushes(rng):
            sp -= 2; uc.mem_write(SS*16+sp, struct.pack('<H', v & 0xFFFF))
        if far:
            sp -= 2; uc.mem_write(SS*16+sp, struct.pack('<H', SENT))
        sp -= 2; uc.mem_write(SS*16+sp, struct.pack('<H', 0xFFF0 if not far else 0))
        for r, v in ((X.UC_X86_REG_CS, CS), (X.UC_X86_REG_DS, DS), (X.UC_X86_REG_SS, SS), (X.UC_X86_REG_ES, DS), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_BP, bp), (X.UC_X86_REG_AX,0),(X.UC_X86_REG_DX,0)):
            uc.reg_write(r, v)
        last.clear()
        stop = SENT*16 if far else CS*16
        try:
            uc.emu_start(CS*16+entry, SENT*16 if far else CS*16+0xFFF0, count=200000)
        except unicorn.UcError as e:
            errors[f'{e} at {uc.reg_read(X.UC_X86_REG_CS):04X}:{uc.reg_read(X.UC_X86_REG_IP):04X}'] += 1
            build()
    out = {}
    for ret in sorted(sites):
        writers = {}
        for (writer, value), count in sorted(hits[ret].items(), key=repr):
            entry_ = writers.setdefault(writer, {'reads': 0, 'values': set()})
            entry_['reads'] += count
            entry_['values'].add(value)
        out[f'{ret:04X}'] = {w: {'reads': e['reads'], 'distinct_values': len(e['values']), 'first_values': sorted(e['values'])[:4]} for w, e in sorted(writers.items())}
    return out

def rec(rng, i=None):
    return DS, 0xCCEF + 25*(i or rng.randrange(1,23))


def cell_of(seg, off):
    return bytes(uc.mem_read(seg * 16 + off, 2))


def nest(pick, along=None):
    """A parent frame at SS:0x7800 whose +6 is the record `pick` chooses; the record is the actor, on its target cell."""
    def fix(rng):
        k = pick(rng)
        seg, off = DS, 0xCCEF + 25 * k
        uc.mem_write(SS * 16 + 0x7806, struct.pack('<HH', off, seg))
        uc.mem_write(DS * 16 + 0xD09F, bytes([k]))
        if along is not None:
            y = rng.choice((along, -along)) & 255
            uc.mem_write(seg * 16 + off, bytes([rng.randrange(-4, 5) & 255, y]))
            uc.mem_write(DS * 16 + 0xCF46, cell_of(seg, off))
        uc.mem_write(DS * 16 + 0xD0A8, cell_of(seg, off))
        uc.mem_write(seg * 16 + off + 8, cell_of(seg, off))
    return fix


def parent_of_40c3(rng):
    i = rng.choice((3, 8, 14, 19))
    uc.mem_write(SS * 16 + 0x7804, struct.pack('<H', 0x7900))
    uc.mem_write(SS * 16 + 0x7906, struct.pack('<HH', 0xCCEF + 25 * i, DS))


def p47(rng):
    i = rng.choice((1, 4, 12, 15))
    uc.mem_write(DS * 16 + 0xD09F, bytes([16 if i < 12 else 5]))    # an actor of the other side
    return [*rec(rng, i)]


def g47(rng):
    return {0xD0B8: [1], 0xD0B7: [rng.choice((0, 0, 1))], 0xCF53: [rng.choice((0, 1))], 0xCF54: [rng.choice((0, 1))],
            0xD0BB: [rng.choice((0, 1, 3, 4, 5))], 0xD0B9: [0]}


def parent_side(rng):
    uc.mem_write(SS * 16 + 0x7800 - 0x1F, bytes([rng.choice((0, 1))]))


def outfield(rng):
    return rng.choice((3, 8, 10, 14, 19, 21))


def scenarios():
    frame = lambda rng: [0x7800]
    base = {0xCF53: [0], 0xD0A1: [0]}
    for mode in (1, 2, 4):
        yield f'2CCD mode {mode} -> 2625', (0x2CCD, lambda rng, m=mode: [0x11, m, *rec(rng)], {0x27CE}), {'glob_': lambda rng: {0xD0B7: [rng.choice((0, 0, 1))]}}
    yield '5E09 -> 2CCD -> 2625, dead ball', (0x5E09, frame, {0x27CE}), {'far': False, 'fix': nest(outfield, 20), 'glob_': {0xD0B6: [1], 0xD0B7: [1], 0xD0A1: [0]}}
    yield '3D66 -> 2C84 -> 2BC6', (0x3D66, frame, {0x2BDF}), {'far': False, 'fix': nest(lambda rng: rng.choice((1, 12)), 26), 'glob_': base}
    yield '3D66 -> 2EFE', (0x3D66, frame, {0x2F4C}), {'far': False, 'fix': nest(outfield, 26), 'glob_': base, 'n': 800}
    yield '4BE5 -> 3070 -> 2EFE', (0x4BE5, frame, {0x2F4C}), {'far': False, 'fix': nest(lambda rng: rng.choice((4, 15)), 30), 'glob_': lambda rng: {0xCF54: [1], 0xD0B8: [1], 0xCF51: [1, 0]}, 'n': 1500}
    yield '40C3 -> 3070 -> 2EFE', (0x40C3, frame, {0x2F4C}), {'far': False, 'fix': parent_of_40c3, 'glob_': lambda rng: {0xD09F: [rng.choice((5, 16))], 0xCF54: [1]}, 'n': 800}
    for site in (0x4877, 0x4889, 0x48B1, 0x48C3, 0x497A, 0x49A5, 0x49F3):
        yield f'47F1, the call returning to {site:04X}', (0x47F1, p47, {site}), {'glob_': g47, 'n': 250}
    yield '54E2, the gamble', (0x54E2, lambda rng: [], {0x55CE}), {'far': False, 'glob_': lambda rng: {0xD0BB: [rng.choice((3, 4))], 0xD1CA: [0], 0xD1C9: [0]}}
    yield '8256, every call', (0x8256, frame, {0x82DA, 0x8302}), {'far': False, 'frame': parent_side, 'n': 50, 'stop': False}


def build_record():
    out = {}
    state['values'] = True
    for name, args, options in scenarios():
        state['stop'] = options.pop('stop', True)
        build()
        out[name] = run(*args, **options)
    return {'schema': 't549-callers/1', 'scenarios': out}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--record', type=int)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    (ROOT / '.cache').mkdir(exist_ok=True)
    with open(ROOT / '.cache/capture.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        got = json.loads(json.dumps(build_record()))
    if args.record:
        with open(HERE / f'callers-r{args.record:04d}.json', 'x') as out:
            json.dump(got, out, separators=(',', ':'))
            out.write('\n')
        return 0
    want = json.loads(sorted(HERE.glob('callers-r*.json'))[-1].read_text())
    bad = [name for name in sorted(set(got['scenarios']) | set(want['scenarios'])) if got['scenarios'].get(name) != want['scenarios'].get(name)]
    for name in bad:
        print('differs:', name)
    print('T549 callers:', 'FAILED' if bad else 'ok')
    return 1 if bad else 0


if __name__ == '__main__':
    raise SystemExit(main())
