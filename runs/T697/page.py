#!/usr/bin/env python3
"""T697 (F692): the text page `[DS:DD5C]` at the waits of T661's first team screen in play.

    python3 runs/T697/page.py [--lock-held]

Week 8 from the week-7 image, Watch on, T661's script (runs/T642/keyscript.py). Team-screen wait n is the n-th wait for a key on `0AB9:D5D6` after the match's first poll;
the page is taken before the key of the wait is queued. From the first entry of `D5D6` in play the last writer of every byte of the page is noted. At wait 1 a fork opens
the tactics (Down, Return); at wait 11 (the squad list) a fork presses Insert. Whole pages go to .cache/oracle/T697 (private: names, stored screens); the record
runs/T697/pages-r0001.json holds digests, differing positions and writers only.
"""
import argparse
import fcntl
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T642')]
import keyscript  # noqa: E402

OUT = ROOT / '.cache/oracle/T697'


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


class Done(Exception):
    pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lock-held', action='store_true')
    a = ap.parse_args()
    import oracle
    import configuration as cfg
    import unicorn
    from unicorn import x86_const as X
    if not a.lock_held:
        lock = open(ROOT / '.cache/capture.lock', 'w')
        fcntl.flock(lock, fcntl.LOCK_EX)
    OUT.mkdir(parents=True, exist_ok=True)
    (image,) = (ROOT / '.cache/oracle/T619/images').glob('week-07-*.1-0')
    raw = image.read_bytes()
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    cfg.set_watch(o, 1)
    g, w = o.g, o.w
    base = w.draws
    ks = keyscript.KeyScript(json.loads((ROOT / 'runs/T661/after-goal-sub-view-script.json').read_text()))
    page = {}                      # name -> {'bytes', 'draw', 'wait'}
    writer, state = {}, {'at': None, 'variant': 'main', 'entry': None}

    def written(uc, access, address, size, value, data):
        pc = g.image_address(uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP))
        for k in range(size):
            writer[address - state['at'] + k] = pc

    def on_entry(g_):
        if ks.s['poll'] and state['at'] is None:
            state['at'] = g.far(0xDD5C)
            state['entry'] = g.mem(state['at'], 4000)
            g.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, written, None, state['at'], state['at'] + 3999)

    def take(name, wait):
        page[name] = {'bytes': g.mem(state['at'], 4000), 'wait': wait, 'draw': w.draws - base, 'writers': dict(writer)}

    def finish():
        for name, p in page.items():
            (OUT / f'{name}.bin').write_bytes(p['bytes'])
        (OUT / f"{state['variant']}.json").write_text(json.dumps({name: {k: v for k, v in p.items() if k != 'bytes'} for name, p in page.items()}))
        if state['variant'] == 'main':
            (OUT / 'entry.bin').write_bytes(state['entry'])

    def on_wait(g_):               # before the script's own hook: the wait about to be answered is waits + 1
        if not ks.s['inside']['team'] or ks._queued(g_) or state['at'] is None:
            return
        n = ks.s['waits']['team'] + 1
        v = state['variant']
        if v == 'main' and n in (1, 2, 10, 11):
            take({1: 'wait-01', 2: 'wait-02', 10: 'wait-10', 11: 'squad-list'}[n], n)
        if v == 'main' and n in (1, 11):
            pid = os.fork()
            if pid:
                print('fork', n, 'status', os.waitpid(pid, 0)[1], flush=True)
            else:
                state['variant'] = 'tactics' if n == 1 else 'panel-other-page'
                page.clear()
                keys = ['Down', 'Return'] if n == 1 else ['Ins']
                state['until'] = n + len(keys)
                ks.script = [{'at': {'screen': 'team', 'n': n + k}, 'key': key} for k, key in enumerate(keys)]
                ks.s['given'], ks.s['open'] = {}, []
                return
        if v == 'main' and n == 11:
            finish()
            raise Done
        if v != 'main' and n == state['until']:
            take(v, n)
            finish()
            os._exit(0)
    keyscript.CODES['Ins'] = 13
    g.code_hook('0AB9:D5D6', on_entry)
    g.code_hook('24BC:0C17', on_wait)
    ks.install(w)
    try:
        o.week()
    except Done:
        pass
    print('done', sorted(page), {k: (p['draw'], sha(p['bytes'])[:8]) for k, p in page.items()}, flush=True)


if __name__ == '__main__':
    main()
