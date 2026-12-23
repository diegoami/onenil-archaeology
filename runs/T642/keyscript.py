#!/usr/bin/env python3
"""T642 (F637): a declared key script for a watched match.

A script is a JSON list of entries `{"at": point, "key": name}`. A point is something the guest itself reaches:

    {"poll": n}                  the n-th poll of the match loop's key step, `0AB9:7916` in `78B7` (F634: the one place a key is read in play), counted from the week's start
    {"after_goal": n}            the first such poll after the n-th entry of the goal routine `0AB9:5083`
    {"minute": m}                the first such poll with `DS:D0AE` (minutes left of 90) at most 90 - m
    {"screen": "team", "n": k}   the k-th wait for a key (`24BC:0C17` with an empty queue) on the team screen `0AB9:D5D6` after the first poll (the pre-match screen is not counted)
    {"screen": "order", "n": k}  the k-th such wait in `0AB9:7EF0` (the shoot-out's squad and order screens)
    {"notice": n}                the n-th timed notice of `0AB9:6A7A` (its delay `24BC:19A6`, returning to `6AFE`): a key counts only inside it

No point uses the wall clock or a screen's text. The key is put into the program's own queue (`DS:DE8E` count, `DE90` words), as `runs/T639/observe.py` does. Each key's row also holds the human club's squad words and tactics byte before and after. A key the loop's poll is given is taken or left there: `taken` says whether the
queue was empty when the key step returned. Every entry must be reached, in any order; `finish()` raises `Unreached` naming the ones that were not. With no entry the hooks read and count and write nothing.
"""

# the program's codes as `78B7` and the screens see them (F634 section 2; 'R' is given as the letter the handler upper-cases)
CODES = {'Esc': 1, 'Return': 2, 'Up': 5, 'Down': 6, 'Left': 7, 'Right': 8, 'Home': 9, 'space': 0x20, 'R': 0x72, 't': 0x74, 'c': 0x63, 'F9': 0xD1}
QUEUE_COUNT, QUEUE = 0xDE8E, 0xDE90
ROUTINES = {'team': ('0AB9:D5D6', '0AB9:D901'), 'order': ('0AB9:7EF0', '0AB9:8253')}     # entry and the routine's last instruction
POINT_KINDS = ('poll', 'after_goal', 'minute', 'screen', 'notice')


class Unreached(Exception):
    pass


def check_script(script):
    for n, entry in enumerate(script):
        at, key = entry.get('at'), entry.get('key')
        kinds = [k for k in POINT_KINDS if isinstance(at, dict) and k in at]
        if len(kinds) != 1 or key not in CODES:
            raise ValueError(f'script entry {n}: one of {POINT_KINDS} in "at" and a "key" of {sorted(CODES)}, not {entry}')
        if kinds == ['screen'] and (at['screen'] not in ROUTINES or not isinstance(at.get('n'), int) or at['n'] < 1):
            raise ValueError(f'script entry {n}: "screen" is one of {sorted(ROUTINES)} with "n" from 1')
    return script


class KeyScript:
    def __init__(self, script):
        self.script = check_script(script)
        # one dict, carried over a snapshot as a one-item list (runs/T478/snapshot.py)
        self.box = [{'given': {}, 'poll': 0, 'tick': 0, 'player': 0, 'goals': 0, 'notices': 0, 'waits': {k: 0 for k in ROUTINES}, 'inside': {k: 0 for k in ROUTINES}, 'open': [], 'views': []}]
        self.draws = lambda: 0

    @property
    def s(self):
        return self.box[0]

    # -- the guest --------------------------------------------------------------------------------
    def _queued(self, g):
        return g.word_at(g.DS * 16 + QUEUE_COUNT)

    def _view(self, g):
        return g.mem(g.far(0xD0C0), 1)[0]

    def _club(self, g):
        """The human club's twenty squad words and its tactics byte (+39h of its 62-byte record)."""
        club = g.rd(0xDCBA, 1)
        record = g.far(0xD7C2) + 62 * (club - 1)
        return {'squad': [g.word_at(record + 2 * k) for k in range(20)], 'tactics': g.mem(record + 0x39, 1)[0]}

    def _note_view(self, g):
        view = self._view(g)
        if not self.s['views'] or self.s['views'][-1][1] != view:
            self.s['views'].append([self.draws(), view])

    def _give(self, g, index, where):
        entry = self.script[index]
        row = {'entry': index, 'at': entry['at'], 'key': entry['key'], 'where': where, 'poll': self.s['poll'], 'tick': self.s['tick'], 'player': self.s['player'],
               'minutes_left': g.rd(0xD0AE), 'seconds_counter': g.rd(0xD0B0), 'draws_before': self.draws(), 'view_before': self._view(g), 'D6E2_before': g.rd(0xD6E2, 1),
               **{f'{k}_before': v for k, v in self._club(g).items()}}
        g.put(g.DS * 16 + QUEUE_COUNT, (1).to_bytes(2, 'little'))
        g.put(g.DS * 16 + QUEUE, CODES[entry['key']].to_bytes(2, 'little'))
        self.s['given'][str(index)] = row
        self.s['open'].append(index)

    def _due(self, test):
        for index, entry in enumerate(self.script):
            if str(index) not in self.s['given'] and test(entry['at']):
                return index
        return None

    def _close(self, g):
        """Fill what a given key did, once the step or the wait that could read it is over."""
        for index in self.s['open']:
            self.s['given'][str(index)].update(taken=self._queued(g) == 0, draws_after=self.draws(), view_after=self._view(g), D6E2_after=g.rd(0xD6E2, 1), **{f'{k}_after': v for k, v in self._club(g).items()})
        self.s['open'] = []

    def on_tick(self, g):
        self.s['tick'] += 1
        self.s['player'] = 0

    def on_poll(self, g):                                   # at 0AB9:7916, before the call of 0C58
        self.s['poll'] += 1
        self.s['player'] += 1
        self._note_view(g)
        if self._queued(g):
            return                                          # one key at a time: a point due now is given at the next poll
        minutes_left = g.rd(0xD0AE)
        index = self._due(lambda at: at.get('poll', -1) == self.s['poll'] or ('poll' in at and at['poll'] < self.s['poll'])
                          or ('after_goal' in at and self.s['goals'] >= at['after_goal']) or ('minute' in at and minutes_left <= 90 - at['minute']))
        if index is not None:
            self._give(g, index, 'poll')

    def on_step_return(self, g):                            # 0AB9:79EC: 78B7 returns
        self._close(g)
        self._note_view(g)

    def on_goal(self, g):
        self.s['goals'] += 1

    def on_wait(self, g):                                   # entry of readkey 24BC:0C17
        if not self.s['poll']:
            return                                          # before the match's first poll: the pre-match team screen is not a screen of play
        for name in ('order', 'team'):
            if self.s['inside'][name]:
                if self._queued(g):
                    return
                self._close(g)
                self.s['waits'][name] += 1
                index = self._due(lambda at: at.get('screen') == name and at['n'] == self.s['waits'][name])
                if index is not None:
                    self._give(g, index, name)
                return

    def on_notice(self, g):                                 # entry of the delay 24BC:19A6
        if g.image_address(g.stack_word(2), g.stack_word(0)) != '0AB9:6AFE':
            return
        self._close(g)
        self.s['notices'] += 1
        index = self._due(lambda at: at.get('notice') == self.s['notices'])
        if index is not None and not self._queued(g):
            self._give(g, index, 'notice')

    def enter(self, name, by):
        self.s['inside'][name] = max(0, self.s['inside'][name] + by)

    def install(self, week):
        g, start = week.g, week.draws
        self.draws = lambda: week.draws - start
        for address, fn in (('0AB9:7A02', self.on_tick), ('0AB9:7916', self.on_poll), ('0AB9:79EC', self.on_step_return), ('0AB9:5083', self.on_goal),
                            ('24BC:0C17', self.on_wait), ('24BC:19A6', self.on_notice)):
            g.code_hook(address, fn)
        for name, (entry, last) in ROUTINES.items():
            g.code_hook(entry, lambda g_, name=name: self.enter(name, 1))
            g.code_hook(last, lambda g_, name=name: (self._close(g_), self.enter(name, -1)))

    # -- the record ---------------------------------------------------------------------------------
    def record(self):
        return {'script': self.script, 'keys': [self.s['given'][k] for k in sorted(self.s['given'], key=int)], 'polls': self.s['poll'], 'ticks': self.s['tick'],
                'goals': self.s['goals'], 'notices': self.s['notices'], 'screen_waits': self.s['waits'], 'view_changes': self.s['views']}

    def unreached(self):
        return [(i, e) for i, e in enumerate(self.script) if str(i) not in self.s['given']]

    def finish(self):
        missed = self.unreached()
        if missed:
            counts = f"{self.s['poll']} polls, {self.s['goals']} goals, {self.s['notices']} notices, screen waits {self.s['waits']}"
            raise Unreached('script points never reached: ' + '; '.join(f'entry {i} {e["at"]} key {e["key"]}' for i, e in missed) + f' (the run had {counts})')
