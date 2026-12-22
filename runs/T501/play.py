#!/usr/bin/env python3
"""T501: the human centre forward's goals by lineup slot, measured in runs of the original (F496): the oracle plays the corpus save `league8` week after week with Watch match off, with the human club's lineup
arranged in one of four ways, and every scorer the goal scheduler `0AB9:DD02` accepts is counted by slot.

    A block that runs too long (a match where an injured player of the human club stays on offers substitutions every few minutes, T160) is cut by the caller (`timeout`) and marked `stopped`.
    .cache/venv/bin/python runs/T501/play.py --run NAME --save S [--weeks N]    play N weeks (default 4) from the corpus save S with the arrangement NAME (A, B, C or D)
                                                                      appends one line a week to play-NAME-S-r0001.jsonl (append-only; a run that stops resumes from the last week's image under .cache/T501)
    python3 runs/T501/play.py --check                                  validates the records' shape and sums (no originals needed)

Arrangements (the human club 130's words in its squad list, the places 1 ... 11 the first eleven; the centre forward is the player of first position 12, id 2593, who stands in place 10 in the save):
  A  as saved: the centre forward in place 10
  B  the centre forward and the player of place 5 exchanged: the centre forward in place 5
  C  the centre forward and the player of place 7 exchanged: the centre forward in place 7
  D  as A, with the club's formation byte (+0x39 of its row) set to the byte of formation 10 (DS:93F7 + 10), a formation whose role row has no centre forward (F492)
The lineup is set in the save's club row (the state the Players screen leaves: F331), not by keys; the oracle's declared team policy repairs a first eleven that has an ineligible player (T160). The record holds counts and decoded
values, no original byte (rule 14). Runs take the capture lock (rule 18).
"""
import argparse
import fcntl
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / '.cache'
SAVES = ('league8', 'league10', 'league12-cup-qf', 'league16', 'league24')       # corpus saves of the same career (Watch match off)
CLUB, CF = 130, 2593
ROW = 90186 + 62 * (CLUB - 1)               # the club's 62-byte row in the save (F156 R28)
FORMATION10 = 204                           # DS:93F7 + 10
ARRANGEMENTS = {'A': {'swap': None, 'formation': None}, 'B': {'swap': 5, 'formation': None}, 'C': {'swap': 7, 'formation': None}, 'D': {'swap': None, 'formation': FORMATION10}}
SLOT_LOCATION = '0AB9:DE96'                 # DD02 after the refusal test: the draw is accepted (the frame: [bp-0x24] the slot, [bp-0x1c] the side)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def arranged(raw, name):
    """The save with the arrangement: the words of the club's list exchanged, the formation byte set."""
    data = bytearray(raw)
    spec = ARRANGEMENTS[name]
    if spec['swap']:
        a, b = ROW + 2 * 9, ROW + 2 * (spec['swap'] - 1)            # the places 10 and `swap`
        data[a:a + 2], data[b:b + 2] = bytes(data[b:b + 2]), bytes(data[a:a + 2])
    if spec['formation'] is not None:
        data[ROW + 0x39] = spec['formation']
    return bytes(data)


def run(name, save_name, weeks, record):
    sys.path.insert(0, str(ROOT / 'runtime' / 'emul'))
    sys.path.insert(0, str(ROOT / 'tools' / 'data'))
    import oracle
    raw = (CACHE / 'saves' / save_name / 'SAVE1.1-0').read_bytes()
    images = CACHE / 'T501'
    images.mkdir(exist_ok=True)
    done = [json.loads(line) for line in record.read_text().splitlines()] if record.exists() else []
    played = [w for w in done if 'week' in w]
    if played:                                          # a resumed run: from the last week's image
        data = (images / f'{name}-{save_name}-week{played[-1]["week"]:02d}.sav').read_bytes()
        if sha(data) != played[-1]['image_sha256']:
            raise SystemExit('the stored image is not the last week\'s')
    else:
        data = arranged(raw, name)
        with open(record, 'a') as out:
            out.write(json.dumps({'task': 'T501', 'arrangement': name, 'spec': ARRANGEMENTS[name], 'save': save_name, 'save_sha256': sha(raw), 'arranged_sha256': sha(data), 'start_state_sha256': oracle.START,
                                  'team_policy': 'first-eligible-remaining-v2', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()}, separators=(',', ':')) + '\n')
    o = oracle.Oracle(data, team_policy='first-eligible-remaining-v2')
    g = o.g
    goals = []

    def accepted(guest):
        bp, ss = guest.reg('bp'), guest.reg('ss')
        who = guest.word_at(ss * 16 + ((bp - 0x24) & 0xFFFF))
        side = guest.word_at(ss * 16 + ((bp - 0x1C) & 0xFFFF))
        other = 1 if side == 1 else 0
        club = guest.rd(0xD6E4 + 2 * other)
        pid = guest.word_at(guest.far(0xD7C2) + 62 * club - 0x40 + 2 * who)
        p8 = guest.far(0xD7BA) + 8 * pid
        humans = {guest.rd(0xDCBA, 1), guest.rd(0xDCBB, 1)} - {0}
        goals.append({'club': club, 'human': int(club in humans), 'slot': who, 'player': pid, 'cur': guest.mem(p8 + 6, 1)[0], 'first': guest.mem(p8 + 7, 1)[0], 'counted': guest.rd(0xD6DD, 1)})
    g.code_hook(SLOT_LOCATION, accepted)
    for _ in range(weeks - len(played)):
        goals.clear()
        started = time.monotonic()
        try:
            image, info = o.week()
        except Exception as error:                      # an input the oracle does not give: the run ends here
            with open(record, 'a') as out:
                out.write(json.dumps({'stopped': str(error)[:200]}) + '\n')
            break
        week = image[oracle.WEEK]
        (images / f'{name}-{save_name}-week{week:02d}.sav').write_bytes(image)
        row = {'week': week, 'seconds': round(time.monotonic() - started), 'goals': [dict(x) for x in goals], 'image_sha256': sha(image), 'team_selections': len(info['team_selections'])}
        with open(record, 'a') as out:
            out.write(json.dumps(row, separators=(',', ':')) + '\n')
        print(name, 'week', week, row['seconds'], 's', len(goals), 'goals', sum(x['human'] for x in goals), 'human', flush=True)


def load(path):
    lines = [json.loads(line) for line in Path(path).read_text().splitlines()]
    return {**lines[0], 'weeks': lines[1:]}


def tally(record):
    """Counts from a record: all goals by slot, the human club's goals by slot, the centre forward's goals by slot."""
    allslots, human, forward = {}, {}, {}
    for w in record['weeks']:
        for x in w.get('goals', []):
            if not x['counted']:
                continue
            allslots[x['slot']] = allslots.get(x['slot'], 0) + 1
            if x['human']:
                human[x['slot']] = human.get(x['slot'], 0) + 1
                if x['player'] == CF:
                    forward[x['slot']] = forward.get(x['slot'], 0) + 1
    return allslots, human, forward


WEIGHTS = {2: 1, 3: 1, 4: 1, 5: 2, 6: 2, 7: 2, 8: 3, 9: 6, 10: 6, 11: 6}      # F492: the slots' shares of 30 draws


def binomial_tail(n, k, p, upper):
    """P(X >= k) when `upper`, else P(X <= k), for X ~ Binomial(n, p)."""
    from math import comb
    mass = [comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(n + 1)]
    return sum(mass[k:]) if upper else sum(mass[:k + 1])


def summary():
    out = {}
    for path in sorted(HERE.glob('play-*-r0001.jsonl')):
        rec = load(path)
        allslots, human, forward = tally(rec)
        goals = sum(human.values())
        cf = sum(forward.values())
        slot = next((s for s in forward), None)
        out[f"{rec['arrangement']}/{rec['save']}"] = {'weeks': len([w for w in rec['weeks'] if 'week' in w]), 'human_goals': goals, 'human_by_slot': dict(sorted(human.items())), 'all_by_slot': dict(sorted(allslots.items())),
                                   'forward_goals': cf, 'forward_by_slot': dict(sorted(forward.items()))}
    return out


def analysis():
    """The goals of the distinct week states of all blocks (arrangements that the original's re-sort made equal give the same week: counted once): all goals by slot, the human club's, the centre forward's."""
    weeks = {}
    for path in sorted(HERE.glob('play-*-r0001.jsonl')):
        rec = load(path)
        for w in rec['weeks']:
            if 'week' in w:
                weeks[(rec['save'].replace('saves/', '').split('/')[0], w['week'], json.dumps(w['goals'], sort_keys=True))] = w['goals']
    goals = [x for v in weeks.values() for x in v if x['counted']]
    human = [x for x in goals if x['human']]
    by_slot = lambda xs: {s: sum(1 for x in xs if x['slot'] == s) for s in range(2, 12)}
    forward = [x for x in human if x['player'] == CF]
    return {'weeks': len(weeks), 'all': by_slot(goals), 'human': by_slot(human), 'forward': by_slot(forward)}


def chi_square(counts):
    """Pearson's statistic of the counts by slot against the table's weights (9 degrees of freedom; 16.9 at 5%)."""
    n = sum(counts.values())
    return sum((counts[s] - n * w / 30) ** 2 / (n * w / 30) for s, w in WEIGHTS.items())


def check():
    problems = []
    for path in sorted(HERE.glob('play-*-r0001.jsonl')):
        rec = load(path)
        if rec.get('task') != 'T501' or rec['arrangement'] not in ARRANGEMENTS:
            problems.append(f'{path.name}: not an arrangement record')
            continue
        for w in rec['weeks']:
            for x in w.get('goals', []):
                if not 2 <= x['slot'] <= 11:
                    problems.append(f'{path.name} week {w.get("week")}: a goal in the slot {x["slot"]}')
    for p in problems:
        print('FAIL', p)
    a = analysis()
    for who in ('all', 'human'):
        if a[who] and sum(a[who].values()) and chi_square(a[who]) > 16.9:
            problems.append(f'{who}: the goals by slot do not fit the table (chi square {chi_square(a[who]):.1f})')
    for p in problems:
        print('FAIL', p)
    if not problems:
        print(f"weeks {a['weeks']}, goals {sum(a['all'].values())} (human {sum(a['human'].values())}, the centre forward {sum(a['forward'].values())}), chi square all {chi_square(a['all']):.1f}, human {chi_square(a['human']):.1f}")
        print('T501 play ok:', ', '.join(f'{p.name}: {len(load(p)["weeks"])} weeks' for p in sorted(HERE.glob('play-*-r0001.jsonl'))) or 'no records')
    return 1 if problems else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run')
    ap.add_argument('--save', default='league8', choices=SAVES)
    ap.add_argument('--weeks', type=int, default=4)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--summary', action='store_true')
    a = ap.parse_args()
    if a.summary:
        print(json.dumps(summary(), indent=1))
        return 0
    if a.run:
        record = HERE / f'play-{a.run}-{a.save}-r0001.jsonl'
        if record.exists() and any('stopped' in line for line in record.read_text().splitlines()[1:]):
            print(f'{record.name}: the block is stopped')
            return 0
        with open(CACHE / 'capture.lock', 'w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            run(a.run, a.save, a.weeks, record)
        print('wrote', record.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
