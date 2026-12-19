#!/usr/bin/env python3
"""T327: does the shipped `SAVE1.1-0` reach the forced sale `1B55:378A` in its first weeks? A run of the week oracle (T160, F160) with Watch match off through the original's menu (T167),
with code hooks on the debt test `1B55:36B5` (every call with its return address; the answers are read at the week advance's own site, `01EF:4E4B`; any other call is a screen's, F208) and on the forced sale's entry. One row per week: what the test answered for each
human manager, how often `378A` was entered, and the money and the debt limit read from the week's end image by `1B55:3673` and `364E`.

    python3 runs/T327/reach.py --run [--weeks N]    append the weeks to reach-r0001.json (refuses to overwrite)
    python3 runs/T327/reach.py --check              validate the record; with the shipped save, repeat the first two weeks byte for byte

Images stay under .cache/oracle/T327 (rule 14). Captures take .cache/capture.lock (rule 18).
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
sys.path.insert(0, str(HERE))
RECORD = HERE / 'reach-r0001.json'
SAVE = CACHE / 'One-Nil96' / 'SAVE1.1-0'
LOCK = CACHE / 'capture.lock'
TEST_RETURN = '01EF:4E4B'       # the instruction after `call far 1B55:36B5` in the week advance (4E46)
SALE = '1B55:378A'
DEBT_TEST = '1B55:36B5'
GAME_CLUB = 0xDCB9


def sha(b):
    return hashlib.sha256(b).hexdigest()


def club_of(raw, m):
    """`DS:DCB9 + m`: the human manager `m`'s club byte, from the block `DS:DCBA` (two bytes: managers 1 and 2) of the image."""
    import save
    o = 0
    for dest, size in save.BLOCKS:
        if dest == 'DS:DCBA':
            return raw[o + m - 1]
        o += size
    raise SystemExit('no DS:DCBA block')


def week_row(oracle_obj, number, image, info, hooks):
    import sale_oracle as o327
    rows = {}
    for m in (1, 2):
        ax, dx, _ = o327.image_call(image, (0x1B55, 0x3673), [m])
        bal = ((dx << 16) | ax) - ((1 << 32) if dx & 0x8000 else 0)
        club = club_of(image, m)
        lax, ldx, _ = o327.image_call(image, (0x1B55, 0x364E), [club]) if club else (0, 0, [])
        rows[str(m)] = {'club': club, 'money': bal, 'limit': (ldx << 16) | lax}
    return {'week': number, 'image_sha256': sha(image), 'draws': info['draws'], 'test_calls': list(hooks['test']), 'test_answers': list(hooks['answers']),
            'sale_entries': hooks['sale'], 'money': rows}


def run(weeks):
    import configuration as cfg
    import oracle
    saved = SAVE.read_bytes()
    o = oracle.Oracle(saved)
    setting = cfg.set_watch(o, 0)
    g = o.g
    hooks = {'test': [], 'answers': [], 'sale': 0}

    def at_sale(guest):
        hooks['sale'] += 1
    def at_return(guest):
        hooks['answers'].append(guest.reg('ax') & 0xFF)
    def at_test(guest):
        hooks['test'].append([guest.stack_word(4), guest.image_address(guest.stack_word(2), guest.stack_word(0))])
    g.code_hook(DEBT_TEST, at_test)
    g.code_hook(SALE, at_sale)
    g.code_hook(TEST_RETURN, at_return)
    out = []
    for n in range(1, weeks + 1):
        hooks.update({'test': [], 'answers': [], 'sale': 0})
        image, info = o.week()
        out.append(week_row(o, n, image, info, hooks))
        print(f'  week {n}: {out[-1]["money"]} test {hooks["answers"]} sale {hooks["sale"]}', flush=True)
    return {'schema': 'forced-sale-reach/1', 'source': 'One-Nil96/SAVE1.1-0', 'source_sha256': sha(saved), 'setting': {k: setting[k] for k in ('setting', 'want', 'before', 'after', 'draws')},
            'weeks': out}


def locked():
    LOCK.parent.mkdir(exist_ok=True)
    f = open(LOCK, 'w')
    fcntl.flock(f, fcntl.LOCK_EX)
    return f


def problems(rec):
    out = []
    if rec.get('schema') != 'forced-sale-reach/1' or rec.get('source') != 'One-Nil96/SAVE1.1-0':
        out.append('schema or source')
    if [w['week'] for w in rec['weeks']] != list(range(1, len(rec['weeks']) + 1)):
        out.append('the weeks are not 1 to n')
    for w in rec['weeks']:
        weekly = [c for c in w['test_calls'] if c[1] == TEST_RETURN]
        if len(weekly) != len(w['test_answers']) or [c[0] for c in weekly] != [1, 2] or len(w['image_sha256']) != 64:
            out.append(f'week {w["week"]}: the test calls and answers disagree')
        if w['sale_entries'] != sum(1 for a in w['test_answers'] if a):
            out.append(f'week {w["week"]}: the forced sale was entered {w["sale_entries"]} times for {w["test_answers"]}')
    return out


def check():
    rec = json.loads(RECORD.read_text())
    bad = problems(rec)
    if bad:
        raise SystemExit('T327 FAILED: reach record: ' + '; '.join(bad))
    over = [w['week'] for w in rec['weeks'] if w['sale_entries']]
    print(f'T327 reach record ok: {len(rec["weeks"])} weeks of the shipped save, the forced sale entered in weeks {over or "none"}')
    if not SAVE.exists():
        print('T327 skipped the reach replay: no shipped save under .cache')
        return
    try:
        import oracle
        oracle.match.find_state(oracle.START)
    except SystemExit:
        print('T327 skipped the reach replay: no start state under .cache')
        return
    with locked():
        again = run(2)
    if [(w['image_sha256'], w['sale_entries'], w['test_answers'], w['money']) for w in again['weeks']] != \
            [(w['image_sha256'], w['sale_entries'], w['test_answers'], w['money']) for w in rec['weeks'][:2]]:
        raise SystemExit('T327 FAILED: the first two weeks did not repeat byte for byte')
    print('T327 reach replay ok: weeks 1-2 repeated byte for byte')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--run', action='store_true')
    p.add_argument('--check', action='store_true')
    p.add_argument('--weeks', type=int, default=8)
    a = p.parse_args()
    if a.run:
        if RECORD.exists():
            raise SystemExit(f'{RECORD} exists: records are never overwritten')
        with locked():
            rec = run(a.weeks)
        RECORD.write_text(json.dumps(rec, indent=1) + '\n')
    if a.check:
        check()
