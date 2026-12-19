#!/usr/bin/env python3
"""T331: what the original does with the human club's players in a first season's weeks: a run of the week oracle (T160, F160) on the shipped `SAVE1.1-0` with Watch match off (T167) and code hooks on the list
builder `01EF:01B2`, the list's append `1B55:453D`, the pass `06E8:3A1D`, the buyer search `06E8:2BA1` (its answer at `3AA0`) and the offer `06E8:36EA`. One row per week.

    python3 runs/T331/weeks.py --run [--weeks N]    write weeks-r0001.json (refuses to overwrite)
    python3 runs/T331/weeks.py --check              validate the record; with the shipped save, repeat the first two weeks byte for byte

Images stay under .cache/oracle (rule 14). Captures take .cache/capture.lock (rule 18).
"""
import argparse
import fcntl
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / '.cache'
sys.path.insert(0, str(ROOT / 'runtime' / 'emul'))
sys.path.insert(0, str(ROOT / 'tools' / 'data'))
RECORD = HERE / 'weeks-r0001.json'
SAVE = CACHE / 'One-Nil96' / 'SAVE1.1-0'
LOCK = CACHE / 'capture.lock'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def locked():
    LOCK.parent.mkdir(exist_ok=True)
    f = open(LOCK, 'w')
    fcntl.flock(f, fcntl.LOCK_EX)
    return f


def run(weeks):
    import configuration as cfg
    import oracle
    saved = SAVE.read_bytes()
    o = oracle.Oracle(saved)
    setting = cfg.set_watch(o, 0)
    g = o.g
    cur = {}

    def club_of(pid):
        return g.mem(g.far(0xD7BA) + 8 * pid, 1)[0]

    def human(club):
        return club in (g.rd(0xDCBA, 1), g.rd(0xDCBB, 1))

    def at_append(guest):
        pid = guest.stack_word(4)
        cur['appends'].append([pid, club_of(pid)])

    def at_builder(guest):
        cur['builder'] += 1
        cur['d142_before'] = [guest.rd(0xD142 + 2 * k, 2) for k in (1, 2)]

    def at_pass(guest):
        cur['pass'] += 1
        cur['list_count'] = guest.rd(0xD686, 2)

    def at_offer(guest):
        cur['offers'].append(guest.stack_word(4))

    def at_buyer_entry(guest):
        cur['_pid'] = guest.stack_word(2)

    def at_buyer_answer(guest):
        pid = cur.pop('_pid', None)
        if pid is not None and human(club_of(pid)):
            cur['human_attempts'].append([pid, guest.reg('ax') & 0xFFFF])

    g.code_hook('1B55:453D', at_append)
    g.code_hook('01EF:01B2', at_builder)
    g.code_hook('06E8:3A1D', at_pass)
    g.code_hook('06E8:36EA', at_offer)
    g.code_hook('06E8:2BA1', at_buyer_entry)
    g.code_hook('06E8:3AA0', at_buyer_answer)
    out = []
    for n in range(1, weeks + 1):
        cur.clear()
        cur.update({'appends': [], 'builder': 0, 'pass': 0, 'list_count': None, 'offers': [], 'human_attempts': [], 'd142_before': None})
        image, info = o.week()
        row = {'week': n, 'image_sha256': sha(image), 'draws': info['draws'], 'builder_calls': cur['builder'], 'pass_calls': cur['pass'],
               'list_count': cur['list_count'], 'appended': cur['appends'], 'appended_human': [a for a in cur['appends'] if human(a[1])],
               'human_attempts': cur['human_attempts'], 'offers': cur['offers'], 'd142_before': cur['d142_before'],
               'd142_after': [g.rd(0xD142 + 2 * k, 2) for k in (0, 1, 2)], 'humans': [g.rd(0xDCBA, 1), g.rd(0xDCBB, 1)]}
        out.append(row)
        print(f'  week {n}: list {row["list_count"]}, human appended {row["appended_human"]}, attempts {row["human_attempts"]}, offers {row["offers"]}, D142 {row["d142_after"]}', flush=True)
    return {'schema': 'human-offers/1', 'source': 'One-Nil96/SAVE1.1-0', 'source_sha256': sha(saved),
            'setting': {k: setting[k] for k in ('setting', 'want', 'before', 'after', 'draws')}, 'weeks': out}


def problems(rec):
    bad = []
    if rec.get('schema') != 'human-offers/1' or rec.get('source') != 'One-Nil96/SAVE1.1-0':
        bad.append('schema or source')
    if [w['week'] for w in rec['weeks']] != list(range(1, len(rec['weeks']) + 1)):
        bad.append('the weeks are not 1 to n')
    for w in rec['weeks']:
        if w['builder_calls'] != 1 or w['pass_calls'] != 1 or len(w['image_sha256']) != 64:
            bad.append(f'week {w["week"]}: the builder and the pass run once a week')
        if len(w['appended']) != w['list_count'] and w['list_count'] != 0:
            bad.append(f'week {w["week"]}: {len(w["appended"])} appends for a list count of {w["list_count"]}')
        if len(w['offers']) > len(w['human_attempts']):
            bad.append(f'week {w["week"]}: more offers than attempts')
        if any(a not in w['appended_human'] for a in [[p, c] for p, c in w['appended'] if c in w['humans']]):
            bad.append(f'week {w["week"]}: human appends disagree')
    return bad


def check():
    rec = json.loads(RECORD.read_text())
    bad = problems(rec)
    if bad:
        raise SystemExit('T331 FAILED: weeks record: ' + '; '.join(bad))
    offers = sum(len(w['offers']) for w in rec['weeks'])
    print(f'T331 weeks record ok: {len(rec["weeks"])} weeks of the shipped save, {sum(len(w["appended_human"]) for w in rec["weeks"])} appends of the human club\'s players, {offers} offers shown')
    if not SAVE.exists():
        print('T331 skipped the weeks replay: no shipped save under .cache')
        return
    try:
        import oracle
        oracle.match.find_state(oracle.START)
    except SystemExit:
        print('T331 skipped the weeks replay: no start state under .cache')
        return
    with locked():
        again = run(2)
    key = ('image_sha256', 'appended', 'human_attempts', 'offers', 'd142_after', 'list_count')
    if [[w[k] for k in key] for w in again['weeks']] != [[w[k] for k in key] for w in rec['weeks'][:2]]:
        raise SystemExit('T331 FAILED: the first two weeks did not repeat byte for byte')
    print('T331 weeks replay ok: weeks 1-2 repeated byte for byte')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--run', action='store_true')
    p.add_argument('--check', action='store_true')
    p.add_argument('--weeks', type=int, default=6)
    a = p.parse_args()
    if a.run:
        if RECORD.exists():
            raise SystemExit(f'{RECORD} exists: records are never overwritten')
        with locked():
            rec = run(a.weeks)
        RECORD.write_text(json.dumps(rec, indent=1) + '\n')
    if a.check:
        check()
