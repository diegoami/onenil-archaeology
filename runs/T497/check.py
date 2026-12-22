#!/usr/bin/env python3
"""T497: how the scorer of a goal is chosen (F492): the goal scheduler `0AB9:DD02`'s draw of a lineup slot from the table `DS:0CE0..0CFD` run as machine code (T334's harness) for every draw 1 ... 30,
both sides and a rejected player, against the rule (`model.py`); and the census of the goals by lineup slot and by position over the corpus saves, human club against computer clubs.

    python3 runs/T497/check.py --check       the listing (the digest of DD02, the cited instructions of the scorer's draw), the rule against the machine code, the census record's invariants
    python3 runs/T497/check.py --record      write scorer-r0001.json (append-only: refuses to overwrite)
    python3 runs/T497/check.py --census      write census-r0001.json from the private saves in .cache/saves (append-only; needs the cache)

Nothing of the executable is read: the bytes come from the committed listings and the data hex listing (rule 14); the census record holds counts only.
"""
import argparse
import hashlib
import importlib.util
import json
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


T334 = _load('t497_t334_check', ROOT / 'runs/T334/check.py')
MODEL = _load('t497_model', HERE / 'model.py')
RECORD = HERE / 'scorer-r0001.json'
CENSUS = HERE / 'census-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
TABLE_AT = 0x0CDF          # DS:0CDF: the table's byte 0 (the draw is 1 ... 30, so the bytes used are DS:0CE0 ... 0CFD)

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'DD02'): ('seg_0AB9_21.asm', '69cd75852770ab2b027da84af5ba678c9021fd8fca021609b522087d524edd73', 317),
}
CITED = [   # (file, address, the listing's text): the instructions DE32 ... DF18 of DD02 (the minute test, the draw, the player, the accept test, the counters, the record index)
    ('seg_0AB9_21.asm', 'DE32', 'mov ax, word ptr [bp - 0x1e]'),
    ('seg_0AB9_21.asm', 'DE35', 'imul di, word ptr [bp - 0x1c], 0xb'),
    ('seg_0AB9_21.asm', 'DE39', 'add di, ax'),
    ('seg_0AB9_21.asm', 'DE3B', 'mov al, byte ptr [bp + di - 0x26]'),
    ('seg_0AB9_21.asm', 'DE3E', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'DE40', 'cmp ax, word ptr [0xd0b2]'),
    ('seg_0AB9_21.asm', 'DE44', 'je 0xde49'),
    ('seg_0AB9_21.asm', 'DE46', 'jmp 0xdf18'),
    ('seg_0AB9_21.asm', 'DE49', 'mov di, word ptr [bp - 0x1c]'),
    ('seg_0AB9_21.asm', 'DE4C', 'cmp byte ptr [bp + di - 3], 0xf'),
    ('seg_0AB9_21.asm', 'DE50', 'jb 0xde55'),
    ('seg_0AB9_21.asm', 'DE52', 'jmp 0xdf18'),
    ('seg_0AB9_21.asm', 'DE55', 'push 0x1e'),
    ('seg_0AB9_21.asm', 'DE57', 'call far 232A:076D'),
    ('seg_0AB9_21.asm', 'DE5C', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'DE5E', 'mov al, byte ptr [di + 0xcdf]'),
    ('seg_0AB9_21.asm', 'DE62', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'DE64', 'mov word ptr [bp - 0x24], ax'),
    ('seg_0AB9_21.asm', 'DE67', 'mov ax, word ptr [bp - 0x24]'),
    ('seg_0AB9_21.asm', 'DE6A', 'shl ax, 1'),
    ('seg_0AB9_21.asm', 'DE6C', 'mov dx, ax'),
    ('seg_0AB9_21.asm', 'DE6E', 'cmp word ptr [bp - 0x1c], 1'),
    ('seg_0AB9_21.asm', 'DE72', 'mov al, 0'),
    ('seg_0AB9_21.asm', 'DE74', 'jne 0xde77'),
    ('seg_0AB9_21.asm', 'DE76', 'inc ax'),
    ('seg_0AB9_21.asm', 'DE77', 'cwde'),
    ('seg_0AB9_21.asm', 'DE78', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'DE7A', 'shl di, 1'),
    ('seg_0AB9_21.asm', 'DE7C', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_21.asm', 'DE81', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_21.asm', 'DE85', 'add di, ax'),
    ('seg_0AB9_21.asm', 'DE87', 'add di, dx'),
    ('seg_0AB9_21.asm', 'DE89', 'push word ptr es:[di - 0x40]'),
    ('seg_0AB9_21.asm', 'DE8D', 'call far 1B55:4F89'),
    ('seg_0AB9_21.asm', 'DE92', 'or al, al'),
    ('seg_0AB9_21.asm', 'DE94', 'jne 0xde55'),
    ('seg_0AB9_21.asm', 'DE96', 'mov di, word ptr [bp - 0x1c]'),
    ('seg_0AB9_21.asm', 'DE99', 'inc byte ptr [bp + di - 3]'),
    ('seg_0AB9_21.asm', 'DE9C', 'cmp word ptr [bp - 0x1c], 1'),
    ('seg_0AB9_21.asm', 'DEA0', 'mov al, 0'),
    ('seg_0AB9_21.asm', 'DEA2', 'jne 0xdea5'),
    ('seg_0AB9_21.asm', 'DEA4', 'inc ax'),
    ('seg_0AB9_21.asm', 'DEA5', 'cwde'),
    ('seg_0AB9_21.asm', 'DEA6', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'DEA8', 'shl di, 1'),
    ('seg_0AB9_21.asm', 'DEAA', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_21.asm', 'DEAF', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_21.asm', 'DEB3', 'add di, ax'),
    ('seg_0AB9_21.asm', 'DEB5', 'add di, 0xffc2'),
    ('seg_0AB9_21.asm', 'DEB9', 'mov word ptr [bp - 0x2c], di'),
    ('seg_0AB9_21.asm', 'DEBC', 'mov word ptr [bp - 0x2a], es'),
    ('seg_0AB9_21.asm', 'DEBF', 'mov ax, word ptr [bp - 0x24]'),
    ('seg_0AB9_21.asm', 'DEC2', 'shl ax, 1'),
    ('seg_0AB9_21.asm', 'DEC4', 'add di, ax'),
    ('seg_0AB9_21.asm', 'DEC6', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_21.asm', 'DECA', 'les di, ptr [bp - 0x2c]'),
    ('seg_0AB9_21.asm', 'DECD', 'push es'),
    ('seg_0AB9_21.asm', 'DECE', 'push di'),
    ('seg_0AB9_21.asm', 'DECF', 'call far 1B55:5C6E'),
    ('seg_0AB9_21.asm', 'DED4', 'mov dx, ax'),
    ('seg_0AB9_21.asm', 'DED6', 'cmp word ptr [bp - 0x1c], 1'),
    ('seg_0AB9_21.asm', 'DEDA', 'mov al, 0'),
    ('seg_0AB9_21.asm', 'DEDC', 'jne 0xdedf'),
    ('seg_0AB9_21.asm', 'DEDE', 'inc ax'),
    ('seg_0AB9_21.asm', 'DEDF', 'cwde'),
    ('seg_0AB9_21.asm', 'DEE0', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'DEE2', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_21.asm', 'DEE6', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'DEE8', 'add ax, dx'),
    ('seg_0AB9_21.asm', 'DEEA', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_21.asm', 'DEED', 'cmp word ptr [bp - 0x1c], 1'),
    ('seg_0AB9_21.asm', 'DEF1', 'mov al, 0'),
    ('seg_0AB9_21.asm', 'DEF3', 'jne 0xdef6'),
    ('seg_0AB9_21.asm', 'DEF5', 'inc ax'),
    ('seg_0AB9_21.asm', 'DEF6', 'push ax'),
    ('seg_0AB9_21.asm', 'DEF7', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_21.asm', 'DEFA', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'DEFC', 'push ax'),
    ('seg_0AB9_21.asm', 'DEFD', 'mov ax, word ptr [bp - 0x1e]'),
    ('seg_0AB9_21.asm', 'DF00', 'imul di, word ptr [bp - 0x1c], 0xb'),
    ('seg_0AB9_21.asm', 'DF04', 'add di, ax'),
    ('seg_0AB9_21.asm', 'DF06', 'mov al, byte ptr [bp + di - 0x26]'),
    ('seg_0AB9_21.asm', 'DF09', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'DF0B', 'push ax'),
    ('seg_0AB9_21.asm', 'DF0C', 'call 0x15083'),
    ('seg_0AB9_21.asm', 'DF0F', 'mov byte ptr [bp - 0x26], 1'),
    ('seg_0AB9_21.asm', 'DF13', 'mov word ptr [bp - 0x22], 2'),
    ('seg_0AB9_21.asm', 'DF18', 'mov ax, word ptr [bp - 0x1e]'),
]


def read_listing(name):
    return (CODE / name).read_text()


def routine_lines(text, address):
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if line.startswith('; ---- routine')]
    for k, i in enumerate(heads):
        if re.match(rf'; ---- routine \w+:{address}\b', lines[i]):
            end = heads[k + 1] if k + 1 < len(heads) else len(lines)
            return [line for line in lines[i + 1:end] if line.strip()]
    return None


def listing_problems(pins=None, cited=None, read=read_listing):
    problems = []
    for (seg, address), (name, sha, count) in (PINS if pins is None else pins).items():
        body = routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
        elif len(body) != count or hashlib.sha256('\n'.join(body).encode()).hexdigest() != sha:
            problems.append(f'{seg}:{address} in {name} changed')
    for name, address, text in (CITED if cited is None else cited):
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip() for line in read(name).splitlines() if line.startswith(address + '  ')]
        if found != [text]:
            problems.append(f'{name} {address}: {found} is not {text!r}')
    return problems


def table():
    """The scorer table DS:0CDF ... 0CFE from the data hex listing (the committed decoded layout)."""
    data = T334.ORACLE.T256.data_bytes(0, 0x10000)
    return bytes(data[TABLE_AT:TABLE_AT + 31])


def window(tab):
    return {0x0D56: 4, 0x0D57: 6, 0x0D00: 90, 0x0D01: 90, **{TABLE_AT + k: tab[k] for k in range(31)}}


def case(side, draws, rejects, tab):
    """A DD02 call in which `side` needs a goal at the clock's minute: the draws of the scorer are `draws`, `4F89` answers `rejects` (0 accepts, 1 refuses)."""
    regions = T334.state(window(tab), {0xD6E4: 2, 0xD6E6: 3, 0xD0B2: 20, 0xD0C4: 0})
    goals = T334.goals(1, 0) if side == 'home' else T334.goals(0, 1)
    rets = {'076D': [20, *draws], '4F89': list(rejects), '5C6E': [5]}
    return 'DD02', [], regions, bytes(0x400), T334.CLUBS, T334.BANK, rets, goals


def run(side, draws, rejects, tab):
    got = T334.machine(*case(side, draws, rejects, tab))
    calls = got['calls']
    players = [c[1] for c in calls if c[0] == '4F89']
    return {'players': players, 'record_asked': [list(c[1:]) for c in calls if c[0] == '5C6E'], 'goal_call': [list(c[1:]) for c in calls if c[0] == '5083'], 'balanced': got['balanced'],
            'error': got.get('error')}


def cases():
    out = []
    for side in ('home', 'away'):
        for draw in range(1, 31):
            out.append((side, [draw], [0]))
        for draw, again in ((1, 13), (13, 30), (30, 1), (14, 14)):
            out.append((side, [draw, again], [1, 0]))
        out.append((side, [5, 6, 7], [1, 1, 0]))
        out.append((side, [14, 30], [0, 0]))              # a second draw is not made once the player is accepted
    return out


def comparison_problems(model=MODEL):
    tab = table()
    problems = []
    for side, draws, rejects in cases():
        want = run(side, draws, rejects, tab)
        club = 3 if side == 'home' else 2          # the club of the side that scores: DS:D6E6 for the side the first target (D086) names, DS:D6E4 for the second
        got = model.rule(tab, club, draws, rejects)
        mine = [100 * club + slot for slot in got['slots']]
        if want['error'] or want['players'] != mine or not want['balanced'] or len(want['goal_call']) != 1 or want['goal_call'][0][:2] != got['goal_call']:
            problems.append(f'{side} {draws} {rejects}: the routine asks 4F89 for {want["players"]} and calls 5083 with {want["goal_call"]}; the rule says slots {got["slots"]}, players {mine}')
            if len(problems) >= 5:
                break
    return problems


def census_problems(record=None):
    record = json.loads(CENSUS.read_text()) if record is None else record
    problems = []
    for who in ('human', 'computer'):
        slots = record[who]['slot']
        if sorted(int(k) for k in slots) != list(range(2, 12)):
            problems.append(f'{who}: the slots are {sorted(slots)}')
        if sum(v[1] for v in slots.values()) != sum(v[1] for v in record[who]['first'].values()) + record[who]['goals_of_first_position_zero']:
            problems.append(f'{who}: the goals by slot and by first position differ')
    if record['human']['slot']['10'][0] != record['human']['saves']:
        problems.append('the human club has one player a slot in each save')
    return problems


def census_build():
    from collections import defaultdict
    saves, agg = 0, {w: {'slot': defaultdict(lambda: [0, 0]), 'cur': defaultdict(lambda: [0, 0]), 'first': defaultdict(lambda: [0, 0]), 'moved': defaultdict(lambda: [0, 0]), 'zero': 0} for w in ('human', 'computer')}
    human_saves = 0
    for path in sorted((ROOT / '.cache/saves').glob('*/SAVE1.1-0')):
        d = path.read_bytes()
        if len(d) != 194426 or d[144042] == 0:
            continue
        humans = {d[144577], d[144578]} - {0}
        saves += 1
        human_saves += 1
        for c in range(1, 177):
            who = 'human' if c in humans else 'computer'
            ids = struct.unpack_from('<20H', d, 90186 + 62 * (c - 1))
            for slot in range(2, 12):
                pid = ids[slot - 1]
                if not pid:
                    continue
                cur, first, goals = d[3 + 8 * pid + 6], d[3 + 8 * pid + 7], d[31371 + 15 * pid + 5]
                if first == 0:
                    agg[who]['zero'] += goals
                    continue
                for key, k in (('slot', slot), ('cur', cur), ('first', first), ('moved', int(cur != first))):
                    agg[who][key][k][0] += 1
                    agg[who][key][k][1] += goals
    out = {'task': 'T497', 'what': 'goals (byte +5 of the 15-byte record) of the outfield players (first position not 0) in the lineup slots 2 to 11 of the corpus saves after week 0: [players, goals] by slot, by current position (byte +6), by first position (byte +7) and by whether the two differ; the human club is the club DS:DCBA',
           'saves': saves}
    for who in agg:
        out[who] = {k: ({str(a): v for a, v in sorted(agg[who][k].items())} if k != 'zero' else agg[who][k]) for k in ('slot', 'cur', 'first', 'moved', 'zero')}
        out[who]['goals_of_first_position_zero'] = out[who].pop('zero')
        out[who]['saves'] = saves
    return out


def build_record():
    tab = table()
    out = []
    for side, draws, rejects in cases():
        r = run(side, draws, rejects, tab)
        club = 3 if side == 'home' else 2
        out.append({'side': side, 'draws': draws, 'rejects': rejects, 'club': club, 'slots': [p - 100 * club for p in r['players']], 'record_asked': r['record_asked'], 'goal_call': r['goal_call']})
    weights = {}
    for draw in range(1, 31):
        weights[tab[draw]] = weights.get(tab[draw], 0) + 1
    return {'task': 'T497', 'what': 'the slot DD02 draws for each draw 1 ... 30 of the scorer table (the real table, run as machine code from the listing bytes; the players are 100 club + slot), both sides and rejected players; the table as slot weights',
            'table_bytes_1_to_30': list(tab[1:31]), 'slot_weights': {str(k): v for k, v in sorted(weights.items())}, 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    return [] if record == want else ['the record differs from the routine\'s run']


def check():
    problems = listing_problems() + comparison_problems() + record_problems() + (census_problems() if CENSUS.exists() else ['no census record'])
    for p in problems[:30]:
        print('FAIL', p[:700])
    if problems:
        return 1
    print(f'T497 ok: DD02 pinned, {len(CITED)} instructions, {len(cases())} machine-code calls, slot weights {json.loads(RECORD.read_text())["slot_weights"]}, census of {json.loads(CENSUS.read_text())["saves"]} saves')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    ap.add_argument('--census', action='store_true')
    args = ap.parse_args()
    for flag, path, build in ((args.record, RECORD, build_record), (args.census, CENSUS, census_build)):
        if flag:
            if path.exists():
                print(f'{path.name} exists: records are never overwritten (rule 13)')
                return 1
            path.write_text(json.dumps(build(), separators=(',', ':')) + '\n')
            print('wrote', path.name)
            return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
