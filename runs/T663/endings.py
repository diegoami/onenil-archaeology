#!/usr/bin/env python3
"""T663: the other endings of the transfer market, from the shipped save with Watch off (T658's harness), each followed by a week.

    python3 runs/T663/endings.py --run [--only a,b]     one forked process per scenario; private output in .cache/oracle/T663 (screens included, private); takes the capture lock

The control week is T658's (the same start image): .cache/oracle/T658/control-01.1-0.
"""
import argparse
import fcntl
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'T658'))
import harness as h  # noqa: E402
import guest  # noqa: E402  (on the path once the harness is imported)

guest.SCAN.setdefault('s', 0x1F)

OUT = h.ROOT / '.cache/oracle/T663'
CONTROL = h.OUT / 'control-01.1-0'
MARKET = 5
BID = ['Return', 'Return']          # open the market (the bar on the first listed player), open the bid
SCENARIOS = {}                      # name: {'row', 'keys', optional 'change': a declared change, 'week': True}


def add(name, keys, row=MARKET, change=None, week=True):
    SCENARIOS[name] = {'row': row, 'keys': keys, 'change': change, 'week': week}


def watch_contract(o):
    """What 0AB9:BEA4 compares at each offer: the longs at BF93 (offer in DX:AX, demand in BX:CX), the screen's locals in C0A3's frame, the chairman's cost at C01E."""
    offers = []

    def local(g, offset, size):
        parent = g.word_at(g.reg('ss') * 16 + g.reg('bp') + 4)
        return int.from_bytes(g.mem(g.reg('ss') * 16 + parent + offset, size), 'little')

    def compare(g):
        offers.append({'offer': g.reg('dx') << 16 | g.reg('ax'), 'demand': g.reg('bx') << 16 | g.reg('cx'),
                       'length': local(g, -0x0E, 1), 'offered_code': local(g, -0x0F, 1), 'demanded_code': local(g, -0x14, 1),
                       'clause': local(g, -2, 1), 'fee': local(g, -8, 4), 'demanded_fee': local(g, -0x0C, 4),
                       'round': local(g, -0x10, 1), 'rounds': local(g, -0x11, 1)})

    def chairman(g):
        offers[-1]['chairman_cost'] = g.reg('dx') << 16 | g.reg('ax')

    def answer(g):
        offers[-1]['chairman_refuses'] = g.reg('ax') & 0xFF

    o.w.g.code_hook('0AB9:BF93', compare)
    o.w.g.code_hook('0AB9:C01E', chairman)
    o.w.g.code_hook('0AB9:C023', answer)
    return offers


def scenario(o, name):
    spec = SCENARIOS[name]
    changed = CHANGES[spec['change']](o) if spec['change'] else None
    start = o.image()
    if spec['change'] and spec['week']:      # the control of a changed state: the same change, no visit
        control = OUT / f'control-{spec["change"]}-{name}.1-0'
        pid = os.fork()
        if not pid:
            try:
                img, info = o.week()
                control.write_bytes(img)
                (OUT / (control.name + '.json')).write_text(json.dumps({'draws': info['draws']}))
            finally:
                os._exit(0)
        os.waitpid(pid, 0)
    out = {'scenario': name, 'row': spec['row'], 'keys': spec['keys'], 'declared': spec['change'], 'declared_bytes': changed, 'steps': []}
    offers = watch_contract(o)
    if spec['row']:
        h.to_row(o, spec['row'])
    for key in spec['keys']:
        before = o.image()
        step = h.press(o, key)
        step['changed_bytes'] = len(h.diff(before, o.image()))
        step['private_text'] = o.w.g.screen().text()
        out['steps'].append(step)
    out['offers'] = offers
    out['on_main_menu'] = 'PLAY NEXT GAME' in o.w.g.screen().text()
    out['changes'] = h.diff(start, o.image())
    if spec['week'] and out['on_main_menu']:
        try:
            img, info = o.week()
            against = control if spec['change'] else CONTROL
            out['week'] = {'draws': info['draws'], 'image_sha256': info['image_sha256'], 'changes_from_control': h.diff(against.read_bytes(), img)}
            if spec['change']:
                out['week']['control_draws'] = json.loads((OUT / (against.name + '.json')).read_text())['draws']
            (OUT / f'{name}-week.1-0').write_bytes(img)
        except Exception as error:
            out['week_error'] = f'{type(error).__name__}: {str(error)[:200]}'
    (OUT / f'{name}.json').write_text(json.dumps(out))
    print(name, 'done', len(out['changes']), out.get('week', {}).get('draws'), out['on_main_menu'], out.get('week_error'), flush=True)


CHANGES = {}
CLUBS, GAME = '[DS:D7C2]', '[DS:D7D2]'
HUMAN, COVENTRY = 129, 105        # 0-based 62-byte club records
OWN_LIST = 0x58                   # the first manager's own twenty words, D7D2 + 0x28 * 1 + 0x30 (1B55:5CFB, 5DC7)


def change(o, block, offset, raw):
    o.g.put(o._addr(block) + offset, raw)


def words(o, block, offset):
    raw = bytes(o.g.mem(o._addr(block) + offset, 40))
    return [raw[i] | raw[i + 1] << 8 for i in range(0, 40, 2)]


def declared(function):
    """A change to the start state, reported as the bytes it alters."""
    def run(o):
        before = o.image()
        function(o)
        return h.diff(before, o.image())
    CHANGES[function.__name__.replace('_', '-')] = run
    return function


@declared
def coventry_17(o):
    """J Gould's club's squad count +0x32: 18 (its minimum, DS:A262[1]) to 17."""
    if o.g.mem(o._addr(CLUBS) + COVENTRY * 62 + 0x32, 1)[0] != 18:
        raise ValueError('not the club record expected')
    change(o, CLUBS, COVENTRY * 62 + 0x32, bytes([17]))


def fill(o, own, club=False):
    """Copies of the human club's own players' words into free slots: `own` of the manager's own twenty, and every free slot of the club's if `club`."""
    squad = [w for w in words(o, CLUBS, HUMAN * 62) if w]
    for block, offset, wanted in ([(CLUBS, HUMAN * 62, 20)] if club else []) + [(GAME, OWN_LIST, own)]:
        have, n = words(o, block, offset), 0
        for i, word in enumerate(have):
            if word == 0 and n < wanted:
                change(o, block, offset + 2 * i, squad[n % len(squad)].to_bytes(2, 'little'))
                n += 1


@declared
def players_29(o):
    fill(o, 11)


@declared
def players_30(o):
    fill(o, 12)


@declared
def no_slot(o):
    fill(o, 20, club=True)


# 1. refused bids. The default offer is 370,000 (J Gould); End takes 100,000 off, Home adds 100,000, PgUp 10,000.
add('bid-low', BID + ['End', 'End', 'Return', 'space', 'Escape', 'Escape', 'Escape'])
add('bid-low-then-higher', BID + ['End', 'End', 'Return', 'space', 'Home', 'Home', 'Return'] + ['Return'] * 6 + ['space', 'Escape', 'Escape'])
# 2. money: funds 452,000, overdraft 2,920,000
add('bid-over-funds', BID + ['Home'] * 6 + ['Return'] + ['Return'] * 6 + ['space', 'Escape', 'Escape'])
add('bid-over-overdraft', BID + ['Home'] * 31 + ['Return', 'space', 'Escape', 'Escape'])
# the chairman's limit: funds 452,000 + his overdraft 2,920,000 + 20,000 = 3,392,000, one step over it
add('bid-at-limit', BID + ['Home'] * 30 + ['PgUp'] * 2 + ['Up'] * 2 + ['Return'], week=False)
add('bid-over-limit', BID + ['Home'] * 30 + ['PgUp'] * 2 + ['Up'] * 3 + ['Return'], week=False)

# the club unwilling to sell (01EF:06A2): a declared change, no club of the shipped save is below its minimum
add('bid-unwilling', ['Return', 'Return', 'space', 'Escape'], change='coventry-17')
# a full squad: 29 counted players (one below the chairman's limit of 30), 30 (1B55:5DC7), and no free slot (1B55:5CFB)
add('squad-29', BID + ['Return'] * 7 + ['space', 'Escape', 'Escape'], change='players-29')
add('squad-30', ['Return', 'Return', 'space', 'Escape'], change='players-30')
add('squad-no-slot', ['Return', 'Return', 'space', 'Escape'], change='no-slot')
# 3. contract terms. After the offer the screen is on Length; Return steps to Wage, internationals, Signing on fee, OFFER CONTRACT; Esc steps back and leaves from Length.
WAGE = BID + ['Return', 'Return']          # make the offer (370,000), step to Wage
TO_OFFER = ['Return'] * 3
LEAVE = ['Escape'] * 6
add('wage-660', WAGE + ['Down'] * 4 + TO_OFFER + ['Return', 'space', 'space', 'Escape', 'Escape'])
add('wage-640', WAGE + ['Down'] * 5 + TO_OFFER + ['Return', 'space'] + LEAVE)
add('wage-more', WAGE + ['Up'] * 30 + TO_OFFER + ['Return', 'space', 'space', 'Escape', 'Escape'])
# five rounds allowed here (random(3) + 2); after a refusal the screen is back on Length, so the next offer takes five Returns
add('wage-gives-up', WAGE + ['Down'] * 15 + TO_OFFER + ['Return', 'space'] + (['Return'] * 5 + ['space']) * 4 + ['Escape'] * 2)
# a bid of 3,270,000, then a signing on fee of 87,000 (Home adds 1,000 there): 3,270,000 + 87,000 + 740 x 58 is over the chairman's limit
add('contract-over-overdraft', BID + ['Home'] * 29 + ['Return'] * 4 + ['Home'] * 50 + ['Return', 'Return', 'space'] + LEAVE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--only')
    a = ap.parse_args()
    lock = open(h.ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    OUT.mkdir(parents=True, exist_ok=True)
    o = h.build(h.SAVE)
    if h.sha(o.image()) != h.sha((h.OUT / 'start.1-0').read_bytes()):
        sys.exit('not the start image of the stadium run')
    names = a.only.split(',') if a.only else list(SCENARIOS)
    children, failed = {}, []
    while names or children:
        while names and len(children) < 4:
            name = names.pop(0)
            pid = os.fork()
            if not pid:
                scenario(o, name)
                sys.stdout.flush()
                os._exit(0)
            children[pid] = name
        pid, status = os.wait()
        name = children.pop(pid)
        if status:
            failed.append(name)
    print('failed', failed)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
