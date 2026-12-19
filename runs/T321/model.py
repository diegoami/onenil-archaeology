"""T321: the rule of the weekly job offers to human managers `01EF:3A66` (a model, checked against the routine's machine code).

A routine is `rule(name, args, st, script)`: `args` () for `3A66`, `st` the state {'ds': the 64 KiB data segment, 'regions': {'table': the bytes `DS:D7D2` points at, 'teams': those `DS:D7C2` points at, 'cls': those `DS:DCC8`
points at}}, `script` {stub: [answers]} for what the routine calls and the model does not compute: `24BC:0D1C(n)` (the draw: the low byte of the answer), `24BC:0D01(n)`, `1B55:6C6B`, `0EA2`, `1EF4`, `0EE3`, `232A:052F`,
`26C9:0A12`, `0D94`, `232A:0795` and `099B` (a key: the next scripted byte goes to `DS:DE88`). The callees `3622`, `39F7` and `3A21` are F271's rule (`runs/T276/model.py`), `38C0` (F255) is a stub that records its two
words. It returns (None, the calls made in order, the state after); the value is `'loops'` when the routine never returns.
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('t321_t276_model', HERE.parent / 'T276' / 'model.py')
CAREER = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = CAREER
spec.loader.exec_module(CAREER)

TABLE = 0xD7D2                                # the far pointer to the job table: byte 0 the week-like limit, byte 3 the count of managers, words at 2 i + 3 their clubs, bytes at 0x18 + i their offers
CLASSES = 0xDCC8                              # the far pointer to the clubs' 4-byte records (byte 2: the class)
HELD = 0xDCB9                                 # DS:DCB9 + i: a byte for manager i (non-zero: the first draw is skipped)
LIMIT_HIGH = 0x37                             # byte 0 of the table at or above this: no offers
LIMIT_LOW = 6                                 # byte 0 of the table at or below this: no second draw
FIRST_DRAW = 5                                # `0D1C(5)`
SECOND_BASE = 0xB0 + 0x20                     # `0D1C(0xB0 - class + 0x20)`
OFFER = 0x18                                  # table byte 0x18 + i: the club offered to manager i
CLASS_AT, CLUB_SIZE = 2, 4
TABLE_WORDS = 3                               # table word 2 i + 3


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, st, script):
    if name != '3A66':
        raise KeyError(name)
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def sub(routine, *sub_args):
        """A callee of F271: its rule on the current state and the answers left; what it asked is taken off the answers."""
        nonlocal ds, reg
        value, c, out = CAREER.rule(routine, list(sub_args), {'ds': bytes(ds), 'regions': {k: bytes(v) for k, v in reg.items()}}, {k: list(v) for k, v in queue.items()})
        for call in c:
            if queue.get(call[0]):
                queue[call[0]].pop(0)
        calls.extend(c)
        if value == 'loops':
            return 'loops'
        ds, reg = bytearray(out['ds']), {k: bytearray(v) for k, v in out['regions'].items()}
        return value

    table = u16(ds, TABLE)
    count = reg['table'][table + 3]
    for i in range(1, count + 1):
        at = table + OFFER + i
        if reg['table'][at]:
            value = sub('3A21', i, 0)
            if value == 'loops':
                return 'loops', None, None
            if value & 0xFF:
                calls.append(('38C0', i, reg['table'][at]))
            reg['table'][at] = 0
            continue
        if reg['table'][table] >= LIMIT_HIGH:
            continue
        offer = False
        if ds[HELD + i] == 0:
            offer = bool(ask('0D1C', FIRST_DRAW) & 0xFF)
        if not offer:
            if reg['table'][table] <= LIMIT_LOW:
                continue
            club = u16(reg['table'], table + 2 * i + TABLE_WORDS)
            cls = reg['cls'][(u16(ds, CLASSES) + ((club << 2) & 0xFFFF) + CLASS_AT) & 0xFFFF]
            offer = bool(ask('0D1C', (SECOND_BASE - cls) & 0xFFFF) & 0xFF)
        if offer:
            value = sub('3622', i)
            if value == 'loops':
                return 'loops', None, None
            reg['table'][at] = value & 0xFF
            if reg['table'][at]:
                if sub('39F7', i, 0) == 'loops':
                    return 'loops', None, None
    return None, calls, {'ds': ds, 'regions': reg}
