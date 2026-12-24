"""T682: two small follow-up runs on F674. Needs the private cache; takes the capture lock. `python3 runs/T682/observe.py`.

1. abroad-long, week 20: from the image after week 19 (the one T679's `abroad-long` steps reach), the week with the v2 team repair:
   what the repair does and which message stops the week.
2. twice-no-match, week 18: the list buffer `DS:D4FB` at the end of the cup draw `06E8:0A44`.
"""
import fcntl
import hashlib
import json
import sys
from pathlib import Path

from unicorn import UC_HOOK_MEM_WRITE

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runs/T679'), str(ROOT / 'runtime/emul'), str(ROOT / 'runtime')]
import observe as duty                                                        # noqa: E402  (T679's runner)
import oracle                                                                 # noqa: E402

WEEK19 = ROOT / '.cache/oracle/T682/abroad-long-after-week19'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def abroad():
    o = oracle.Oracle(WEEK19.read_bytes(), team_policy=duty.POLICY)
    g, w = o.w.g, o.w
    game = duty.Game(o)
    g.code_hook('24BC:19A6', lambda g: g.put(g.reg('ss') * 16 + ((g.reg('sp') + 4) & 0xFFFF), b'\0\0'))
    club = game.human()
    before = game.squad(club)
    w.started = w.finished = False
    w.board, w.screen_i, w.run_on = None, 0, 0

    def stop(week):
        for line in week.g.screen().text().splitlines():
            if any(m in line for m in oracle.NEEDS_INPUT):
                raise oracle.NeedsInput(line.strip())

    repairs, end = [], None
    for _ in range(3):
        try:
            w.play(max_screens=25, on_boundary=stop)
            break
        except oracle.NeedsInput:
            import team_selection
            done = team_selection.repair(o, 'ineligible player')
            repairs.append({p: v['reasons'] for p, v in done.get('players', {}).items() if v.get('reasons')})
        except Exception as error:  # noqa: BLE001
            end = str(error)
    after = game.squad(club)
    last = g.screen().text().rstrip().splitlines()[-1].strip()
    name = g.screen().text().split('--')[0].strip()
    assert name and name in last
    row = g.far(0xD7BA)
    return {'image_after_week19_sha256': sha(WEEK19.read_bytes()), 'squad_before': before, 'refused_starters': repairs,
            'squad_after_repair': after, 'position_byte': {str(p): g.mem(row + 8 * p + 6, 1)[0] for p in after[:11]},
            'bottom_row_after_the_club_name': last.split(name, 1)[1].strip(), 'week_ends': end,
            'keys': sorted({e.get('action') for e in w.events[-12:]})}


def cup():
    seen = {}
    init = oracle.Oracle.__init__

    def patched(self, *a, **k):
        init(self, *a, **k)
        g = self.w.g
        ds = g.DS * 16
        last = {}

        def wrote(uc, access, address, size, value, data):
            for i in range(size):
                last[address + i - (ds + 0xD4FB)] = g.where()
        g.mu.hook_add(UC_HOOK_MEM_WRITE, wrote, None, ds + 0xD4FB, ds + 0xD4FB + 0xB0)

        def done(g):
            frame = g.reg('ss') * 16 + g.reg('bp')
            count, n = g.word_at(frame - 4), g.word_at(frame + 8)
            places = list(g.mem(ds + 0xD4FC, n))
            seen.update(clubs_that_won=count, places_asked=n, list=places,
                        leftover=[{'place': p, 'club': places[p - 1], 'last_written_at': last.get(p)} for p in range(count + 1, n + 1)])
        g.code_hook('06E8:0AC6', done)

    oracle.Oracle.__init__ = patched
    out = ROOT / '.cache/oracle/T682/twice-no-match'
    out.mkdir(parents=True, exist_ok=True)
    duty.run('twice-no-match', out)
    oracle.Oracle.__init__ = init
    step = json.loads((out / 'twice-no-match.json').read_text())['steps'][-1]
    return {**seen, 'week': step['week'], 'draws': step['draws'], 'image_sha256': step['image_sha256']}


def main():
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    record = {'schema': 'onenil-arch/t682-questions/1', 'abroad_week20': abroad(), 'twice_no_match_week18': cup()}
    n = 1
    while (HERE / f'questions-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'questions-r{n:04d}.json', 'x') as handle:
        json.dump(record, handle, separators=(',', ':'))
        handle.write('\n')


if __name__ == '__main__':
    main()
