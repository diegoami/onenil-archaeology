"""T301: the rule of the match engine's post-match rating update `1998:0F06`, `10CA`, `0F7E` (a model, checked against the routines' machine code).

A routine is `rule(name, args, rec, ds, rows, rows15, teams, table2, script)`: `args` the words the routine takes (`0F06`, `10CA`: the words of the parent frame `1126` at -4, -2, +6, +8; `0F7E`: [player, position], the
first pushed first, and the link), `ds` the 64 KiB data segment (changed on a copy), `rows` the 8-byte rows `DS:D7BA` points at, `rows15` the 15-byte rows `DS:D7BE` points at (changed on a copy), `teams` the team
records `DS:D7C2` points at, `script` {stub: [answers]} for what the routines call and the model does not compute: `24BC:0D01(n)` (the library's `random(n)`). It returns (None, the calls made in order, rec, ds,
rows15).

`0E25`, `0DD5`, `0DAE` are F261's rule (`runs/T266/model.py`), called with the state at hand.
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


T266 = _load('t301_t266_model', HERE.parent / 'T266/model.py')

TEAM_WORDS = (0xD6E4, 0xD6E6)                # DS:D6E4, D6E6: the two teams of the match
TEAM_SIZE = 0x3E
FIRST, SIDE_PLAYERS, ALL_PLAYERS = 1, 11, 20       # `0F06`: the positions 1 ... 11; `10CA`: 1 ... 20
ROW_BYTES, ROW15 = 8, 15
FLAGS_BYTE, FLAG_BIT = 0xB, 3                # `0F7E`: the byte +0xB of the 15-byte row, the bit 3 (a position above 11 needs it)
BENCH = 12                                   # the positions from 12 on
STARTER_BYTE = 7                             # `0F7E`: the byte +7 of the 8-byte row
OFFERED = 0xD0C4                             # DS:D0C4 + (the player's side is the first team): a flag
FIXED = 0x190                               # `0F7E`: the value of a player on a side whose flag is clear
SCORES = 0xD146                              # DS:D146 + 40 side + 2 position: the words `0F42` (F287) adds to
OFFSET = 0x37                                # `0F7E`: the score less this
WRAP = (0x1388, 0x2710)                      # `0F7E`: above 0x1388 the value is lowered by 0x2710
CLASSES = ((-50, -4), (0, -3), (20, -2), (40, -1), (80, 0), (150, 1), (300, 2))      # `0F7E`: below the first of a pair, the second; else 3
LAST_CLASS = 3
RATING_BYTE = 6


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v >= 0x8000 else v


def w16(b, offset):
    return b[offset & 0xFFFF] + 256 * b[(offset + 1) & 0xFFFF]


def rule(name, args, rec, ds, rows, rows15, teams, table2, script):
    ds, rows15 = bytearray(ds), bytearray(rows15)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def player(team, position):               # the word of the team record: the player of a position (1 ...)
        return w16(teams, (team * TEAM_SIZE + 2 * position - 0x40) & 0xFFFF)

    def adjust(index, sign, spread):          # `0E25(index, sign, spread, link)`: F261's rule with the draws asked
        nonlocal rows15
        out = T266.rule('0E25', [index, sign, spread, 0], b'', bytes(65536), bytes(65536), bytes(rows15), {}, queue.get('0D01', []) + [0, 0])      # (an exhausted script answers 0)
        for asked in out['asked']:
            calls.append(('0D01', asked))
            if queue.get('0D01'):
                queue['0D01'].pop(0)
        rows15 = bytearray(out['rows'])

    def update(who, position):                # `0F7E(link, who, position)`
        if who == 0:
            return
        if position >= BENCH and not (rows15[who * ROW15 + FLAGS_BYTE] >> (FLAG_BIT - 1)) & 1:
            return
        row = who * ROW_BYTES
        value = None
        if rows[row + STARTER_BYTE] == 0:
            side = 1 if rows[row] == w16(ds, TEAM_WORDS[0]) else 0
            if ds[(OFFERED + side) & 0xFFFF] == 0:
                value = FIXED
        if value is None:
            side = 1 if rows[row] == w16(ds, TEAM_WORDS[1]) else 0
            value = s16(w16(ds, SCORES + 40 * side + 2 * position) - OFFSET)
        if value > WRAP[0]:
            value = s16(value - WRAP[1])
        step = LAST_CLASS
        for limit, cls in CLASSES:
            if value < limit:
                step = cls
                break
        total = s8(rows15[who * ROW15 + RATING_BYTE]) + step + T266.step(rows15, who)
        rows15[who * ROW15 + RATING_BYTE] = T266.clamp(total) & 0xFF

    if name == '0F06':
        a, b, c, d = args
        for i in range(FIRST, SIDE_PLAYERS + 1):
            adjust(player(d, i), b, abs(s16(b)) & 0xFFFF)
            adjust(player(c, i), a, abs(s16(a)) & 0xFFFF)
    elif name == '10CA':
        a, b, c, d = args
        for i in range(FIRST, ALL_PLAYERS + 1):
            update(player(d, i), i)
            update(player(c, i), i)
    elif name == '0F7E':
        update(args[0], args[1])
    else:
        raise ValueError(name)
    return None, calls, bytes(rec), ds, bytes(rows15)
