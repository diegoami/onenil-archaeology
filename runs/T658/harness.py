#!/usr/bin/env python3
"""T658: the original at its main menu, driven by declared keys, then weeks of it. Private output in .cache/oracle/T658."""
import hashlib
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
OUT = ROOT / '.cache/oracle/T658'
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
POLICY = 'first-eligible-remaining-v2'
MAIN_ROW = 0x00E0
KEYS = {'Insert': 0x52, 'PgUp': 0x49, 'PgDn': 0x51, 'Home': 0x47, 'End': 0x4F}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def build(image, watch=0):
    import guest
    import oracle
    import configuration as cfg
    for name, code in KEYS.items():
        guest.SCAN.setdefault(name, code)
    o = oracle.Oracle(Path(image).read_bytes(), team_policy=POLICY)
    cfg.set_watch(o, watch)
    play = o.week

    def week():
        """A week's draws count from its own start: keys pressed at the menu before it may draw, and the oracle would add them to the week."""
        o.draws_before = o.w.draws
        return play()

    o.week = week
    return o


def press(o, key):
    """One key through the program's own queue, then run to the next key wait; return the step's facts."""
    g = o.w.g
    before = o.w.draws
    g.press(key)
    if not g.run(max_steps=400_000_000):
        raise RuntimeError(f'no key wait after {key}')
    return {'key': key, 'draws': o.w.draws - before, 'screen_sha256': g.screen().digest()}


def to_row(o, row):
    """Move the main menu's bar to `row` (DS:00E0; rows 1, 3 .. 18) with the arrow keys."""
    import configuration as cfg
    g = o.w.g
    return [press(o, key) for key in cfg.route(cfg.MAIN_ROWS, g.rd(MAIN_ROW, 1), row)]


def blocks():
    import save
    at, out = 0, []
    for dest, size in save.BLOCKS:
        out.append((dest, at, size))
        at += size
    return out


def diff(a, b):
    """[[block, offset in the block, byte in a, byte in b], ...] of two save images."""
    out = []
    for dest, at, size in blocks():
        x, y = a[at:at + size], b[at:at + size]
        if x != y:
            out += [[dest, i, x[i], y[i]] for i in range(size) if x[i] != y[i]]
    return out


def stadium(o):
    """The manager's stadium words and money, from memory."""
    g = o.w.g
    club = g.rd(0xDCBA, 1)
    rec = g.far(0xDCC4)          # manager 1's finance record (F490): 0x5E bytes per manager
    s32 = lambda at: int.from_bytes(g.mem(rec + at, 4), 'little', signed=True)
    return {'club': club, 'capacity': g.rd(0xD9E5 + club, 1), 'seats_building': g.word_at(rec), 'weeks_left': g.word_at(rec + 2), 'funds': s32(0x52), 'w2a': s32(0x2A), 'w32': s32(0x32), 'w3a': s32(0x3A),
            'maintenance': s32(0x46), 'total_out': s32(0x5A)}


def money(o):
    """The overdraft as the cash flow prints it, read in a forked copy of the process so that the game is not touched (opening the screen counts the stadium work down, F643)."""
    r, w = os.pipe()
    pid = os.fork()
    if not pid:
        os.close(r)
        to_row(o, 18)
        press(o, 'Return')
        line = next(l for l in o.w.g.screen().text().splitlines() if 'Overdraft facility' in l)
        digits = ''.join(c for c in line.split('Overdraft facility')[1] if c.isdigit() or c == '-')
        os.write(w, digits.encode())
        os._exit(0)
    os.close(w)
    text = os.read(r, 64).decode()
    os.close(r)
    os.waitpid(pid, 0)
    return int(text)


def week(o, tag):
    """One week; keep its image privately and return its facts."""
    img, info = o.week()
    (OUT / f'{tag}-{img[144042]:02d}.1-0').write_bytes(img)
    return {'week': img[144042], 'draws': info['draws'], 'image_sha256': info['image_sha256'], 'stadium': stadium(o), 'overdraft': money(o)}
