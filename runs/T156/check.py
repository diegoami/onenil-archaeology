#!/usr/bin/env python3
"""T156: authenticate the world loader (F156) on every local 96 save.

--check, per save of the corpus (.cache/saves/*/SAVE*.1-0 and the shipped
.cache/One-Nil96/SAVE1.1-0): the digest is the record's; every club's squad
list (its 62-byte record, plus a human club's game-state list) is exactly the
set of players whose 8-byte record names the club; every member resolves to a
name; the derived counts equal the record's.

On the T54 save - the F7 save of step-0130, whose digest step-0131's restart
names, so the state of the recorded table (step-0118) and top scorers
(step-0124) - it verifies the witnessed anchors:
  1. sub_4694's table for the Premier block reproduces step-0124's twenty rows
     in order (surname, club, count);
  2. each Premier club's members' outfield counts, plus the witnessed goals of
     a player who left the club, equal the club's F (step-0118) plus its League
     Cup Round 1 goals (step-0108);
  3. the human club, player by player: every member's count is the number of
     its witnessed scorer rows (league matches 1-4, the cup tie); the
     goalkeeper's count is the goals conceded in those matches;
on the new-season save (T61-r0004's F7 after its reset table, step-0030)
every club's members sum to the table's F; and the shipped save resolves T152's 18 Blackburn names (initial + surname by
id) and T150's M Bosnich.

--mutation perturbs in memory a squad-list word, a count byte and a name
offset; each must be refused. Without the cache the check skips, saying so.
--record writes runs/T156/world-r0001.json (append-only: never overwrites).
"""
import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import world  # noqa: E402

RECORD = HERE / 'world-r0001.json'
CACHE = ROOT / '.cache'
LEAGUE_DIR = CACHE / 'One-Nil96'
T54 = ROOT / 'runs/T54/session-r0001'
T143 = ROOT / 'runs/T143/cup-week-r0001.json'
T152 = ROOT / 'runs/T152/blackburn-squad-block-r0001.json'
SHIPPED = 'One-Nil96/SAVE1.1-0'
BOSNICH = (0x46AB - 3) // 8          # F150's witnessed entry, as an id


def sha(b):
    return hashlib.sha256(b).hexdigest()


def step(n):
    return json.loads((T54 / f'step-{n:04d}.json').read_text())


def corpus():
    paths = sorted((CACHE / 'saves').glob('*/SAVE*.1-0'))
    shipped = CACHE / SHIPPED
    return ([shipped] if shipped.exists() else []) + paths


def league_for(save):
    """The league file whose header (F03 R01/R02) the save carries (R24/R25)."""
    for p in sorted(LEAGUE_DIR.glob('*.DAT')):
        if p.read_bytes()[:3] == save[:3]:
            return p
    raise SystemExit(f'no league file in {LEAGUE_DIR} carries the header {save[:3].hex()}')


# --- the per-save facts ------------------------------------------------------
def membership_errors(w):
    errors = []
    human, human2 = w.humans()
    for c in range(1, world.CLUBS + 1):
        listed = {p for p in w.squad_list(c) if p}
        if c == human:
            listed |= {p for p in w.human_list(0) if p}
        elif c == human2:
            listed |= {p for p in w.human_list(1) if p}
        if listed != w.members(c):
            errors.append(c)
    return errors


def facts(w):
    players = w.players()
    return {
        'week': w.week(),
        'players': len(players),
        'clubs_with_members': len({w.club_of(p) for p in players}),
        'goalkeepers': sum(1 for p in players if w.group(p) == 0),
        'count_sum_outfield': sum(w.count(p) for p in players if w.group(p) != 0),
        'count_sum_goalkeepers': sum(w.count(p) for p in players if w.group(p) == 0),
        'membership_mismatches': membership_errors(w),
        'unnamed_members': sum(1 for p in players if not w.name(p)),
    }


# --- the T54 anchors -----------------------------------------------------------
TOP_ROW = re.compile(r'│ (\S) (.+?) {2,}(.+?)-* +(\d+) │')
TABLE_ROW = re.compile(r'│\s*\d+│ (.+?)-* │(.+)')
CUP_ROW = re.compile(r'-*([A-Za-z][\w .&]*?)√?\s+(\d+)v(\d+)\s+([A-Za-z][\w .&]*?)-*(?=\s{2,}|$)', re.M)
RESULT_ROW = re.compile(r'-*([A-Za-z][\w .&]*?)\s+(\d+)v(\d+)\s+([A-Za-z][\w .&]*?)-*\s*│')


def witnessed():
    top = [(m.group(2).strip(), m.group(3).strip(), int(m.group(4)))
           for m in TOP_ROW.finditer(step(124)['text'])]
    table = {}
    for m in TABLE_ROW.finditer(step(118)['text']):
        cols = [c.strip() for c in m.group(2).split('│')]
        table[m.group(1).strip('-').strip()] = {'F': int(cols[7]), 'A': int(cols[8])}
    cup = {}
    for m in CUP_ROW.finditer(step(108)['text']):
        cup[m.group(1).strip()] = int(m.group(2))
        cup[m.group(4).strip()] = int(m.group(3))
    t143 = json.loads(T143.read_text())
    matches = [(mt['home'], mt['away'], mt['score'], [s['name'] for s in mt['blackburn_scorers']])
               for mt in t143['league_matches']]
    m4 = RESULT_ROW.search(step(117)['text'])          # MATCH NO #4, not in T143's record
    matches.append((m4.group(1).strip(), m4.group(4).strip(),
                    [int(m4.group(2)), int(m4.group(3))], []))
    fx = t143['fixture']
    matches.append((fx['home'], fx['away'], fx['score'], [s['name'] for s in fx['scorers']]))
    return top, table, cup, matches


def anchors(w, before, league):
    top, table, cup, matches = witnessed()
    out, errors = {}, []
    names = {league.club_name(c): c for c in range(1, world.CLUBS + 1)}
    order = w.save[world.R33:world.R33 + world.CLUBS]
    block = next(s for s in range(1, world.CLUBS + 1, 16) if league.club_name(order[s - 1]) in table)
    division, ids = w.top_scorers(block)
    derived = [(w.name(p), league.club_name(w.club_of(p)), w.count(p)) for p in ids]
    out['top_scorers'] = {'division': division, 'block_start': block,
                          'rows_match': derived == top, 'rows': len(derived)}
    if derived != top:
        errors.append('top-20: the derived table differs from step-0124')
    # the human club's own witnessed scorers and conceded goals
    human = w.humans()[0]
    hname = league.club_name(human)
    scored, conceded = {}, 0
    for home, away, score, scorers in matches:
        side = 0 if home == hname else 1
        conceded += score[1 - side]
        for s in scorers:
            scored[s] = scored.get(s, 0) + 1
    label = lambda p: f'{w.initial(p)} {w.name(p)}'  # noqa: E731
    keeper = w.squad_list(human)[0]
    per_player = {}
    for p in sorted(w.members(human)):
        want = conceded if p == keeper and w.group(p) == 0 else scored.get(label(p), 0)
        per_player[label(p)] = [w.count(p), want]
        if w.count(p) != want:
            errors.append(f'{label(p)}: count {w.count(p)}, witnessed {want}')
    departed = sorted(before.members(human) - w.members(human))
    left = {label(p): {'count': w.count(p), 'witnessed_for_club': scored.get(label(p), 0),
                       'now_at': league.club_name(w.club_of(p))} for p in departed}
    for p in departed:
        if w.count(p) < scored.get(label(p), 0):
            errors.append(f'{label(p)}: count below the witnessed goals')
    out['human_club'] = {'club': hname, 'players': per_player, 'conceded': conceded,
                         'departed': left}
    # the club sums against the table's F and the cup tie
    sums = {}
    for club, row in table.items():
        c = names[club]
        total = sum(w.count(p) for p in w.members(c) if w.group(p) != 0)
        if c == human:
            total += sum(v['witnessed_for_club'] for v in left.values())
        want = row['F'] + cup.get(club, 0)
        sums[club] = [total, row['F'], cup.get(club, 0)]
        if total != want:
            errors.append(f'{club}: members {total}, F+cup {want}')
    out['club_sums'] = sums
    return out, errors


RESET = ROOT / 'runs/T61/session-r0004'


def reset_anchor(by_sha):
    """T61-r0004: the new season's reset table (step-0030) and the F7 save of
    the same state (step-0034, named by step-0035's restart): every recorded
    club's members' counts sum to its F."""
    first = json.loads((RESET / 'step-0035.json').read_text())
    digest = first['restart']['saved_files']['SAVE1.1-0']
    if digest not in by_sha:
        return 'skipped: the new-season save is not in the cache', []
    w, errors, sums = by_sha[digest], [], {}
    names = {w.league.club_name(c): c for c in range(1, world.CLUBS + 1)}
    for m in TABLE_ROW.finditer(json.loads((RESET / 'step-0030.json').read_text())['text']):
        club = m.group(1).strip('-').strip()
        f = int([c.strip() for c in m.group(2).split('│')][7])
        total = sum(w.count(p) for p in w.members(names[club]) if w.group(p) != 0)
        sums[club] = [total, f]
        if total != f:
            errors.append(f'reset table {club}: members {total}, F {f}')
    if len(sums) != 16:
        errors.append(f'reset table: {len(sums)} rows parsed, not 16')
    return {'clubs': len(sums), 'save_sha256': digest}, errors


def shipped_anchors(w):
    errors = []
    t152 = json.loads(T152.read_text())['players']
    for label, v in t152.items():
        p = (v['offset'] - 3) // 8
        got = f'{w.initial(p)} {w.name(p)}'
        if got != label:
            errors.append(f'T152 {label}: id {p} resolves to {got}')
    got = f'{w.initial(BOSNICH)} {w.name(BOSNICH)}'
    if got != 'M Bosnich':
        errors.append(f'T150 Bosnich: id {BOSNICH} resolves to {got}')
    return {'t152_names': len(t152), 'bosnich_id': BOSNICH}, errors


# --- the run -------------------------------------------------------------------
def build(mutate=None):
    saves = corpus()
    if not saves:
        return None
    t54_sha = step(131)['restart']['saved_files']['SAVE1.1-0']
    t54_before_sha = json.loads((ROOT / 'runs/T54/league-one-game-save-r0001.json').read_text())['sha256']
    rec, errors, by_sha = {'schema': 'world-loader/1', 'saves': {}}, [], {}
    for path in saves:
        raw = bytearray(path.read_bytes())
        digest = sha(raw)
        lp = league_for(bytes(raw))
        league = world.League(bytearray(lp.read_bytes()))
        if mutate:
            mutate(raw, league, digest)
        w = world.World(bytes(raw), league)
        f = facts(w)
        if f['membership_mismatches'] or f['unnamed_members']:
            errors.append(f'{path.relative_to(CACHE)}: membership {f["membership_mismatches"][:5]}, '
                          f'unnamed {f["unnamed_members"]}')
        rec['saves'][str(path.relative_to(CACHE))] = dict(sha256=digest, league_sha256=sha(lp.read_bytes()), **f)
        by_sha[digest] = w
        if str(path.relative_to(CACHE)) == SHIPPED:
            rec['shipped'], e = shipped_anchors(w)
            errors += e
    if t54_sha in by_sha and t54_before_sha in by_sha:
        w = by_sha[t54_sha]
        rec['t54'], e = anchors(w, by_sha[t54_before_sha], w.league)
        rec['t54']['save_sha256'] = t54_sha
        errors += e
    else:
        rec['t54'] = 'skipped: the T54 saves are not in the cache'
    reset, e = reset_anchor(by_sha)
    errors += e
    return rec, errors, reset


def mutations():
    t54_sha = step(131)['restart']['saved_files']['SAVE1.1-0']

    def squad_word(raw, league, digest):            # a squad-list word moved to an unused id
        struct.pack_into('<H', raw, world.R28 + 62 * 9, 3920)

    def count_byte(raw, league, digest):            # Cole's count one lower on the T54 save
        if digest == t54_sha:
            raw[world.R27 + 15 * 216 + 5] -= 1

    def name_offset(raw, league, digest):           # one name-offset word shifted
        o = list(league.offsets)
        o[2591] += 1
        league.offsets = tuple(o)
    return [('squad-list word', squad_word), ('count byte', count_byte), ('name offset', name_offset)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--mutation', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    if not corpus() or not LEAGUE_DIR.exists():
        print('T156 skipped: no 96 saves under .cache (the original is private, rule 14); '
              'the loader verifies on an artifact-equipped checkout')
        return
    rec, errors, reset = build()
    if errors:
        raise SystemExit('T156 FAILED:\n  ' + '\n  '.join(errors))
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists; records are immutable (rule 13)')
        RECORD.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')
    if a.check:
        if not RECORD.exists():
            raise SystemExit('no record to check against')
        want = json.loads(RECORD.read_text())
        for key, v in want['saves'].items():
            if key not in rec['saves']:
                print(f'  {key}: not in this cache, skipped')
            elif rec['saves'][key] != v:
                raise SystemExit(f'T156 FAILED: {key} differs from the record')
        if isinstance(want.get('t54'), dict) and rec['t54'] != want['t54']:
            raise SystemExit('T156 FAILED: the T54 anchors differ from the record')
        print(f'T156 ok: {len(rec["saves"])} saves; membership exact; the T54 top-20, club sums '
              f'and human club reproduced; the reset table: {reset if isinstance(reset, str) else str(reset["clubs"]) + " clubs"}; T152/T150 names resolved')
    if a.mutation:
        for label, m in mutations():
            _, errs, _ = build(m)
            if not errs:
                raise SystemExit(f'mutation NOT refused: {label}')
            print(f'mutation refused ({label}): {errs[0]}')


if __name__ == '__main__':
    main()
