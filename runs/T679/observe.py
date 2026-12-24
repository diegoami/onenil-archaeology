#!/usr/bin/env python3
"""T679 (F674): international duty from the call-up to the return, as runs of the original (needs the private
cache; takes the capture lock).

    python3 runs/T679/observe.py SCRATCH STEM SCENARIO ...    write STEM-SCENARIO-rNNNN.json each (append-only)

A scenario is a start image and a list of steps: `week` (the oracle's week, `runtime/emul/oracle.py`, Watch off,
team repair first-eligible-remaining-v2), `visit` (keys through the program's own queue at the key reader
24BC:0C17, as `runs/T657/observe.py`; `INS` goes in as a scancode) and `declare` (a change written into the
running game's state, listed in the record). Hooks on 232A:00D5/00F8 record every set and clear of a bit of a
player's flags byte (+0xB of [DS:D7BE]) with the caller; a memory hook records every instruction that reads or
writes that byte of any player. Images are written to SCRATCH (private); the record holds digests, decoded
values, player numbers and screen digests; a screen's lines are kept only where they name nobody (the labels of
the details pane, `formation`, the contract's and the substitution's messages)."""
import fcntl
import hashlib
import importlib.util
import json
import os
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
sys.dont_write_bytecode = True
import save  # noqa: E402

_spec = importlib.util.spec_from_file_location('t679_t672', ROOT / 'runs/T672/observe.py')
T672 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T672)

POLICY = 'first-eligible-remaining-v2'
QUEUE_COUNT, QUEUE = 0xDE8E, 0xDE90
ESC, RETURN, LEFT, RIGHT, UP, DOWN, SPACE = 1, 2, 7, 8, 5, 6, 0x20
H, S, F, N, Y = ord('H'), ord('S'), ord('F'), ord('N'), ord('y')
INS = 'Insert'

STARTS = {
    'week17': ('.cache/oracle/d230502014be7624/week-01-17.1-0', '20492a0d'),
    'week5': ('.cache/saves/league-one-verified/SAVE1.1-0', 'd17a7abb'),
    'week23': ('.cache/oracle/c43fd8ffc31a17e5/week-04-23.1-0', '430398f0'),
    'week54': ('.cache/oracle/d8354f5b70de5b7a/week-01-54.1-0', 'b5914eaa'),
    'offer-week13': ('.cache/oracle/T166/abad4b6945c6c9b6/week-04-13.1-0', '4a98e384'),
}
CLUB = 130                    # the human club of these three starts (manager 1)
A, B = 2583, 2585             # its two players the week-18 call-up takes; squad words 3 and 13 at week 17
HIRE = [SPACE, H, RETURN, RETURN, ESC]
HIRE4 = [SPACE, H, RETURN, DOWN, DOWN, DOWN, RETURN, ESC]


def at(row):
    return [SPACE] + [DOWN] * (row - 1)


def week():
    return ('week',)


def visit(*keys):
    return ('visit', list(keys))


def bit(player, n, on):
    """Bit n (value 2 ** (n - 1)) of the player's flags byte."""
    return ('declare', 'bit', player, n, on)


def field(table, player, offset, value):
    return ('declare', table, player, offset, value)


def cal(clubs_week, offset, value):
    """The calendar entry of the club and of its opponent in that week."""
    return ('declare', 'calendar', clubs_week, offset, value)


W18 = [week()]
SCENARIOS = {}


def scenario(name, start, *steps, skip_delays=False):
    SCENARIOS[name] = {'start': start, 'steps': list(steps), 'skip_delays': skip_delays}


# 1. the whole case: weeks 18 ... 26 from the natural week-17 image, nothing declared
scenario('natural', 'week17', *[week() for _ in range(9)])
# 2. the clause: the same player and week with "Allow internationals" kept and switched by the contract dialog
CONTRACT = at(13) + [N, RETURN, RETURN]
scenario('clause-yes', 'week17', visit(*CONTRACT, RETURN, RETURN, RETURN, SPACE, ESC, ESC), week(), week())
scenario('clause-no', 'week17', visit(*CONTRACT, UP, RETURN, RETURN, RETURN, SPACE, ESC, ESC), week(), week())
scenario('clause-off-both', 'week17', bit(A, 1, False), bit(B, 1, False), week())
# 3. what the manager sees and can do
scenario('look', 'week17', week(), visit(*at(3), INS, ESC, ESC), visit(*at(13), INS, ESC, ESC))
scenario('look-cleared', 'week17', week(), bit(A, 2, False), bit(B, 2, False), visit(*at(3), INS, ESC, ESC))
scenario('into-eleven', 'week17', week(), visit(*at(13), RETURN, UP, UP, RETURN, ESC), week())
# 4. released, listed, a new contract
scenario('release', 'week17', week(), visit(*at(13), F, Y, Y, ESC), week(), week())
scenario('list', 'week17', week(), visit(*at(13), S, Y, RETURN, ESC), week())
scenario('contract-flagged', 'week17', week(), visit(*CONTRACT, RETURN, RETURN, RETURN, SPACE, ESC, ESC), week())
# 5. called again while still flagged (declared: flagged before the call-up week)
scenario('twice', 'week17', bit(A, 2, True), week())
# 6. injured, suspended and moved while flagged (declared)
scenario('injured', 'week17', week(), field('p15', A, 8, 0), week())
scenario('suspended', 'week17', week(), bit(A, 8, True), week())
scenario('moved', 'week17', week(), ('declare', 'move', B), week())
# 7. the next week's match made a friendly (calendar kind 1, both clubs)
scenario('friendly', 'week17', week(), cal(19, 0, 1), week())
# 8. the next week without a match, the club where it stands and at order place 100
scenario('no-match', 'week17', week(), cal(19, 1, 0), week(), week())
scenario('no-match-place-100', 'week17', week(), cal(19, 1, 0), ('declare', 'place', 100), week(), week())
# 9. a youth on trial (the manager's own list) flagged (declared), with and without a match
scenario('own-match', 'week17', visit(*HIRE), ('declare', 'bit-own', 2, True), week())
scenario('own-no-match', 'week17', visit(*HIRE), ('declare', 'bit-own', 2, True), cal(18, 1, 0), week())
# 5b. called again while still flagged: the call-up week without a match, so nothing clears first (declared)
scenario('twice-no-match', 'week17', bit(A, 2, True), cal(18, 1, 0), week())
# 5c. the same, the draw made certain (declared rating code 255: above 180 + every draw)
scenario('twice-certain', 'week17', bit(A, 2, True), field('p8', A, 4, 255), field('p8', B, 4, 255), cal(18, 1, 0), week())
# 5d. the same with other random seeds (declared), so that the draw for him passes in one of them
for _n, _seed in enumerate((1111, 2222, 3333), 1):
    scenario(f'twice-seed{_n}', 'week17', bit(A, 2, True), field('p8', A, 4, 255), cal(18, 1, 0), ('declare', 'seed', _seed), week())
# 5e. the same at two other call-up weeks
for _name, _start, _week in (('twice-week6', 'week5', 6), ('twice-week24', 'week23', 24)):
    scenario(_name, _start, bit(A, 2, True), field('p8', A, 4, 255), cal(_week, 1, 0), week())
# 9b. the same with a longer trial (the list's fourth period), so the youth is still there
scenario('own4-match', 'week17', visit(*HIRE4), ('declare', 'bit-own', 2, True), week())
scenario('own4-no-match', 'week17', visit(*HIRE4), ('declare', 'bit-own', 2, True), cal(18, 1, 0), week())
# 10. the rating: a flagged player who does not play, and the same player with the flag taken off (rating code 200)
scenario('rating-duty', 'week17', week(), field('p8', B, 4, 200), week())
scenario('rating-free', 'week17', week(), field('p8', B, 4, 200), bit(B, 2, False), week())
# 11. the season's end: a natural call-up after week 54, then a flag declared before week 57 (no match)
scenario('season', 'week54', week(), week(), bit(A, 2, True), week(), week(), week(), week())
# 1b, 11b, 12b. the long runs, their timed delays of length 0: a shown match otherwise costs minutes a delay
scenario('long', 'week17', *[week() for _ in range(15)], skip_delays=True)
scenario('season-long', 'week54', week(), week(), bit(A, 2, True), week(), week(), week(), week(), skip_delays=True)
scenario('abroad-long', 'offer-week13', *[week() for _ in range(12)], skip_delays=True)
# 12. a human at a club abroad: the week's job offer taken, then weeks 15 ... 21
scenario('abroad', 'offer-week13', *[week() for _ in range(9)])


def sha(data):
    return hashlib.sha256(data).hexdigest()


OFF = {}
_at = 0
for _destination, _size in save.BLOCKS:
    OFF[_destination] = _at
    _at += _size


class Game:
    def __init__(self, o):
        self.o, self.g = o, o.w.g

    def p8(self, pid):
        return self.g.far(0xD7BA) + 8 * pid

    def p15(self, pid):
        return self.g.far(0xD7BE) + 15 * pid

    def club(self, c):
        return self.g.far(0xD7C2) + 62 * (c - 1)

    def squad(self, c):
        return [self.g.word_at(self.club(c) + 2 * i) for i in range(20)]

    def human(self):
        return self.g.mem(self.g.DS * 16 + 0xDCBA, 1)[0]

    def own(self):
        base = self.g.far(0xD7D2) + 0x30 + 40
        return [self.g.word_at(base + 2 * i) for i in range(20)]

    def order(self):
        return self.g.DS * 16 + 0xD7D6

    def place(self, c):
        return list(self.g.mem(self.order(), 176)).index(c) + 1

    def entry(self, c, week):
        return self.g.far(0xD7CA) + 174 * (c - 1) + 3 * (week - 1)

    def calendar(self, c, week):
        return list(self.g.mem(self.entry(c, week), 3))

    def flags(self, pid):
        return self.g.mem(self.p15(pid) + 11, 1)[0]

    def flagged(self):
        raw = self.g.mem(self.g.far(0xD7BE), 0xE5BF)
        return [p for p in range(1, len(raw) // 15) if raw[15 * p + 11] & 2]

    def player(self, pid):
        r8, r15 = self.g.mem(self.p8(pid), 8), self.g.mem(self.p15(pid), 15)
        return {'club_byte': r8[0], 'age': r8[1], 'peak': r8[2], 'skill': r8[3], 'rating': r8[4], 'p8_5': r8[5],
                'fit': r15[8], 'games_left': r15[12], 'flags': r15[11],
                'nationality': self.g.mem(self.g.far(0xD7AE) + pid, 1)[0]}


def declare(G, step):
    """Write the change; return what was written."""
    kind = step[1]
    g = G.g
    club = G.human()
    if kind in ('bit', 'bit-own'):
        if kind == 'bit':
            pid, n, on = step[2], step[3], step[4]
        else:
            pid, n, on = [p for p in G.own() if p][-1], step[2], step[3]
        before = G.flags(pid)
        after = before | 1 << (n - 1) if on else before & ~(1 << (n - 1))
        g.put(G.p15(pid) + 11, bytes([after]))
        return {'player': pid, 'byte': '+0xB', 'from': before, 'to': after}
    if kind in ('p8', 'p15'):
        pid, offset, value = step[2:]
        addr = (G.p8(pid) if kind == 'p8' else G.p15(pid)) + offset
        before = g.mem(addr, 1)[0]
        g.put(addr, bytes([value]))
        return {'player': pid, 'table': kind, 'byte': offset, 'from': before, 'to': value}
    if kind == 'calendar':
        w, offset, value = step[2:]
        opponent = g.mem(G.entry(club, w) + 1, 1)[0]
        out = []
        for c in (club, opponent):
            if not c:
                continue
            before = G.calendar(c, w)
            g.put(G.entry(c, w) + offset, bytes([value]))
            out.append({'club': c, 'week': w, 'from': before, 'to': G.calendar(c, w)})
        return {'calendar': out}
    if kind == 'place':
        here, there = G.place(club), step[2]
        other = g.mem(G.order() + there - 1, 1)[0]
        g.put(G.order() + there - 1, bytes([club]))
        g.put(G.order() + here - 1, bytes([other]))
        return {'order': {'club': club, 'from_place': here, 'to_place': there, 'other_club': other}}
    if kind == 'seed':
        address = g.DS * 16 + 0xDCDA
        before = g.word_at(address)
        g.put(address, step[2].to_bytes(2, 'little'))
        return {'seed_word': True, 'from': before, 'to': step[2]}
    if kind == 'move':
        pid = step[2]
        mine = G.squad(club)
        other = next(c for c in range(1, 177) if c != club and 0 in G.squad(c)[11:])
        free = 11 + G.squad(other)[11:].index(0)
        g.put(G.club(club) + 2 * mine.index(pid), b'\0\0')
        g.put(G.club(other) + 2 * free, pid.to_bytes(2, 'little'))
        return {'player': pid, 'from_club': club, 'to_club': other, 'to_word': free + 1}
    raise ValueError(kind)


KEEP = ('formation', 'suspended', 'international', 'injured', 'substituted', 'booked', 'sent off', "Can't play",
        'CONTRACT ACCEPTED', 'REJECTED', 'cannot play', 'previous y/c')


def lines(text):
    """The parts of a screen's lines that name nobody: a label and what stands beside it."""
    out = []
    for line in text.splitlines():
        for part in line.split('│'):
            word = next((k for k in KEEP if part.strip().startswith(k)), None)
            if word:
                out.append(' '.join(part.split()))
    return out


def run(name, out):
    import oracle
    import configuration
    s = SCENARIOS[name]
    path, prefix = STARTS[s['start']]
    raw = (ROOT / path).read_bytes()
    assert sha(raw).startswith(prefix), 'not the declared start image'
    o = oracle.Oracle(raw, team_policy=POLICY)
    g = o.w.g
    G = Game(o)
    if o.image()[T672.T657.WATCH]:
        configuration.set_watch(o, 0)
    ds = g.DS * 16
    result = {'start': s['start'], 'start_file': path, 'start_image_sha256': sha(o.image()), 'steps': []}
    state = {'keys': [], 'log': None, 'base': 0}
    sites = {}                                  # (read|write, instruction) -> count, over every player's flags byte
    events = []                                 # sets and clears of bits 1 and 2 that change them, and every set of bit 2
    counts = [0]                                # the clears of bit 2, changing it or not
    from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_WRITE
    table = g.far(0xD7BE)

    def memory(uc, access, address, size, value, data):
        for a in range(address, address + size):
            if (a - table) % 15 == 11:
                key = ('write' if access == UC_MEM_WRITE else 'read', g.where())
                sites[key] = sites.get(key, 0) + 1
    g.mu.hook_add(UC_HOOK_MEM_WRITE | UC_HOOK_MEM_READ, memory, None, table, table + 0xE5BE)

    def helper(kind):
        def hook(g):
            target = g.stack_word(6) * 16 + g.stack_word(4)
            if not table <= target < table + 0xE5BF or (target - table) % 15 != 11:
                return
            number, pid = g.stack_word(8) & 0xFF, (target - table) // 15
            before = g.mem(target, 1)[0]
            after = before | 1 << (number - 1) if kind == 'set' else before & ~(1 << (number - 1)) & 0xFF
            if number == 2 and kind == 'clear':
                counts[0] += 1
            if (before ^ after) & 3 or (number == 2 and kind == 'set'):
                events.append([kind, number, pid, before, after, g.image_address(g.stack_word(2), g.stack_word(0)),
                               o.w.draws - state['base']])
        return hook
    g.code_hook('232A:00D5', helper('set'))
    g.code_hook('232A:00F8', helper('clear'))

    watched = {A, B}
    calls = []                                  # 12BE and 154E on a watched or flagged player

    def clearing(g):
        pid = g.stack_word(4)
        if pid in watched or G.flags(pid) & 2:
            calls.append(['12BE', pid, G.flags(pid), g.image_address(g.stack_word(2), g.stack_word(0)),
                          o.w.draws - state['base']])
    g.code_hook('1998:12BE', clearing)
    open154 = []

    def rating_in(g):
        arg, pid = g.stack_word(2) & 0xFF, g.stack_word(4)
        if pid in watched or G.flags(pid) & 2:
            open154.append(['154E', pid, arg, G.flags(pid), G.player(pid)['rating'], o.w.draws - state['base']])

    def rating_out(g):
        pid = g.word_at(g.reg('ss') * 16 + g.reg('bp') + 6)
        if open154 and open154[-1][1] == pid:
            row = open154.pop()
            calls.append(row[:5] + [G.player(pid)['rating'], o.w.draws - state['base'] - row[5]])
    def drawn(g):                               # 6D04's draw for a candidate: rating against 180 + the draw
        bp, ss = g.reg('bp'), g.reg('ss') * 16
        entry = g.word_at(ss + bp + 8) * 16 + g.word_at(ss + bp + 6) + 2 * (g.word_at(ss + bp - 2) - 1)
        pid = g.word_at(entry)
        calls.append(['6D04', pid, G.flags(pid), g.reg('ax'), g.reg('dx') - 180,
                      o.w.draws - state['base']])
    g.code_hook('1B55:6DA0', drawn)
    g.code_hook('1998:154E', rating_in)
    g.code_hook('1998:15F6', rating_out)

    if s.get('skip_delays'):                    # declared (as T675, F670): each timed delay's length word is 0 as
        def no_delay(g):                        # 24BC:19A6 starts; a delay runs out with no key either way (F614)
            g.put(g.reg('ss') * 16 + ((g.reg('sp') + 4) & 0xFFFF), b'\0\0')
        g.code_hook('24BC:19A6', no_delay)
        result['declared_all'] = 'timed delays of length 0 (24BC:19A6)'

    def give(code):
        if code == INS:
            g.press(INS)
            return
        g.put(ds + QUEUE_COUNT, (1).to_bytes(2, 'little'))
        g.put(ds + QUEUE, code.to_bytes(2, 'little'))

    def waits(g):
        if not state['keys'] or g.word_at(ds + QUEUE_COUNT):
            return
        text = g.screen().text()
        state['log'].append([state['keys'][0], g.screen().digest(), lines(text), G.squad(G.human())])
        give(state['keys'].pop(0))
    g.code_hook('24BC:0C17', waits)

    def job(g):                                 # the week's job offer (01EF:3AA3 asks): taken
        if s['start'] == 'offer-week13' and not state.get('asked'):
            state['asked'] = True
            state['keys'], state['log'] = [Y], state.setdefault('job', [])
    g.code_hook('01EF:3AA3', job)

    for n, step in enumerate(s['steps'], 1):
        state['base'] = o.draws_before = o.w.draws
        events.clear()
        calls.clear()
        counts[0] = 0
        club = G.human()
        row = {'step': n, 'kind': step[0]}
        if step[0] == 'declare':
            row['declared'] = declare(G, step)
        elif step[0] == 'visit':
            before = o.image()
            state['keys'], state['log'] = list(step[1]), []
            first = state['keys'].pop(0)
            state['log'].append([first, g.screen().digest(), [], G.squad(club)])
            give(first)
            assert g.run(max_steps=600_000_000), 'no key wait at the end of the visit'
            assert not state['keys'] and 'PLAY NEXT GAME' in g.screen().text(), 'the visit does not end at the main menu'
            log, state['log'] = state['log'], None
            after = o.image()
            changes, text = T672.split(before, after)
            row.update(screens=log, menu=lines(g.screen().text()), changes=changes, changes_text=text,
                       draws=o.w.draws - state['base'])
            (out / f'{name}.step{n}').write_bytes(after)
        else:
            w = o.image()[144042] + 1
            seen = len(o.w.events)
            row.update(week=w, club=club, place=G.place(club), calendar=G.calendar(club, w) if w <= 58 else None,
                       before={'flagged': G.flagged(), 'squad': G.squad(club), 'own': [p for p in G.own() if p]})
            try:
                img, info = o.week()
            except Exception as error:  # noqa: BLE001
                row['stopped'] = f'{type(error).__name__} at {g.where()}'
                result['steps'].append(row)
                traceback.print_exc()
                break
            (out / f'{name}.step{n}').write_bytes(img)
            now = G.human()
            watched.update(G.flagged())
            row.update(week_after=img[144042], draws=info['draws'], image_sha256=info['image_sha256'],
                       screens=[[e['action'], e['digest']] for e in o.w.events[seen:] if e['kind'] == 'screen'],
                       team_selections=[{**T672.clean_selection(t)} for t in info['team_selections']],
                       unsupported=info['unsupported'],
                       after={'club': now, 'place': G.place(now), 'flagged': G.flagged(), 'squad': G.squad(now),
                              'own': [p for p in G.own() if p]})
            for t in row['team_selections']:
                for k in ('files_before', 'keys', 'rosters', 'players', 'keys_delivered'):
                    if k == 'players':
                        t[k] = {p: v for p, v in t[k].items() if v['reasons']}
                    else:
                        t.pop(k, None)
        row['events'], row['calls'], row['clears_run'] = list(events), list(calls), counts[0]
        row['players'] = {str(p): G.player(p) for p in sorted(watched | set(G.flagged()))}
        result['steps'].append(row)
        result['sites'] = sorted([k[0], k[1], v] for k, v in sites.items())
        if 'job' in state:
            result['job_keys'] = [[x[0], x[1]] for x in state['job']]
        (out / f'{name}.json').write_text(json.dumps(result))
        print(name, 'step', n, step[0], row.get('week'), row.get('draws'), 'flagged', G.flagged(), flush=True)
    result['done'] = True
    (out / f'{name}.json').write_text(json.dumps(result))


def keep(out, stem, name):
    """The scenario's record, written when its run ends."""
    path = out / f'{name}.json'
    row = json.loads(path.read_text()) if path.exists() else {'failed': True}
    row['plan'] = SCENARIOS[name]['steps']
    record = {'schema': 'onenil-arch/t679-duty/1', 'policy': POLICY, 'scenarios': {name: row}}
    n = 1
    while (HERE / f'{stem}-{name}-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'{stem}-{name}-r{n:04d}.json', 'x') as handle:
        json.dump(record, handle, separators=(',', ':'))
        handle.write('\n')


def main():
    out, stem, names = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3:] or list(SCENARIOS)
    out.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    running = []
    for name in names:
        while len(running) >= 4:
            running.remove(os.wait()[0])
        pid = os.fork()
        if pid == 0:
            status = 0
            try:
                run(name, out)
            except BaseException:  # noqa: BLE001
                traceback.print_exc()
                status = 1
            keep(out, stem, name)
            sys.stdout.flush()
            os._exit(status)
        running.append(pid)
    while running:
        running.remove(os.wait()[0])


if __name__ == '__main__':
    main()
