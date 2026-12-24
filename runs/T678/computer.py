#!/usr/bin/env python3
"""T678: the computer's substitutions over whole weeks, Watch off: each side's counts as the kick-off's rules leave them (0AB9:E414), every call of the substitution
routine 0AB9:A94B and every change charged (0AB9:B018), with the counts before it. In a `bench` job the first two bench players of each computer side are made
unfit just before the kick-off's count (declared, at 0AB9:E398).

    python3 runs/T678/computer.py --run JOB [JOB ...]     private output in .cache/oracle/T678; takes the capture lock; the jobs run in forked processes
"""
import argparse
import fcntl
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench  # noqa: E402

# name: (the image whose next week is played, whether the computer's bench is made unfit)
JOBS = {'friendly': ('config-long-control-week01.1-0', False), 'league': ('config-long-control-week08.1-0', False),
        'league-second': ('config-long-control-week06.1-0', False), 'league-bench-out': ('config-long-control-week08.1-0', True)}


def job(name):
    image, unfit = JOBS[name]
    o = bench.build(bench.IMAGES / image)
    g, m = o.w.g, bench.Match(o)
    events, out = [], {'job': name, 'from': image, 'start_image_sha256': bench.hashlib.sha256(o.image()).hexdigest(), 'declared_unfit': []}

    def word(offset):
        return g.word_at(g.reg('ss') * 16 + ((g.reg(offset[0]) + offset[1]) & 0xFFFF))

    def club(side):
        return g.word_at(g.DS * 16 + 0xD6E4 + 2 * side)

    def humans():
        return [g.rd(0xDCBA, 1), g.rd(0xDCBB, 1)]

    def say(kind, **facts):
        events.append({'kind': kind, 'draws': o.w.draws, 'D6DD': g.rd(0xD6DD, 1), **facts})

    def before_count(g):      # 0AB9:E398: the bench's positions are set, the two sides' counts not yet reduced; [bp-1] the side
        side = word(('bp', -1)) & 0xFF
        if unfit and club(side) not in humans():
            for place in (12, 13):
                pid = m.place(club(side), place)
                if pid:
                    at = g.far(0xD7BE) + 15 * pid + 8
                    out['declared_unfit'].append({'club': club(side), 'place': place, 'was': g.mem(at, 1)[0]})
                    g.put(at, b'\0')

    def counted(g):           # 0AB9:E414
        side = word(('bp', -1)) & 0xFF
        say('kickoff', side=side, club=club(side), human=club(side) in humans(), D6E0=g.rd(0xD6E0 + side, 1), minute=g.rd(0xD0AE))

    def asked(g):             # 0AB9:A94B at entry: near, [sp+2] the forced flag, [sp+4] the side, [sp+6] the on-pitch slot
        flag, side, slot = (word(('sp', 2 * i)) & 0xFF for i in (1, 2, 3))
        pid = g.word_at(g.DS * 16 + ((0xCCEF + 0x19 * slot + 0xE) & 0xFFFF))
        say('asked', side=side, club=club(side), forced=flag, slot=slot, player=m.player(pid), D6E0=g.rd(0xD6E0 + side, 1), D6DE=g.rd(0xD6DE + side, 1), minute=g.rd(0xD0AE))

    def charged(g):           # 0AB9:B018: AX = the player whose position decides the charge; [bp+8] the side
        side = word(('bp', 8)) & 0xFF
        say('charged', side=side, club=club(side), human=club(side) in humans(), player=m.player(g.reg('ax')), D6E0=g.rd(0xD6E0 + side, 1), D6DE=g.rd(0xD6DE + side, 1),
            minute=g.rd(0xD0AE))

    for address, fn in (('0AB9:E398', before_count), ('0AB9:E414', counted), ('0AB9:A94B', asked), ('0AB9:B018', charged)):
        g.code_hook(address, fn)
    try:
        img, info = o.week()
        out.update(draws=info['draws'], image_sha256=info['image_sha256'])
    except Exception as error:
        out['error'] = f'{type(error).__name__}: {str(error)[:300]}'
    out['events'] = events
    (bench.OUT / f'computer-{name}.json').write_text(json.dumps(out))
    print(name, 'done', out.get('draws'), len(events), out.get('error'), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', nargs='+', choices=list(JOBS), required=True)
    a = ap.parse_args()
    lock = open(bench.ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    bench.OUT.mkdir(parents=True, exist_ok=True)
    running, waiting, failed = {}, list(a.run), []
    while waiting or running:
        while waiting and len(running) < 4:
            name = waiting.pop(0)
            pid = os.fork()
            if not pid:
                job(name)
                sys.stdout.flush()
                os._exit(0)
            running[pid] = name
        pid, status = os.wait()
        name = running.pop(pid)
        if status:
            failed.append(name)
    print('failed', failed)


if __name__ == '__main__':
    main()
