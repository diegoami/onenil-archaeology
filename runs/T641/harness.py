#!/usr/bin/env python3
"""T641: the stops a watched match makes, run with their real callees. At a chosen entry of a stop routine the process forks once per answer: each child queues that answer's keys and runs on to the routine's
return (and a little further), and writes what it changed. The parent goes on with no key. Private output in .cache/oracle/T641.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
import guest  # noqa: E402
guest.SCAN.setdefault('p', 0x19)      # the print key at the result screen; the harness's table has no entry for it
OUT = ROOT / '.cache/oracle/T641'
POLICY = 'first-eligible-remaining-v2'
STACK = 0xFB80      # F494: the oracle's stack lies inside the DS image from here


class Enough(Exception):
    pass


def build(image, watch=1):
    import oracle
    import configuration as cfg
    o = oracle.Oracle(Path(image).read_bytes(), team_policy=POLICY)
    cfg.set_watch(o, watch)
    return o


def ds(o):
    return o.g.mem(o.g.DS * 16, STACK)


def changes(before, after):
    """[[address, before, after], ...] for the bytes that differ."""
    return [[i, before[i], after[i]] for i in range(len(before)) if before[i] != after[i]]


def state(o):
    return {'ds': ds(o), 'save': o.image(), 'draws': o.w.draws}


def draws_between(o, start):
    """The draws of the events from index `start`: [[four callers, n], ...]."""
    return [[e['callers'][:4], e['n']] for e in o.w.events[start:] if e['kind'] == 'draw']


def run(o):
    """The week, to its end or to Enough."""
    try:
        o.week()
    except Enough:
        pass


def blocks():
    import save
    at, out = 0, []
    for dest, size in save.BLOCKS:
        out.append((dest, at, size))
        at += size
    return out


def image_changes(before, after):
    """[[block, offset in the block, before, after], ...] of two save images."""
    out = []
    for dest, at, size in blocks():
        a, b = before[at:at + size], after[at:at + size]
        if a != b:
            out += [[dest, i, a[i], b[i]] for i in range(size) if a[i] != b[i]]
    return out


def fork_variants(o, variants, stop_at, after, name, info, wait=True, extra=None):
    """At the current instruction: one child per variant. `variants` {label: [first key or None, further keys...]}: the first is queued now, each further one when readkey waits for a key.
    A child records the state at `stop_at` (the stop's return), runs on `after` draws more and writes OUT/<name>-<label>.json. The parent goes on."""
    g = o.w.g
    start, first_event, draws = state(o), len(o.w.events), o.w.draws
    pids = []
    for label, keys in variants.items():
        pid = os.fork()
        if pid:
            pids.append(pid)
            continue
        out = {'name': name, 'variant': label, 'keys': keys, 'hit': info, 'menus': []}
        queue = list(keys[1:])
        done = {}

        def menu(g):
            # readkey (24BC:0C17) polls keypressed from 0C3E, returning to 0C41: the original is waiting for a key
            if g.scancodes or done or g.image_address(g.stack_word(2), g.stack_word(0)) != guest.READKEY_LOOP:
                return
            out['menus'].append({'draws': o.w.draws - draws, 'screen': g.screen().digest(), 'private_text': g.screen().text(), 'key': queue[0] if queue else None, 'D6E0': [g.rd(0xD6E0, 1), g.rd(0xD6E1, 1)]})
            if queue:
                g.press(queue.pop(0))
            elif len(out['menus']) > 30:
                out['error'] = 'the menu went on after the last scripted key'
                raise Enough

        def stop(g):
            if done:
                return
            now = state(o)
            done.update(now)
            out['at_return'] = {'draws': now['draws'] - draws, 'sequence': draws_between(o, first_event), 'ds': changes(start['ds'], now['ds']), 'save': image_changes(start['save'], now['save'])}

        def leave(g):
            if done and o.w.draws - done['draws'] >= after:
                raise Enough
        g.code_hook(guest.KEYPRESSED, menu)
        for address, fn in (extra or {}).items():
            g.code_hook(address, lambda g, fn=fn: fn(g, out))
        g.code_hook(stop_at, stop)
        g.code_hook('24BC:0CFD', leave)
        if keys[0]:
            g.press(keys[0])
        return ('child', out, done, first_event, draws)
    if wait:
        for pid in pids:
            os.waitpid(pid, 0)
    return ('parent',)


def finish(o, child):
    """A child's end: write what it saw and leave."""
    _, out, done, first_event, draws = child
    if done:
        now = state(o)
        out['after'] = {'draws': now['draws'] - done['draws'], 'sequence': draws_between(o, first_event)[out['at_return']['draws']:], 'ds_from_return': changes(done['ds'], now['ds']),
                        'save_from_return': image_changes(done['save'], now['save']), 'save_sha256': hashlib.sha256(now['save']).hexdigest()}
    (OUT / f"{out['name']}-{out['variant']}.json").write_text(json.dumps(out))
    os._exit(0)


def eleven(o, image, heal=False, hurt=None):
    """The human club's eleven at this moment, and the two declared interventions on their 15-byte rows. Return [[place, player, byte +8, byte +0xB, the same two at the week's start]]."""
    g = o.w.g
    club = g.rd(0xDCBA, 1)
    words = g.far(0xD7C2) + 62 * (club - 1)
    rows = g.far(0xD7BE)
    start = Path(image).read_bytes()
    base = next(at for dest, at, size in blocks() if dest == '[DS:D7BE]')
    out = []
    for place in range(1, 12):
        player = g.word_at(words + 2 * (place - 1))
        was = [start[base + 15 * player + 8], start[base + 15 * player + 11]]
        now = [g.mem(rows + 15 * player + 8, 1)[0], g.mem(rows + 15 * player + 11, 1)[0]]
        out.append([place, player, now[0], now[1], was[0], was[1]])
        if heal:
            g.put(rows + 15 * player + 8, bytes([was[0]]))
            g.put(rows + 15 * player + 11, bytes([was[1]]))
        if hurt == place:
            g.put(rows + 15 * player + 8, b'\0')
    return out
