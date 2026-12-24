#!/usr/bin/env python3
"""T678: the human's substitutions at the interval of a match, Watch off. At 0AB9:7E4C (the call of the team screen D5D6(0)) the process forks once per scenario; each
child makes the scenario's picks in the screen itself (places 1-11 the eleven, 12 on the bench; the cursor is DS:037E) and writes what every pick answered and
changed. Private output in .cache/oracle/T678.
"""
import argparse
import fcntl
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
import guest  # noqa: E402
import save  # noqa: E402

OUT = ROOT / '.cache/oracle/T678'
IMAGES = ROOT / '.cache/oracle/T667'
POLICY = 'first-eligible-remaining-v2'
CURSOR = 0x037E
HUMAN = 130


def blocks():
    out, at = {}, 0
    for dest, size in save.BLOCKS:
        out[dest] = (at, size)
        at += size
    return out


def build(image, watch=0):
    import oracle
    import configuration as cfg
    o = oracle.Oracle(Path(image).read_bytes(), team_policy=POLICY)
    cfg.set_watch(o, watch)
    return o


class Match:
    """What the runs read of a match in memory."""

    def __init__(self, o):
        self.o, self.g = o, o.w.g

    def club_address(self, club):
        return self.g.far(0xD7C2) + 62 * (club - 1)

    def place(self, club, place):
        return self.g.word_at(self.club_address(club) + 2 * (place - 1))

    def player(self, pid):
        g = self.g
        eight, fifteen = g.far(0xD7BA) + 8 * pid, g.far(0xD7BE) + 15 * pid
        return {'id': pid, 'position': g.mem(eight + 6, 1)[0], 'natural': g.mem(eight + 7, 1)[0], 'fit': g.mem(fifteen + 8, 1)[0], 'flags': g.mem(fifteen + 0xB, 1)[0]}

    def counts(self):
        g = self.g
        return {'D6DD': g.rd(0xD6DD, 1), 'D6E0': [g.rd(0xD6E0, 1), g.rd(0xD6E1, 1)], 'D6DE': [g.rd(0xD6DE, 1), g.rd(0xD6DF, 1)]}

    def side(self):
        """Which of the match's two sides is the human's: the word DS:D6E4 + 2 side is its club."""
        return 0 if self.g.word_at(self.g.DS * 16 + 0xD6E4) == HUMAN else 1

    def squad(self, club, upto=22):
        return [self.player(self.place(club, p)) if self.place(club, p) else None for p in range(1, upto + 1)]


def poke(m, place, field, value):
    """A declared change in memory: a byte of the player at the human's `place` ('fit': the 15-byte row's +8; 'flags': +0xB)."""
    at = m.g.far(0xD7BE) + 15 * m.place(HUMAN, place) + {'fit': 8, 'flags': 0xB}[field]
    was = m.g.mem(at, 1)[0]
    m.g.put(at, bytes([value if field == 'fit' else was | value]))
    return {'place': place, 'field': field, 'was': was, 'now': m.g.mem(at, 1)[0]}


def edited(image, name, edits):
    """A private copy of `image` with declared changes: ('swap', p, q) two of the human club's words; ('copy', p, q) the word of place p into q; ('unfit', p) byte +8
    of the player at place p set to 0. Return (path, [[block, offset, before, after]])."""
    data = bytearray(Path(image).read_bytes())
    at = {d: a for d, (a, _) in blocks().items()}
    word = lambda p: at['[DS:D7C2]'] + 62 * (HUMAN - 1) + 2 * (p - 1)
    for edit in edits:
        if edit[0] == 'swap':
            a, b = word(edit[1]), word(edit[2])
            data[a:a + 2], data[b:b + 2] = data[b:b + 2], data[a:a + 2]
        elif edit[0] == 'copy':
            a, b = word(edit[1]), word(edit[2])
            data[b:b + 2] = data[a:a + 2]
        else:
            pid = int.from_bytes(data[word(edit[1]):word(edit[1]) + 2], 'little')
            data[at['[DS:D7BE]'] + 15 * pid + 8] = 0
    before = Path(image).read_bytes()
    path = OUT / f'{name}.1-0'
    path.write_bytes(bytes(data))
    rows = [[d, i, before[a + i], data[a + i]] for d, (a, size) in blocks().items() for i in range(size) if before[a + i] != data[a + i]]
    return path, rows


def screen_facts(m):
    """The substitutions the screen says are left, and the menu's substitution item, when shown."""
    text = m.g.screen().text()
    left = re.search(r'Remaining subs?\s*(\d+)', text)
    item = re.search(r'(NO MORE SUBS|MAKE SUBSTITUTION|REQUEST SUBSTITION|CANCEL SUB REQUESTED)', text)
    return {'shown_left': int(left.group(1)) if left else None, 'item': item.group(1) if item else None}


class Refused(Exception):
    pass


def agent(m, plan, log):
    """The keys, one per key wait: space opens the squad; for each pick the cursor is walked to the place and Return pressed; a message takes a key; then Escape,
    and Return on PLAY GAME."""
    def bottom():
        rows = [r.strip() for r in m.g.screen().text().splitlines() if r.strip()]
        return rows[-1] if rows else ''
    yield 'space'
    for first, second in plan:
        for n, target in enumerate((first, second)):
            for _ in range(60):
                if m.g.rd(CURSOR, 1) == target:
                    break
                if 'hit any key' in bottom():
                    yield 'space'
                    continue
                yield 'Down'
            else:
                log.append({'error': f'the cursor does not reach place {target}', 'screen': bottom()})
                return
            before = {'picked': [first, second], 'at': n, 'counts': m.counts(), 'places': [m.place(HUMAN, p) for p in range(1, 23)]}
            if n == 1:
                before['players'] = [m.player(m.place(HUMAN, first)), m.player(m.place(HUMAN, second))]
            yield 'Return'
            said = []
            while 'hit any key' in bottom():
                said.append(bottom())
                yield 'space'
            after = [m.place(HUMAN, p) for p in range(1, 23)]
            moved = [[p + 1, a, b] for p, (a, b) in enumerate(zip(before['places'], after)) if a != b]
            if n == 0:
                if said:      # the first pick was refused: no second pick is made
                    log.append({'pick': [first, second], 'refused_at_first': said, 'player': m.player(m.place(HUMAN, first)), 'counts_before': before['counts'],
                                'counts_after': m.counts(), **screen_facts(m)})
                    break
                continue
            log.append({'pick': [first, second], 'players': before['players'], 'counts_before': before['counts'], 'counts_after': m.counts(), 'said': said, **screen_facts(m),
                        'moved': moved})
    log.append({'end': screen_facts(m)})
    yield 'Escape'
    log.append({'team_screen': screen_facts(m)})
    yield 'Return'
    said = []
    for _ in range(6):
        if 'hit any key' not in bottom():
            break
        said.append(bottom())
        yield 'space'
    log.append({'play_game_refused': said})
    for _ in range(2):      # refused: try to leave by Escape, then see whether the team screen still stands
        yield 'Escape'
        more = []
        while 'hit any key' in bottom():
            more.append(bottom())
            yield 'space'
        log.append({'after_escape': more, 'team_screen_stands': 'PLAY GAME' in m.g.screen().text()})
    raise Refused


def run(image, scenarios, name, watch=0, pokes=None):
    """Play the week of `image` to the first interval of a match the human plays; fork per scenario {label: [(first, second), ...]}; `pokes` {label: [(place, field,
    value), ...]} are declared changes made in the child before its first key."""
    o = build(image, watch)
    g, m = o.w.g, Match(o)
    child = []

    def interval(g):
        if child:
            return
        start = {'counts': m.counts(), 'side': m.side(), 'draws': o.w.draws, 'squad': m.squad(HUMAN), 'minute': g.rd(0xD0AE)}
        print('interval', start['counts'], 'side', start['side'], flush=True)
        pending = list(scenarios.items())
        running = {}
        while pending or running:
            while pending and len(running) < 4:
                label, plan = pending.pop(0)
                pid = os.fork()
                if not pid:
                    log, changes_from = [], o.image()
                    keys = agent(m, plan, log)
                    out = {'name': name, 'scenario': label, 'plan': plan, 'start': start, 'picks': log, 'hits': [], 'pokes': [poke(m, *p) for p in (pokes or {}).get(label, [])]}
                    child.append(out)

                    def wait(g):
                        if g.scancodes or g.image_address(g.stack_word(2), g.stack_word(0)) != guest.READKEY_LOOP:
                            return
                        try:
                            key = next(keys)
                        except StopIteration:
                            raise RuntimeError('a key wait after the last scripted key') from None
                        except Refused:
                            out['counts_at_return'] = m.counts()
                            finish_now()
                        g.press(key)

                    def spent(g):      # 0AB9:B018: AX = the id of the player whose position decides which allowance is charged
                        out['hits'].append({'at': 'B018', 'charged_player': g.reg('ax')})

                    def back(g):
                        now = o.image()
                        out['returned'] = True
                        out['counts_at_return'] = m.counts()
                        out['save_changes'] = [[d, i, changes_from[a + i], now[a + i]] for d, (a, s) in blocks().items() for i in range(s) if changes_from[a + i] != now[a + i]]
                        finish()

                    def finish_now():
                        finish()

                    def finish():
                        (OUT / f'{name}-{label}.json').write_text(json.dumps(out))
                        print(label, 'done', [p.get('said') for p in log if 'pick' in p], out.get('counts_at_return'), out.get('error'), flush=True)
                        os._exit(0)
                    g.code_hook(guest.KEYPRESSED, wait)
                    g.code_hook('0AB9:B018', spent)
                    g.code_hook('0AB9:7E4F', back)
                    wait_error = finish
                    child.append(wait_error)
                    return
                running[pid] = label
            pid, status = os.wait()
            label = running.pop(pid)
            if status:
                print('failed', label)
        raise SystemExit(0)

    g.code_hook('0AB9:7E4C', interval)
    try:
        o.week()
    except SystemExit:
        if child:
            child[0]['error'] = 'exit'
            child[1]()
        return
    except BaseException as error:
        if not child:
            raise
        child[0]['error'] = f'{type(error).__name__}: {str(error)[:300]}'
        child[1]()
    print('no interval in this week')
