#!/usr/bin/env python3
"""T693 (F688): the computer's side loses its goalkeeper in a match, Watch off.

    python3 runs/T693/observe.py --run NAME ...      declared scenarios -> runs/T693/<name>-r0001.json
    python3 runs/T693/observe.py --search IMAGE ...  recorded weeks replayed as they are, every injury and sending off of either side listed (private output)

In a scenario the game's own injury routine 0AB9:6849 (or sending off, 0AB9:6589) is called for the computer side's keeper at the first foul of the week's match
(0AB9:69B8), as the foul routine calls it: a far call with the keeper's slot record, returning to 69B8. Declared changes to the computer club, the counts and the
keeper's slot are made just before it. Needs the private cache."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runs/T678'), str(ROOT / 'runtime/emul'), str(ROOT / 'runtime')]
import bench  # noqa: E402

IMAGE = ROOT / '.cache/oracle/T667/config-long-control-week08.1-0'        # its week's match is a league match
SLOT, SIZE_OF_SLOT = 0xCCEF, 0x19
FOUL, INJURY, SENDING = 0x69B8, 0x6849, 0x6589
# name: (the routine, what is declared)
SCENARIOS = {
    'injury-keeper-on-bench': (INJURY, {'bench': 'keeper'}),
    'injury-no-keeper': (INJURY, {'bench': 'none'}),
    'injury-keeper-on-bench-count-0': (INJURY, {'bench': 'keeper', 'D6E0': 0}),
    'injury-no-keeper-count-0': (INJURY, {'bench': 'none', 'D6E0': 0}),
    'injury-no-keeper-count-0-slot-spent': (INJURY, {'bench': 'none', 'D6E0': 0, 'D6DE': 1}),
    'sending-off-keeper-on-bench': (SENDING, {'bench': 'keeper'}),
    'sending-off-no-keeper': (SENDING, {'bench': 'none'}),
    'sending-off-no-keeper-count-0': (SENDING, {'bench': 'none', 'D6E0': 0}),
}


class Watch:
    def __init__(self, o):
        self.o, self.g, self.m = o, o.w.g, bench.Match(o)
        self.events, self.foul_seen, self.declared = [], 0, []

    def word(self, reg, plus):
        g = self.g
        return g.word_at(g.reg('ss') * 16 + ((g.reg(reg) + plus) & 0xFFFF))

    def club(self, side):
        return self.g.word_at(self.g.DS * 16 + 0xD6E4 + 2 * side)

    def human(self, club):
        return club in (self.g.rd(0xDCBA, 1), self.g.rd(0xDCBB, 1))

    def computer_side(self):
        return next((s for s in (0, 1) if not self.human(self.club(s))), None)

    def slot_player(self, offset):
        return self.g.word_at(self.g.DS * 16 + offset + 0xE)

    def eleven(self, side):
        first = self.g.rd(0x0D56 + side, 1)
        return [self.m.player(self.slot_player(SLOT + SIZE_OF_SLOT * (first + n))) for n in range(1, 12)]

    def state(self, side):
        club = self.club(side)
        return {'counts': self.m.counts(), 'eleven': self.eleven(side),
                'bench': [self.m.player(self.m.place(club, p)) if self.m.place(club, p) else None for p in range(12, 21)]}

    def say(self, kind, **facts):
        self.events.append({'kind': kind, 'draws': self.o.w.draws, 'minute': self.g.rd(0xD0AE), **facts})

    def declare(self, side, what):
        g, m, club = self.g, self.m, self.club(side)
        keepers = lambda places: [(p, m.place(club, p)) for p in places if m.place(club, p) and m.player(m.place(club, p))['natural'] == 0]
        on_pitch = {p['id'] for p in self.eleven(side)}
        spare = [(p, i) for p, i in keepers(range(1, 21)) if i not in on_pitch]
        fit = lambda pid, value: (self.declared.append(['fit', pid, m.player(pid)['fit'], value]), g.put(g.far(0xD7BE) + 15 * pid + 8, bytes([value])))
        if what.get('bench') == 'none':
            for _, pid in spare:
                fit(pid, 0)
        if what.get('bench') == 'keeper':
            if not spare:
                raise SystemExit('the computer club has no second keeper')
            place, pid = spare[0]
            if not 12 <= place <= 14:
                at = lambda p: m.club_address(club) + 2 * (p - 1)
                a, b = g.mem(at(12), 2), g.mem(at(place), 2)
                g.put(at(12), bytes(b)), g.put(at(place), bytes(a))
                self.declared.append(['swap places', 12, place])
            if not m.player(pid)['fit']:
                fit(pid, 20)
        for name, base in (('D6E0', 0xD6E0), ('D6DE', 0xD6DE)):
            if name in what:
                self.declared.append([name, side, g.rd(base + side, 1), what[name]])
                g.put(g.DS * 16 + base + side, bytes([what[name]]))

    def hooks(self, scenario):
        g = self.g

        def foul(g):
            side = self.computer_side()
            if not scenario or self.foul_seen or side is None:
                return
            self.foul_seen = 1
            routine, what = SCENARIOS[scenario]
            first = g.rd(0x0D56 + side, 1)
            keeper = next((SLOT + SIZE_OF_SLOT * (first + n) for n in range(1, 12) if self.m.player(self.slot_player(SLOT + SIZE_OF_SLOT * (first + n)))['position'] == 0), None)
            if keeper is None:
                self.say('no keeper on the pitch at the first foul')
                return
            self.declare(side, what)
            self.say('declared', side=side, club=self.club(side), routine=f'0AB9:{routine:04X}', keeper=self.slot_player(keeper), declared=self.declared, before=self.state(side))
            sp = (g.reg('sp') - 8) & 0xFFFF
            words = (FOUL, g.reg('cs'), keeper, g.DS)
            g.put(g.reg('ss') * 16 + sp, b''.join(w.to_bytes(2, 'little') for w in words))
            g.set_reg('sp', sp)
            g.set_reg('ip', routine)
            self.returning = side

        def back(g):
            if getattr(self, 'returning', None) is not None:
                self.say('returned', after=self.state(self.returning))
                self.returning = None

        def leaves(name):
            def fn(g):
                offset = self.word('sp', 4)
                pid = self.slot_player(offset)
                self.say(name, player=self.m.player(pid), club=self.g.mem(g.far(0xD7BA) + 8 * pid, 1)[0])
            return fn

        def asked(g):
            flag, side, slot = (self.word('sp', 2 * i) & 0xFF for i in (1, 2, 3))
            self.say('asked', side=side, forced=flag, slot=slot, player=self.m.player(self.slot_player(SLOT + SIZE_OF_SLOT * slot)), counts=self.m.counts(),
                     computer=not self.human(self.club(side)))

        def charged(g):
            side = self.word('bp', 8) & 0xFF
            self.say('charged', side=side, player=self.m.player(g.reg('ax')), counts=self.m.counts(), computer=not self.human(self.club(side)))

        g.code_hook('0AB9:69B8', lambda g: (back(g), foul(g)))
        g.code_hook('0AB9:6849', leaves('injury'))
        g.code_hook('0AB9:6589', leaves('sending off'))
        g.code_hook('0AB9:A94B', asked)
        g.code_hook('0AB9:B018', charged)


def play(image, scenario):
    o = bench.build(image)
    watch = Watch(o)
    watch.hooks(scenario)
    out = {'scenario': scenario, 'from': Path(image).name, 'start_image_sha256': hashlib.sha256(Path(image).read_bytes()).hexdigest(), 'team_policy': bench.POLICY}
    try:
        _, info = o.week()
        out.update(draws=info['draws'], image_sha256=info['image_sha256'], finished=True)
    except Exception as error:  # noqa: BLE001
        out.update(finished=False, error=f'{type(error).__name__}: {str(error)[:300]}', last_row=o.w.g.screen().text().rstrip().splitlines()[-1].strip()[:80])
    side = watch.computer_side()
    out['at_end'] = watch.m.counts() if side is None else {'counts': watch.m.counts(), 'side': side}
    out['events'] = watch.events
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', nargs='+', choices=list(SCENARIOS))
    ap.add_argument('--search', nargs='+')
    a = ap.parse_args()
    for name in a.run or []:
        path = HERE / f'{name}-r0001.json'
        if path.exists():
            continue
        out = play(IMAGE, name)
        with open(path, 'x') as f:
            f.write(json.dumps(out, separators=(',', ':')) + '\n')
        print(name, out.get('draws'), out['finished'], out.get('error'), len(out['events']), flush=True)
    for image in a.search or []:
        out = play(image, None)
        private = ROOT / '.cache/oracle/T693'
        private.mkdir(parents=True, exist_ok=True)
        (private / f'search-{out["start_image_sha256"][:12]}.json').write_text(json.dumps(out))
        keepers = [e for e in out['events'] if e['kind'] in ('injury', 'sending off') and e['player']['natural'] == 0]
        print('search', Path(image).name, out['finished'], len([e for e in out['events'] if e['kind'] in ('injury', 'sending off')]), 'keepers', len(keepers), flush=True)


if __name__ == '__main__':
    main()
