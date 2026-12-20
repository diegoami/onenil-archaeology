#!/usr/bin/env python3
"""T355: when the European final's draw `06E8:117C` fires, from the original. A run of the week oracle (T160, F160) from the saved game `league24` (week 47, season 1: the group stage of the European Cup is under way,
F197-F198) with Watch match off through the original's menu (T167) and the declared team repair of T163/T166 (`first-eligible-remaining-v2`: the original asks for a team when a player of the first eleven is ineligible), over weeks 48-54, with code hooks on `06E8:1384` (the cup round's entry: its two arguments), `06E8:117C` (the final's draw and the group payments),
the pairing writer `1B55:3B99` and the payment `1B55:4B1C`. One row per week.

    python3 runs/T355/weeks.py --run [--weeks N]    write weeks-r0001.json (refuses to overwrite)
    python3 runs/T355/weeks.py --check              validate the record; with the saved game, repeat the first two weeks byte for byte

The saved game is one of the owner's (`T60-later-season-game-saves-r0001.tar.gz` of the Drive, unpacked under `.cache/T355-saves/league24`); images stay under .cache (rule 14). Captures take .cache/capture.lock (rule 18).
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
SAVE = CACHE / 'T355-saves' / 'league24' / 'SAVE1.1-0'
LOCK = CACHE / 'capture.lock'
GAME_WEEK = 144042                  # R32: the game state's byte 0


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
    import team_selection as ts
    saved = SAVE.read_bytes()
    o = oracle.Oracle(saved, team_policy=ts.POLICY_V2)      # a declared repair (T163, T166): the original asks for a team when a player of the first eleven is ineligible
    setting = cfg.set_watch(o, 0)
    g = o.g
    cur = {}

    def at_1384(guest):
        cur['1384'].append([guest.stack_word(6), guest.stack_word(4)])          # [week, kind]: a far call, the kind pushed last

    def at_117c(guest):
        cur['117c'] += 1
        cur['before'] = {'dcae': list(guest.mem(guest.DS * 16 + 0xDCAE, 8)), 'dca6': list(guest.mem(guest.DS * 16 + 0xDCA6, 8))}

    def at_3b99(guest):
        cur['3b99'].append([guest.stack_word(k) for k in (4, 6, 8, 10, 12)])      # (flag, kind, week, second club, first club): the top of the stack first

    def at_4b1c(guest):
        cur['4b1c'].append([guest.stack_word(4), guest.stack_word(6)])            # (the amount, the club)

    g.code_hook('06E8:1384', at_1384)
    g.code_hook('06E8:117C', at_117c)
    g.code_hook('1B55:3B99', at_3b99)
    g.code_hook('1B55:4B1C', at_4b1c)
    out = []
    for n in range(1, weeks + 1):
        cur.clear()
        cur.update({'1384': [], '117c': 0, '3b99': [], '4b1c': [], 'before': None})
        image, info = o.week()
        game = image[GAME_WEEK:GAME_WEEK + 0x20]
        out.append({'week': image[GAME_WEEK], 'image_sha256': sha(image), 'draws': info['draws'], 'calls_1384': cur['1384'], 'calls_117c': cur['117c'], 'before_117c': cur['before'],
                    'pairings_3b99': cur['3b99'], 'payments_4b1c': cur['4b1c'], 'game_bytes_9_10': list(game[9:11]), 'team_selections': len(info.get('team_selections') or [])})
        print(f'  week {out[-1]["week"]}: 1384 {cur["1384"]}, 117C {cur["117c"]}, 3B99 {len(cur["3b99"])}, 4B1C {len(cur["4b1c"])}', flush=True)
    return {'schema': 'final-draw/1', 'source': 'T60 league24', 'source_sha256': sha(saved), 'setting': {k: setting[k] for k in ('setting', 'want', 'before', 'after', 'draws')}, 'weeks': out}


def problems(rec):
    bad = []
    if rec.get('schema') != 'final-draw/1':
        bad.append('schema')
    weeks = [w['week'] for w in rec['weeks']]
    if weeks != list(range(weeks[0], weeks[0] + len(weeks))):
        bad.append(f'the weeks {weeks} are not consecutive')
    for w in rec['weeks']:
        if len(w['image_sha256']) != 64:
            bad.append(f'week {w["week"]}: bad digest')
        if w['calls_117c'] != sum(1 for c in w['calls_1384'] if c == [0x39, 6]):
            bad.append(f'week {w["week"]}: 117C calls {w["calls_117c"]} against the 1384 calls {w["calls_1384"]}')
        if w['calls_117c'] and (len(w['payments_4b1c']) < 8 or w['before_117c'] is None):
            bad.append(f'week {w["week"]}: the final draw without its eight group payments')
    return bad


def check():
    rec = json.loads(RECORD.read_text())
    bad = problems(rec)
    if bad:
        raise SystemExit('T355 FAILED: weeks record: ' + '; '.join(bad))
    fired = [w['week'] for w in rec['weeks'] if w['calls_117c']]
    print(f'T355 weeks record ok: weeks {rec["weeks"][0]["week"]}-{rec["weeks"][-1]["week"]}, the final draw 117C fired in week(s) {fired}')
    if not SAVE.exists():
        print('T355 skipped the weeks replay: no saved game under .cache')
        return
    try:
        import oracle
        oracle.match.find_state(oracle.START)
    except SystemExit:
        print('T355 skipped the weeks replay: no start state under .cache')
        return
    with locked():
        again = run(2)
    key = ('image_sha256', 'calls_1384', 'calls_117c', 'payments_4b1c', 'game_bytes_9_10')
    if [[w[k] for k in key] for w in again['weeks']] != [[w[k] for k in key] for w in rec['weeks'][:2]]:
        raise SystemExit('T355 FAILED: the first two weeks did not repeat byte for byte')
    print('T355 weeks replay ok: weeks 48-49 repeated byte for byte')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--run', action='store_true')
    p.add_argument('--check', action='store_true')
    p.add_argument('--weeks', type=int, default=7)
    a = p.parse_args()
    if a.run:
        if RECORD.exists():
            raise SystemExit(f'{RECORD} exists: records are never overwritten')
        with locked():
            rec = run(a.weeks)
        RECORD.write_text(json.dumps(rec, indent=1) + '\n')
    if a.check:
        check()
