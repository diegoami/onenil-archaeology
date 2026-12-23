"""T545 (F540): the instructions and data bytes the finding's reading rests on, as they stand in the committed listings."""
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# (listing, address, instruction as listed)
CITED = [
    # the order of the 22 records that may take the ball, and who may
    ('seg_0AB9_13', '7AF5', 'cmp byte ptr [0xcf53], 0'), ('seg_0AB9_13', '7B07', 'call 0x4dff'),
    ('seg_0AB9_13', '7B0A', 'cmp word ptr [bp - 4], 0x16'),
    ('seg_0AB9_04', '1FC0', 'cmp ax, word ptr [0xcf46]'),
    ('seg_0AB9_08', '4E35', 'call 0x47f1'), ('seg_0AB9_08', '4E55', 'call 0x4be5'),
    ('seg_0AB9_01', '0004', 'cmp word ptr [bp + 4], 1'), ('seg_0AB9_01', '000A', 'cmp word ptr [bp + 4], 0xc'),
    # the keeper (47F1): the bound against the keeper's rating, and the three ways the ball is stopped
    ('seg_0AB9_08', '492D', 'mov word ptr [bp - 4], 5'), ('seg_0AB9_08', '4948', 'mov al, byte ptr [di + 0xa9a]'),
    ('seg_0AB9_08', '495A', 'mov word ptr [bp - 6], ax'), ('seg_0AB9_08', '49CE', 'shl ax, 2'),
    ('seg_0AB9_08', '49F0', 'call 0x1ae2'), ('seg_0AB9_08', '4A27', 'call far 232A:076D'),
    ('seg_0AB9_08', '4A8D', 'call 0x474b'), ('seg_0AB9_08', '4A93', 'call 0x4794'),
    # the outfield player (4BE5): the ratings asked
    ('seg_0AB9_08', '4C54', 'call 0x1bd6'), ('seg_0AB9_08', '4CC8', 'call 0x1bd6'),
    ('seg_0AB9_08', '4D8B', 'mov al, byte ptr [di + 0xa9e]'), ('seg_0AB9_08', '4DF8', 'call 0x6f6e'),
    # the frame of the goal (46D4, 4665)
    ('seg_0AB9_08', '4709', 'cmp ax, 0x25'), ('seg_0AB9_08', '4717', 'cmp ax, 1'),
    ('seg_0AB9_07', '466E', 'mov al, byte ptr [di + 0xa98]'),
    # the shot (2CCD, 2625): the mark, the aim, the range and the straight ball
    ('seg_0AB9_05', '2D2C', 'call 0x1bd6'), ('seg_0AB9_05', '2D4E', 'push word ptr [0xd34]'),
    ('seg_0AB9_04', '266F', 'jle 0x26d3'), ('seg_0AB9_04', '26FE', 'jle 0x2765'),
    ('seg_0AB9_04', '270D', 'idiv cx'), ('seg_0AB9_04', '271C', 'jl 0x2765'), ('seg_0AB9_04', '272F', 'mov word ptr [0xcf4d], ax'),
    ('seg_0AB9_04', '27D0', 'mov cx, 3'), ('seg_0AB9_04', '27D9', 'call far 24BC:04C0'),
    # the arrival at the goal line (7423)
    ('seg_0AB9_12', '7445', 'dec word ptr es:[di + 0xb]'), ('seg_0AB9_12', '7507', 'cmp ax, 1'),
    ('seg_0AB9_12', '7534', 'call 0x54e2'), ('seg_0AB9_12', '7546', 'cmp ax, 0x26'),
    # the two terms of the rating that look at a side or a club
    ('seg_0AB9_03', '1BAE', 'cmp byte ptr [0xd29], 0'),
    ('seg_0AB9_21', 'E242', 'cmp al, 1'), ('seg_0AB9_21', 'E249', 'mov byte ptr [0xd29], al'),
]

# DS offset -> the byte values the finding quotes
DATA = {0x0A98: [12, 24], 0x0A9A: [1, 3], 0x0A9E: [7, 15], 0x0D34: [0, 38]}


def listing(name):
    path = ROOT / 'static/1-0-exe/code' / (name + '.asm')
    out = {}
    for line in path.read_text().splitlines():
        match = re.match(r'([0-9A-F]{4})  (?:[0-9A-F]{2} )+ +(\S.*)$', line)
        if match:
            out[match.group(1)] = ' '.join(match.group(2).split())
    return out


def data_bytes(lo, hi):
    spec = importlib.util.spec_from_file_location('t256_oracle', ROOT / 'runs/T256/oracle.py')
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)
    return list(module.data_bytes(lo, hi))


def problems(cited=None, data=None):
    out, cache = [], {}
    for name, address, text in cited or CITED:
        lines = cache.setdefault(name, listing(name))
        if lines.get(address) != ' '.join(text.split()):
            out.append(f'{name} {address}: {lines.get(address)!r}, not {text!r}')
    for offset, want in (data or DATA).items():
        got = data_bytes(offset, offset + len(want))
        if got != want:
            out.append(f'DS:{offset:04X}: {got}, not {want}')
    return out
