#!/usr/bin/env python3
"""T679: every place in the committed listing that can reach a player's flags byte, +0xB of the 15-byte record at
[DS:D7BE] (F674 item 5).

The table has one far pointer, DS:D7BE. This reads every instruction of `static/1-0-exe/code/` that names it
(117 `les di, [0xd7be]` and the allocator's `mov di, 0xd7be`) and follows each load through registers and bp
locals along the routine's branches: which offsets of a record are read or written through it, and which
pointers it hands to a routine (their offset tells which byte the callee can reach).

What this cannot see: code the listing did not decode, a pointer built from another block's by arithmetic, and a
callee that walks past the byte it was given. `runs/T679/observe.py`'s memory hook is the other side."""
import collections
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / 'static/1-0-exe/code'
LOAD = 'les di, ptr [0xd7be]'
SET, CLEAR, TEST, FILL, BLOCK = '232A:00D5', '232A:00F8', '24BC:0259', '24BC:0222', '1B55:08D9'


class Listing:
    def __init__(self):
        self.order, self.text, self.routine = [], {}, {}
        current = None
        for path in sorted(CODE.glob('*.asm')):
            seg = path.name.split('_')[1]
            for line in path.read_text().splitlines():
                if line.startswith('; ---- routine'):
                    current = line.split()[3]
                    continue
                m = re.match(r'^([0-9A-F]{4})  (.{16})(.*)$', line)
                if m:
                    a = (seg, int(m[1], 16))
                    self.order.append(a)
                    self.text[a] = m[3].strip()
                    self.routine[a] = current
        self.index = {a: i for i, a in enumerate(self.order)}
        self.next = {a: b for a, b in zip(self.order, self.order[1:]) if a[0] == b[0]}

    def name(self, a):
        return f'{a[0]}:{a[1]:04X}'

    def before(self, a, n=40):
        i = self.index[a]
        return [self.text[x] for x in reversed(self.order[max(0, i - n):i]) if x[0] == a[0]]

    def after(self, a, n):
        out = []
        while a in self.next and len(out) < n:
            a = self.next[a]
            out.append((a, self.text[a]))
        return out


def follow(listing, load):
    """The events of one load: {(address, kind, value)}; kind `access` (offset in the record, width, is a write),
    `push` (the offset the pointer handed on has), `stored` (kept outside the frame), `string`, `index`."""
    events = set()
    start = listing.next[load]
    work, seen = [(start, {'di': 0, 'es': 'T'})], set()
    while work:
        a, state = work.pop()
        key = (a, tuple(sorted(state.items(), key=str)))
        if key in seen or len(seen) > 4000:
            continue
        seen.add(key)
        if not any(v != 'T' for v in state.values()):
            continue
        state = dict(state)
        t = listing.text[a]
        mn = t.split(' ')[0]
        ops = [x.strip() for x in t[len(mn):].strip().split(',')]
        inner = [x.split('ptr ')[-1] for x in ops]
        for i, x in enumerate(ops):
            m = re.search(r'es:\[(.*)\]', x)
            if m and state.get('es') == 'T':
                parts = re.findall(r'[+-]?[^+-]+', m[1].replace(' ', ''))
                base = [p.lstrip('+') for p in parts if not re.match(r'^[+-]?(0x[0-9a-f]+|\d+)$', p)]
                disp = sum(int(p, 0) for p in parts if re.match(r'^[+-]?(0x[0-9a-f]+|\d+)$', p))
                if len(base) == 1 and isinstance(state.get(base[0]), int):
                    width = 4 if 'dword' in x else 2 if 'word' in x else 1
                    events.add((a, 'access', ((state[base[0]] + disp) % 15, width, i == 0 and mn not in ('cmp', 'test', 'push'))))
        if mn == 'jmp':
            if ops[0].startswith('0x'):
                work.append(((a[0], int(ops[0], 16)), state))
            continue
        if mn.startswith('j') or mn.startswith('loop'):
            work.append(((a[0], int(ops[0], 16)), dict(state)))
            if a in listing.next:
                work.append((listing.next[a], state))
            continue
        if mn in ('ret', 'retf', 'iret'):
            continue
        if mn == 'call':
            for k in ('ax', 'bx', 'cx', 'dx', 'di', 'si', 'es'):
                state.pop(k, None)
        elif mn == 'push':
            if isinstance(state.get(inner[0]), int):
                events.add((a, 'push', state[inner[0]] % 15))
        elif mn == 'les':
            state.pop('es', None)
            state.pop(ops[0], None)
            if isinstance(state.get(inner[1]), int):
                state[ops[0]], state['es'] = state[inner[1]], 'T'
        elif mn in ('mov', 'lea'):
            if not inner[0].startswith('es:'):
                value = state.get(inner[1])
                if inner[0] in ('al', 'ah', 'bl', 'bh', 'cl', 'ch', 'dl', 'dh'):
                    state.pop(inner[0][0] + 'x', None)
                elif value is not None:
                    state[inner[0]] = value
                    if isinstance(value, int) and inner[0].startswith('[') and 'bp' not in inner[0]:
                        events.add((a, 'stored', inner[0]))
                else:
                    state.pop(inner[0], None)
        elif mn in ('add', 'sub'):
            if isinstance(state.get(ops[0]), int):
                if re.match(r'^(0x[0-9a-f]+|\d+)$', ops[1]):
                    k = int(ops[1], 0)
                    k = k if k < 0x8000 else k - 0x10000
                    state[ops[0]] += k if mn == 'add' else -k
                else:                                   # the record index: player * 15
                    events.add((a, 'index', ops[1]))
        elif mn == 'pop':
            state.pop(ops[0], None)
        elif mn.startswith('rep') or mn in ('stosb', 'stosw', 'movsb', 'movsw', 'lodsb'):
            if isinstance(state.get('di'), int) or isinstance(state.get('si'), int):
                events.add((a, 'string', mn))
        elif mn in ('inc', 'dec') and isinstance(state.get(ops[0]), int):
            state[ops[0]] += 1 if mn == 'inc' else -1
        elif mn in ('xor', 'and', 'or', 'shl', 'shr', 'neg', 'imul', 'mul', 'div', 'idiv', 'cwd', 'cwde', 'cbw', 'inc', 'dec'):
            state.pop(ops[0] or 'ax', None)
            if mn in ('mul', 'imul', 'div', 'idiv') and len(ops) == 1:
                state.pop('ax', None)
                state.pop('dx', None)
        if a in listing.next:
            work.append((listing.next[a], state))
    return events


def pushed_bit(texts):
    """The bit number pushed last before `texts[0]`, going back: an immediate, or `argument`."""
    for t in texts:
        if re.match(r'^push (0x[0-9a-f]+|\d+)$', t):
            return int(t.split()[1], 0)
        if t.startswith('push word ptr [bp +'):
            return 'argument'
    return None


def survey(listing=None):
    """{'loads', 'names' (every instruction naming the pointer), 'reads', 'bit_ops', 'whole', 'writes_direct',
    'other_offsets', 'escapes'}; sites are 'SEG:OFF', routines too."""
    L = listing or Listing()
    names = [a for a in L.order if re.search(r'\b0xd7be\b|\b0xd7c0\b', L.text[a])]
    loads = [a for a in names if L.text[a] == LOAD]
    reads, bit_ops, whole, direct, offsets, escapes = {}, {}, {}, set(), collections.Counter(), set()
    for load in loads:
        for a, kind, value in follow(L, load):
            site, routine = L.name(a), L.routine[a]
            if kind == 'access':
                offset, width, write = value
                if offset <= 11 < offset + width:
                    if write:
                        direct.add((site, routine))
                    else:
                        reads[site] = (routine, pushed_bit(L.before(a)))
            elif kind == 'push':
                offsets[value] += 1
                call = next(((x, t) for x, t in L.after(a, 8) if t.startswith('call')), None)
                target = call[1].split()[-1] if call else None
                if value == 11:
                    op = {SET: 'set', CLEAR: 'clear', TEST: 'test'}.get(target, target)
                    bit = pushed_bit([t for t in L.before(a) if t not in ('push es', 'push di')])
                    bit_ops[L.name(call[0])] = (routine, op, bit)
                elif value == 0:
                    far = [t for _, t in L.after(a, 4) if t.startswith('call')]
                    near = far[0].split()[-1] if far else None
                    if near == FILL:
                        whole[L.name(call[0])] = (routine, 'fill 15 bytes with 0')
                    elif routine == '1B55:091D':
                        whole[site] = (routine, 'block read or written (the save)')
                    else:
                        whole[site] = (routine, f'pointer to the record to {near}')
            elif kind in ('stored', 'string'):
                escapes.add((site, routine, kind))
    return {'loads': [L.name(a) for a in loads], 'names': [(L.name(a), L.text[a]) for a in names], 'reads': reads,
            'bit_ops': bit_ops, 'whole': whole, 'writes_direct': sorted(direct),
            'other_offsets': dict(offsets), 'escapes': sorted(escapes)}


if __name__ == '__main__':
    result = survey()
    print(len(result['loads']), 'loads')
    for key in ('reads', 'bit_ops', 'whole'):
        print(key)
        for site, value in sorted(result[key].items()):
            print('  ', site, value)
    print(result['writes_direct'], result['other_offsets'], result['escapes'])
