#!/usr/bin/env python3
"""T641: the claims of F636 against the records, and the cited instructions against the committed listings. No original file is read.

    python3 runs/T641/check.py --check

Each claim takes its rule as parameters; tests/static/test_match_stops.py gives each a wrong rule and expects a refusal.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LISTINGS = ROOT / 'static/1-0-exe/code'
# club record words of the human club (130) in [DS:D7C2]: place k is at PLACE1 + 2 (k - 1)
PLACE1 = 62 * 129
TACTICS = PLACE1 + 57

PINS = {
    'seg_0AB9_11.asm': ['6BB7  80 3E 8A DE 01  cmp byte ptr [0xde8a], 1', '6BBE  80 7E FB 00     cmp byte ptr [bp - 5], 0', '6BC4  6A 01           push 1', '6B0E  C6 06 8A DE 01  mov byte ptr [0xde8a], 1'],
    'seg_0AB9_13.asm': ['7E43  80 3E CB D1 00  cmp byte ptr [0xd1cb], 0', '7E4A  6A 00           push 0'],
    'seg_0AB9_21.asm': ['E1C8  9A 86 19 C9 26  call far 26C9:1986', 'E1CD  3C 50           cmp al, 0x50', 'E1D6  3C 20           cmp al, 0x20', 'E1DF  3C 02           cmp al, 2', 'E1E3  6A 01           push 1'],
    'seg_24BC_02.asm': ['0C48  A3 88 DE        mov word ptr [0xde88], ax', '0C53  A3 8A DE        mov word ptr [0xde8a], ax'],
}


def records():
    return {p.stem.rsplit('-r', 1)[0]: json.loads(p.read_text()) for p in sorted(HERE.glob('*-r[0-9][0-9][0-9][0-9].json'))}


def save_rows(v):
    return v['at_return']['save']


def club(v):
    """The changed bytes of the human club's record: {offset: (before, after)}."""
    return {o: (a, b) for block, o, a, b in save_rows(v) if block == '[DS:D7C2]'}


def rotation(v, src, dst):
    """The record words of places src .. dst move as `the player at src goes to dst, the others up one`, judged on the low bytes (the players here differ only in them)."""
    c = club(v)
    words = [PLACE1 + 2 * (k - 1) for k in range(src, dst + 1)]
    if any(w not in c for w in words):
        return False
    before, after = [c[w][0] for w in words], [c[w][1] for w in words]
    return after == before[1:] + before[:1]


def pins(table=PINS):
    problems = []
    for name, lines in table.items():
        text = (LISTINGS / name).read_text()
        problems += [f'{name}: no line {line!r}' for line in lines if line not in text]
    return problems


def notice_keys(recs, declines=(None, 'Escape')):
    """The offered notice: these first keys open no screen and change no save byte; every other opens the team screen."""
    problems = []
    for name, v in recs['offer']['variants'].items():
        first = v['keys'][0]
        opened = bool(v['waits'])
        if first in declines and (opened or save_rows(v)):
            problems.append(f'offer {name}: the key {first} opened the screen or changed the save')
        if first not in declines and not opened:
            problems.append(f'offer {name}: the key {first} opened no screen')
    return problems


def forced_opens(recs, opens=True):
    """The forced notice opens the team screen whatever the key."""
    return [f'forced {n}: the screen opened is {bool(v["waits"])}' for n, v in recs['forced']['variants'].items() if bool(v['waits']) != opens]


def stops_cost_no_draw(recs, cost=0):
    """From the stop to the routine's return no draw is made, whatever the answer."""
    problems = []
    for group in ('offer', 'forced', 'interval', 'fulltime', 'healed', 'hurt'):
        for name, v in recs[group]['variants'].items():
            if v.get('at_return') is None:
                problems.append(f'{group} {name}: no return')
            elif v['at_return']['draws'] != cost:
                problems.append(f'{group} {name}: {v["at_return"]["draws"]} draws, not {cost}')
    return problems


def later_draws(recs, same_without_substitution=True):
    """After the return the draws are the no-key ones, unless a substitution was made."""
    problems = []
    for group, base in (('offer', 'none'), ('forced', 'forced-none'), ('interval', 'play'), ('fulltime', 'n'), ('healed', 'none')):
        want = recs[group]['variants'][base]['after']['sequence_sha256']
        for name, v in recs[group]['variants'].items():
            substituted = any(block == '[DS:D7BE]' for block, *_ in save_rows(v))
            if not substituted and (v['after']['sequence_sha256'] == want) != same_without_substitution:
                problems.append(f'{group} {name}: the later draws')
    return problems


def substitution(recs, places=(10, 13), count_step=-1):
    """A substitution swaps the two places' words in the club record; at the notice it takes one from the side's count and closes the offers."""
    problems = []
    for group, name in (('offer', 'sub'), ('forced', 'forced-sub'), ('interval', 'sub')):
        v = recs[group]['variants'][name]
        c = club(v)
        a, b = (PLACE1 + 2 * (p - 1) for p in places)
        if a not in c or b not in c:
            problems.append(f'{group} {name}: places {places} did not both change')
            continue
        if not any(block == '[DS:D7BE]' for block, *_ in save_rows(v)):
            problems.append(f'{group} {name}: no player row changed')
    for group, name in (('offer', 'sub'), ('forced', 'forced-sub')):
        named = {addr: (x, y) for addr, x, y in recs[group]['variants'][name]['at_return']['ds']['named']}
        if 0xD6E0 not in named or named[0xD6E0][1] - named[0xD6E0][0] != count_step or named.get(0xD6E2, (0, 1))[1] != 0:
            problems.append(f'{group} {name}: the count or the offers flag')
    return problems


def refused_changes_nothing_more(recs, extra=0):
    """A refused or abandoned swap leaves the save as leaving the screen does."""
    base = save_rows(recs['offer']['variants']['leave'])
    problems = [f'offer {n}: not as leave' for n in ('sub-refused', 'sub-abandoned', 'squad-look', 'tactics-look') if len(save_rows(recs['offer']['variants'][n])) != len(base) + extra]
    if save_rows(recs['offer']['variants']['sub-twice']) != save_rows(recs['offer']['variants']['sub']):
        problems.append('offer sub-twice: the refused second swap changed something')
    return problems


def resort(recs, to=11):
    """The team screen moves an eleven player whose row byte +8 is 0 to place `to`; with nobody so, no club word changes."""
    problems = []
    for name, v in recs['hurt']['variants'].items():
        if not rotation(v, 6, to):
            problems.append(f'hurt {name}: place 6 did not go to {to}')
    if any(row[2] == 0 for row in recs['healed']['hit']['eleven'] if row[0] != 6) or recs['healed']['hit']['eleven'][5][2] != 0:
        problems.append('healed: the player out was not the one at place 6')
    for name, v in recs['healed']['variants'].items():
        if save_rows(v):
            problems.append(f'healed {name}: the save changed')
    if not rotation(recs['offer']['variants']['leave'], 6, to):
        problems.append(f'offer leave: place 6 did not go to {to}')
    for name in ('play', 'escape'):
        if save_rows(recs['interval']['variants'][name]):
            problems.append(f'interval {name}: the save changed')
    return problems


def tactics(recs, offset=TACTICS):
    """Changing the first tactic writes one byte of the club record."""
    problems = []
    for group, base in (('offer', 'leave'), ('interval', 'play')):
        extra = [r for r in save_rows(recs[group]['variants']['tactics-change']) if r not in save_rows(recs[group]['variants'][base])]
        if len(extra) != 1 or extra[0][:2] != ['[DS:D7C2]', offset]:
            problems.append(f'{group}: the tactics byte is {extra}')
    return problems


def full_time(recs, squad_bytes=(('[DS:D7BA]', 6),)):
    """No result-screen key changes the save, but looking at the squad sets the sort sentinel (F163)."""
    problems = []
    for name, v in recs['fulltime']['variants'].items():
        want = list(squad_bytes) if name == 'return-squad' else []
        got = [(r[0], r[1]) for r in save_rows(v)]
        if got != want:
            problems.append(f'fulltime {name}: {got}')
    return problems


def kick_order(recs, orders=None, first=2, out_of=10):
    """The order picked for the keys given, and the human side's kickers are that string read from index 1."""
    orders = orders or {'list': list(range(1, 11)), 'second-first': [2, 1] + list(range(3, 11)), 'undo': list(range(2, 11)) + [1]}
    problems = []
    variants = recs['shoot']['variants']
    for name, want in orders.items():
        v = variants[name]
        order = v['order']
        if order['slots'] != want or order['length'] != out_of or order['side'] != 1:
            problems.append(f'shoot {name}: the order {order}')
        kicked = [slot for side, index, slot, draws in v['kicks'] if side == order['side']]
        if kicked[:first + 3] != want[:first + 3]:
            problems.append(f'shoot {name}: the kickers {kicked[:5]}')
    if len({v['kicks'][0][3] for v in variants.values()}) != 1 or variants['list']['kicks'][0][3] != recs['shoot']['hit']['draws']:
        problems.append('shoot: a draw was made while choosing')
    return problems


def watched_interval(recs, same_writes=True):
    """In a watched match the interval's answers change the save as they do with Watch off, cost no draw, and the next 300 draws do not depend on the answer."""
    problems = []
    watched, off = recs['winterval'], recs['interval']
    if watched['hit']['watch'] != 1 or off['hit']['watch'] != 0:
        problems.append('winterval: not the watched and the unwatched run')
    base = watched['variants']['play']['after']['sequence_sha256']
    for name, v in watched['variants'].items():
        if (save_rows(v) == save_rows(off['variants'][name])) != same_writes:
            problems.append(f'winterval {name}: the save changes against Watch off')
        if v['at_return']['draws'] or v['after']['sequence_sha256'] != base:
            problems.append(f'winterval {name}: the draws')
    return problems


def all_problems():
    recs = records()
    return pins() + notice_keys(recs) + forced_opens(recs) + stops_cost_no_draw(recs) + later_draws(recs) + substitution(recs) + refused_changes_nothing_more(recs) + resort(recs) + tactics(recs) + full_time(recs) + kick_order(recs) + watched_interval(recs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.parse_args()
    problems = all_problems()
    for p in problems:
        print('FAIL', p)
    if not problems:
        print('T641 ok:', len(records()), 'records')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
