#!/usr/bin/env python3
"""T646 (F641): watch week 1 of the shipped save in the oracle and compare the match view with F638's model.

    python3 runs/T646/capture.py [--out DIR] [--stop-ticks N]     holds .cache/capture.lock; about three hours
    python3 runs/T646/capture.py --card NAME --run N --out DIR     a later save's week (runs/T494), stopped at the tick
                                                                   after its first card (`--lock-held`: a parent holds
                                                                   the lock)

Observe only: the save's Watch match is on already, so nothing is set; the week's keys are those `match.Week` gives
(the recorded week, `runs/T160/chain-r0001.jsonl`); no byte of the guest's memory is written. Hooks at the entry and
the return of each drawing routine read the screen's cells (with where each came from) and the values the routine
draws from; `replay.py` does the same call by F638's model, on every call of the match. The windows kept are written
to `window-<kind>-r000N.json` as soon as their tick ends, the totals to `summary-r000N.json` (append-only).

A cell of a stored screen is never written out (rule 14): the origin of every byte written into the screen and the
view's buffers is tracked as in `runs/T643/oracle.py`; and a printed cell that equals a loaded stored screen's cell at
the same place (a blank apart) is left out as `S` and counted."""
import argparse
import collections
import fcntl
import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


REPLAY = _load('t646_replay', HERE / 'replay.py')
CHECK = _load('t646_t643_check', ROOT / 'runs/T643/check.py')
ORACLE643, DATA = CHECK.ORACLE, CHECK.DATA
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
RECORDED = {'draws': 176134, 'image_sha256': 'f3aa2e4f076891fca47ca686664502a0f69ed79bdd67de0910bf0ed932225e29'}

# routine: (entry, its return instruction, far)
DRAWING = {'DA41': ('0AB9:DA41', '0AB9:DB5E', False), '6E28': ('0AB9:6E28', '0AB9:6F6B', True),
           '0A16': ('1998:0A16', '1998:0B3C', True), '087B': ('1998:087B', '1998:093C', True),
           '09A3': ('1998:09A3', '1998:09E6', True), '093F': ('1998:093F', '1998:0984', True),
           '0F94': ('0AB9:0F94', '0AB9:0FFD', False), '02DF': ('1998:02DF', '1998:0335', True),
           '00D6': ('0AB9:00D6', '0AB9:0140', False), '78B7': ('0AB9:78B7', '0AB9:79EC', False)}
OBSERVED = {'033E': ('0AB9:033E', '0AB9:03BA'), '760C': ('0AB9:760C', '0AB9:770D')}
TICK = '0AB9:7A02'
TABLES = ((0x0382, 68 * 21), (0x08DC, 10 * 8 + 58), (0x095A, 16), (0x096A, 6), (0x0D2E, 8), (0x0D56, 2), (0x0D70, 2),
          (0x8716, 32), (0xA338, 2), (0x0B18, 22), (0x0CDE, 2), (0x63E2, 2), (0x19DE, 2))


def signed(b):
    return b - 256 if b > 127 else b


def signed16(w):
    return w - 65536 if w > 32767 else w


class Done(Exception):
    pass


class Recorder:
    def __init__(self, o, out, run, stop_ticks):
        import unicorn
        from unicorn import x86_const as X
        self.X = X
        self.o, self.g, self.w, self.out, self.run, self.stop_ticks = o, o.w.g, o.w, out, run, stop_ticks
        g = self.g
        self.stored_cells = {at: [c for c, _, _ in ORACLE643.walk_block(DATA, at)[2]] for at in REPLAY.VIEW}
        self.model = REPLAY.Model(DATA, self.stored_cells)
        self.product = REPLAY.Model(DATA, self.stored_cells, speed=REPLAY.speed_product)
        self.product_count = collections.Counter()
        self.bases = {name: g.far(off) for name, off in
                      (('screen', 0xDD58), ('background', 0xD092), ('back', 0xDD5C), ('saved', 0xDD60))}
        assert len(set(self.bases.values())) == 4
        self.screen_base, self.bg_base = self.bases['screen'], self.bases['background']
        self.origin = {base: bytearray(4000) for base in self.bases.values()}
        self.decoder = (g.lin('24BC:0000'), g.lin('24BC:0057'))
        self.dirty, self.bg_dirty = set(range(2000)), set(range(2000))
        self.sym, self.bg = REPLAY.empty(), REPLAY.empty()
        self.stored_at = collections.defaultdict(set)      # cell -> the pairs loaded stored screens hold there
        self.loaded = set()
        self.guarded = collections.Counter()
        self.depth = None                                   # the drawing call running
        self.writers = collections.Counter()                # writers of the screen outside the drawing calls
        self.tick = 0
        self.buffer, self.observed = [], {}
        self.start = None
        self.last = bytes(self.sym)
        self.calls, self.mismatch_count, self.mismatches = collections.Counter(), collections.Counter(), []
        self.between_cells, self.between_calls = 0, 0
        self.between_first = []
        self.kept, self.triggers = {}, collections.Counter()
        self.goal_next = 0
        self.started = time.time()
        self.only, self.stop_after = None, 0
        for base in self.bases.values():
            g.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, self.write, None, base, base + 3999)
        g.code_hook('232A:052F', self.load_block)
        for name, (entry, leave, far) in DRAWING.items():
            g.code_hook(entry, lambda g, name=name, far=far: self.enter(name, far))
            g.code_hook(leave, lambda g, name=name: self.leave(name))
        for name, (entry, leave) in OBSERVED.items():
            g.code_hook(entry, lambda g, name=name: self.observe_in(name))
            g.code_hook(leave, lambda g, name=name: self.observe_out(name))
        self.label = None
        g.code_hook('0AB9:DB0E', self.read_label)
        g.code_hook(TICK, self.new_tick)
        g.code_hook('0AB9:EBE2', lambda g: self.end_of_match())
        self.ended = False

    # -- memory ------------------------------------------------------------------------------------------------------
    def rd(self, off, n=1):
        return self.g.rd(off, n)

    def m(self, linear, n):
        return self.g.mem(linear, n)

    def position(self, linear):
        a, b = self.m(linear, 2)
        return [signed(a), signed(b)]

    def club_string(self, side):
        club = self.rd(0xD6E6 if side else 0xD6E4, 1)
        raw = self.m(self.g.far(0xD7B2) + 16 * club - 16, 16)
        return raw[1:1 + raw[0]].decode('cp437')

    def player_name(self, p):
        offsets, names = self.g.far(0xD7A6), self.g.far(0xD7A2)
        a, b = self.g.word_at(offsets + 2 * p), self.g.word_at(offsets + 2 * p + 2)
        return self.m(names + a, max(0, min(b - a, 24))).decode('cp437')

    def player_of(self, side, place):
        club = self.rd(0xD6E6 if side else 0xD6E4, 1)
        return 0 if not place else self.g.word_at(self.g.far(0xD7C2) + 62 * (club - 1) + 2 * (place - 1))

    def first_half(self):
        return self.rd(0xD0AE, 2) > signed(self.rd(0xD0AC))

    def ball(self, at):
        return {'position': self.position(at), 'previous': self.position(at + 2), 'airborne': self.m(at + 0xE, 1)[0],
                'vx': signed16(self.g.word_at(at + 7)), 'vy': signed16(self.g.word_at(at + 9)),
                't': self.g.word_at(at + 0xB)}

    def mark(self, at):
        return {'position': self.position(at), 'previous': self.position(at + 2), 'glyph': list(self.m(at + 4, 2))}

    def arg(self, offset):
        return self.g.stack_word(offset)

    def pointer(self):
        return self.arg(6) * 16 + self.arg(4)

    # -- the screen's cells and where they came from ------------------------------------------------------------------
    def write(self, uc, access, address, size, value, _):
        X = self.X
        pc = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP)
        base = next(b for b in self.origin if b <= address < b + 4000)
        k = address - base
        code = bytes(uc.mem_read(pc, 2))
        if self.decoder[0] <= pc <= self.decoder[1]:
            origin = [2] * size
        elif code[0] in (0xA4, 0xA5) or (code[0] in (0xF2, 0xF3) and code[1] in (0xA4, 0xA5)):
            source = uc.reg_read(X.UC_X86_REG_DS) * 16 + uc.reg_read(X.UC_X86_REG_SI)
            from_ = next((b for b in self.origin if b <= source < b + 4000), None)
            # a string the printers build lies on the stack or in the data segment; any other source that is not
            # tracked (a buffer on the heap) is unknown
            text = any(0 <= source - segment < 0x10000
                       for segment in (uc.reg_read(X.UC_X86_REG_SS) * 16, self.g.DS * 16))
            origin = [self.origin[from_][source - from_ + j] if from_ is not None and source - from_ + j < 4000
                      else 1 if text else 0 for j in range(size)]
        else:
            origin = [1] * size
            if size == 2 and base == self.screen_base and k < 3999 \
                    and int.from_bytes(uc.mem_read(self.bg_base + k, 2), 'little') == value & 0xFFFF:
                origin = [self.origin[self.bg_base][k + j] for j in range(size)]
        for j in range(size):
            if k + j < 4000:
                self.origin[base][k + j] = origin[j]
        if base == self.screen_base:
            self.dirty.update({k // 2, min(k + size - 1, 3999) // 2})
            if self.depth is None:
                self.writers[self.g.image_address(uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP))] += 1
        elif base == self.bg_base:
            self.bg_dirty.update({k // 2, min(k + size - 1, 3999) // 2})

    def load_block(self, g):
        offset, segment = self.arg(8), self.arg(10)
        if segment != g.DS or offset in self.loaded:
            return
        self.loaded.add(offset)
        ds = g.mem(g.DS * 16, 0x10000)
        for cell, code, attribute in ORACLE643.walk_block(ds, offset)[2]:
            if 0 <= cell < 2000:
                self.stored_at[cell].add(bytes([code, attribute]))

    def cell_token(self, i, base):
        value = self.m(base + 2 * i, 2)
        char_from, attribute_from = self.origin[base][2 * i], self.origin[base][2 * i + 1]
        if char_from == 1:
            if value[0] not in (0, 32) and value in self.stored_at[i]:
                self.guarded[i] += 1
                return REPLAY.S
            return value
        if char_from == 2 and attribute_from == 2:
            if base == self.bg_base:
                return REPLAY.B
            same = value == self.m(self.bg_base + 2 * i, 2) and self.origin[self.bg_base][2 * i] == 2
            return REPLAY.B if same else REPLAY.S
        return REPLAY.S

    def sync(self):
        if self.bg_dirty:
            for i in self.bg_dirty:
                self.bg[2 * i:2 * i + 2] = self.cell_token(i, self.bg_base)
            self.dirty.update(self.bg_dirty)
            self.bg_dirty = set()
        for i in self.dirty:
            self.sym[2 * i:2 * i + 2] = self.cell_token(i, self.screen_base)
        self.dirty = set()
        return bytes(self.sym)

    # -- the calls ------------------------------------------------------------------------------------------------
    def memory(self, name):
        g = self.g
        if name == 'DA41':
            clubs = [self.rd(0xD6E4), self.rd(0xD6E6)]
            colours = [list(self.m(g.DS * 16 + 0xDA93 + 3 * c, 3)) for c in clubs]
            outfield, keeper = REPLAY.MODEL.shirts(*colours)
            return {'clubs': clubs, 'colours': colours, 'names': [self.club_string(0), self.club_string(1)],
                    'outfield': outfield, 'keeper': keeper, 'goals': [self.rd(0xD0C4), self.rd(0xD0C5)],
                    'attendance': int.from_bytes(self.m(g.DS * 16 + 0xD6E8, 4), 'little', signed=True),
                    'attributes_in_memory': list(self.m(g.DS * 16 + 0xD0C8, 4))}
        if name == '6E28':
            at = self.pointer()
            number = g.word_at(at + 0xE)
            return {'player': {'slot': self.m(at + 7, 1)[0], 'position': self.position(at),
                               'previous': self.position(at + 2), 'toggle': self.m(at + 6, 1)[0],
                               'heading': self.m(at + 0x10, 1)[0],
                               'role': self.m(g.far(0xD7BA) + 8 * number + 6, 1)[0]},
                    'style': self.m(g.far(0xD0C0), 1)[0], 'first_half': self.first_half(),
                    'carrier': self.rd(0xD09F), 'loose': self.rd(0xCF53), 'ball': self.ball(g.DS * 16 + 0xCF46),
                    'outfield': [self.rd(0xD0C8), self.rd(0xD0C9)], 'keeper': [self.rd(0xD0CA), self.rd(0xD0CB)],
                    '_at': at}
        if name == '0A16':
            return {'ball': self.ball(self.pointer()), '_at': self.pointer()}
        if name == '087B':
            at = self.pointer()
            return {'mark': self.mark(at), 'record': at - g.DS * 16, '_at': at}
        if name == '09A3':
            at = self.pointer()
            position, shape = self.arg(8), self.arg(10)
            return {'mark': self.mark(at), 'position': [signed(position & 255), signed(position >> 8)],
                    'shape': [shape & 255, shape >> 8], 'd074': self.rd(0xD074), '_at': at}
        if name == '093F':
            at = self.pointer()
            return {'mark': self.mark(at), 'record': at - g.DS * 16, 'd074': self.rd(0xD074), '_at': at}
        if name == '0F94':
            code, second, actor, side = (self.arg(o) & 255 for o in (2, 4, 6, 8))
            entry = [code, self.player_of(side, actor), self.player_of(side, second), side]
            index = self.rd(0x0380, 2)
            ring = {}
            for at in (index, index - 1, index - 2, index % 1700 + 1):
                if at > 0:
                    raw = self.m(g.DS * 16 + 0xA52A + 6 * at, 6)
                    ring[str(at)] = None if raw[0] == 0xFF else [
                        raw[0], int.from_bytes(raw[1:3], 'little'), int.from_bytes(raw[3:5], 'little'), raw[5]]
            players = {p for e in [entry, *ring.values()] if e for p in (e[1], e[2])}
            return {'index': index, 'ring': ring, 'entry': entry,
                    'names': {str(p): self.player_name(p) for p in sorted(players)},
                    'outfield': [self.rd(0xD0C8), self.rd(0xD0C9)]}
        if name == '02DF':
            return {'goals': [self.rd(0xD0C4), self.rd(0xD0C5)]}
        if name == '00D6':
            return {'value': self.arg(4), 'left': self.rd(0xD0AE, 2), 'added': self.rd(0xD0B4, 2)}
        return {'n': self.m(g.far(0xD7D2) + 2, 1)[0]}

    def after(self, name, mem):
        g = self.g
        if name == '6E28':
            at = mem['_at']
            return {'toggle': self.m(at + 6, 1)[0], 'previous': self.position(at + 2),
                    'ball_position': self.position(g.DS * 16 + 0xCF46), 'ball_previous': self.position(g.DS * 16 + 0xCF48)}
        if name == '0A16':
            return {'ball_previous': self.position(mem['_at'] + 2)}
        if name == '087B':
            return {'previous': self.position(mem['_at'] + 2)}
        if name in ('09A3', '093F'):
            return {'position': self.position(mem['_at']), 'previous': self.position(mem['_at'] + 2)}
        if name == '0F94':
            return {'index': self.rd(0x0380, 2)}
        return None

    def read_label(self, g):
        at = g.reg('ss') * 16 + ((g.reg('bp') - 0x202) & 0xFFFF)
        self.label = self.m(at + 1, self.m(at, 1)[0]).decode('cp437')

    def enter(self, name, far):
        if self.depth is not None:
            return
        now = self.sync()
        between = REPLAY.differences(self.last, now)
        if self.start is None:
            if name != 'DA41':
                return
            # the screen before `DA41` is another screen (the team's), not kept: the window starts from `S` cells
            self.start = {'screen': REPLAY.packed(REPLAY.empty()), 'background': REPLAY.packed(REPLAY.empty())}
            between = []
            now = bytes(REPLAY.empty())
        if between:
            self.between_calls += 1
            self.between_cells += len(between)
            if len(self.between_first) < 60:
                self.between_first.append([self.tick, name, len(between), self.w.draws])
        ip = self.arg(0)
        caller = self.g.image_address(self.arg(2) if far else self.g.reg('cs'), ip)
        self.depth = (name, caller, between, now, self.memory(name))

    def leave(self, name):
        if self.depth is None or self.depth[0] != name:
            return
        _, caller, between, before, mem = self.depth
        self.depth = None
        now = self.sync()
        self.calls[name] += 1
        entry = {'f': name, 'from': caller, 'tick': self.tick}
        if between:
            entry['between'] = between
        clean = {k: v for k, v in mem.items() if k != '_at'}
        if name == 'DA41':
            clean['label'] = self.label
            drawn = self.model.board(clean)
            left, expected = None, None
            wrong = REPLAY.differences(bytes(drawn), bytes(self.bg))
            entry['background'] = REPLAY.packed(self.bg)
            now = before                  # `DA41` writes the view's buffers; the screen is copied after it
        else:
            drawn, expected = self.model.apply(name, clean, bytearray(before), bytearray(self.bg))
            left = self.after(name, mem)
            wrong = REPLAY.differences(bytes(drawn), now)
            entry['diff'] = REPLAY.differences(before, now)
        entry['m'] = clean
        if left is not None:
            entry['after'] = left
        state_wrong = expected is not None and expected != left
        if name != 'DA41':                    # the same call with the speed `0B3F` computes (F641)
            again, expected_again = self.product.apply(name, clean, bytearray(before), bytearray(self.bg))
            if bytes(again) != now or (expected_again is not None and expected_again != left):
                self.product_count[name] += 1
                entry['mismatch_product'] = True
        if wrong or state_wrong:
            self.mismatch_count[name] += 1
            if len(self.mismatches) < 40:
                self.mismatches.append({'f': name, 'from': caller, 'tick': self.tick,
                                        'cells_model_against_original': wrong[:60], 'cells': len(wrong),
                                        'memory_after': left, 'model_after': expected, 'm': clean})
            entry['mismatch'] = True
        self.buffer.append(entry)
        self.last = now

    def observe_in(self, name):
        g = self.g
        if name == '033E':
            carrier = self.rd(0xD09F)
            slot = DATA[0x0D56 + (carrier < 12)] + 1
            at = g.DS * 16 + 0xCCEF + 25 * slot
            mem = {'officials': [self.mark(g.DS * 16 + 0xCF2E + 7 * i) for i in range(3)],
                   'keeper': {'slot': slot, 'toggle': self.m(at + 6, 1)[0]}, 'first_half': self.first_half()}
        else:
            mem = {'columns': {str(s): signed(self.rd(0xCCEF + 25 * s + 1)) for s in range(1, 23)},
                   'first_half': self.first_half()}
        self.observed[name] = mem

    def observe_out(self, name):
        mem = self.observed.pop(name, None)
        if mem is None or self.start is None:
            return
        g = self.g
        if name == '033E':
            left = {'glyphs': [list(self.m(g.DS * 16 + 0xCF32 + 7 * i, 2)) for i in range(3)],
                    'toggle': self.rd(0xCCEF + 25 * mem['keeper']['slot'] + 6)}
            expected = self.model.official_glyphs(mem)
        else:
            left = {'columns': [signed(self.rd(0xCF2F + 7 * i)) for i in range(2)]}
            expected = self.model.linesmen(mem)
        self.calls[name] += 1
        entry = {'f': name, 'tick': self.tick, 'm': mem, 'after': left}
        if expected != left:
            self.mismatch_count[name] += 1
            if len(self.mismatches) < 40:
                self.mismatches.append({'f': name, 'tick': self.tick, 'memory_after': left, 'model_after': expected, 'm': mem})
            entry['mismatch'] = True
        self.buffer.append(entry)

    # -- the windows ------------------------------------------------------------------------------------------------
    def wanted(self):
        """The kinds of window the ticks in the buffer answer for, those not kept yet."""
        calls = self.buffer
        says = [c['m']['entry'][0] for c in calls if c['f'] == '0F94']
        shapes = [tuple(c['m']['shape']) for c in calls if c['f'] == '09A3']
        found = {
            'commentary': bool(says),
            'goal': any(c['f'] == '02DF' for c in calls),
            'yellow': (0xFE, 0x0E) in shapes, 'red': (0xFE, 0x0C) in shapes,
            'flag': (0xAF, 0x0E) in shapes or (0xAE, 0x0E) in shapes,
            'added': any(c['f'] == '00D6' and c['m']['value'] == 0 for c in calls),
            'half-time': 64 in says, 'full-time': 63 in says,
            'loose': any(c['f'] == '0A16' and c['from'] == '0AB9:748B' for c in calls),
            'keeper': any(c['f'] == '6E28' and c['m']['carrier'] == c['m']['player']['slot'] and c['m']['carrier'] in (1, 12)
                          and not c['m']['loose'] for c in calls),
            'second-half': any(c['f'] == '6E28' and not c['m']['first_half'] for c in calls),
            'clock': any(c['f'] == '00D6' for c in calls),
            'ball-in-air': any(c['f'] == '0A16' and c['m']['ball']['airborne']
                               and REPLAY.speed_product(c['m']['ball']) > 2 for c in calls),
            'mismatch': any(c.get('mismatch') for c in calls),
            'mismatch-product': any(c.get('mismatch_product') for c in calls),
        }
        for kind, yes in found.items():
            if yes:
                self.triggers[kind] += 1
        if self.only:
            out = [kind for kind in self.only if found[kind] and kind not in self.kept]
            if self.stop_after and not out:
                out.append('after-card')
            elif out and not self.stop_after:
                self.stop_after = self.tick + 1
            return [k for k in out if k not in self.kept]
        out = [kind for kind, yes in found.items() if yes and kind not in self.kept]
        if self.goal_next and 'goal' not in out:
            out.append('after-goal')
        self.goal_next = int('goal' in out)
        if found['added'] and 'added' in self.kept:
            out.append('added-again')
        return [k for k in out if k not in self.kept]

    def keep(self, kinds):
        name = kinds[0]
        for kind in kinds:
            self.kept[kind] = f'window-{name}-r{self.run:04d}.json'
        head = {'task': 'T646', 'edition': '96', 'run': self.run, 'window': name, 'kinds': kinds,
                'ticks': [self.buffer[0]['tick'], self.buffer[-1]['tick']], 'draws_at_end': self.w.draws,
                'screen': self.start['screen'], 'background': self.start['background']}
        text = json.dumps(head, separators=(',', ':'))[:-1] + ',"calls":[\n' + \
            ',\n'.join(json.dumps(c, separators=(',', ':')) for c in self.buffer) + '\n]}\n'
        with open(self.out / f'window-{name}-r{self.run:04d}.json', 'x') as f:
            f.write(text)
        print(f'window {name} {kinds} ticks {head["ticks"]} draws {self.w.draws} {len(self.buffer)} calls '
              f'{len(text):,} bytes, {round(time.time() - self.started)} s', flush=True)

    def flush(self):
        if not self.buffer or self.start is None:
            return
        kinds = self.wanted()
        if kinds:
            self.keep(kinds)
        self.buffer = []
        self.start = {'screen': REPLAY.packed(self.last), 'background': REPLAY.packed(self.bg)}

    def new_tick(self, g):
        if self.ended:
            return
        # the kick-off window holds everything from `DA41` to the end of the third tick
        if 'kick-off' not in self.kept:
            if self.tick == 3 and self.buffer:
                self.kept['kick-off'] = None
                self.keep(['kick-off'])
                del self.kept['kick-off']
                self.kept['kick-off'] = f'window-kick-off-r{self.run:04d}.json'
                self.buffer = []
                self.start = {'screen': REPLAY.packed(self.last), 'background': REPLAY.packed(self.bg)}
        else:
            self.flush()
        self.tick += 1
        if self.tick % 100 == 0:
            print(f'tick {self.tick} draws {self.w.draws} clock {self.rd(0xD0AE, 2)}+{self.rd(0xD0B4, 2)} calls '
                  f'{sum(self.calls.values())} mismatches {dict(self.mismatch_count)} product {dict(self.product_count)} between {self.between_calls} '
                  f'{round(time.time() - self.started)} s', flush=True)
        if self.stop_ticks and self.tick > self.stop_ticks or self.stop_after and self.tick > self.stop_after + 1:
            raise Done

    def end_of_match(self):
        if not self.ended:
            self.flush()
            self.ended = True

    def totals(self):
        live = self.g.mem(self.g.DS * 16, 0x10000)
        return {'calls': dict(self.calls), 'ticks': self.tick, 'mismatches_by_routine': dict(self.mismatch_count),
 'mismatches_with_the_product': dict(self.product_count),
                'first_mismatches': self.mismatches, 'calls_with_cells_changed_between': self.between_calls,
                'cells_changed_between': self.between_cells, 'first_changes_between': self.between_first,
                'screen_writers_outside_the_drawing_calls': dict(self.writers.most_common(40)),
                'ticks_by_kind': dict(self.triggers), 'windows': {k: v for k, v in self.kept.items() if v},
                'cells_left_out_by_the_guard': {str(k): v for k, v in sorted(self.guarded.items())},
                'tables_equal_the_listing': all(live[a:a + n] == bytes(DATA[a:a + n]) for a, n in TABLES),
                'view_screens': [CHECK.stored_screen(at) for at in REPLAY.VIEW],
                'view_screens_in_memory_equal': all(
                    live[s['ds']:s['ds'] + s['length']] == bytes(DATA[s['ds']:s['ds'] + s['length']])
                    for s in (CHECK.stored_screen(at) for at in REPLAY.VIEW)),
                'seconds': round(time.time() - self.started)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(HERE))
    ap.add_argument('--stop-ticks', type=int, default=0, help='stop after this tick (a trial)')
    ap.add_argument('--card', help='a save of .cache/saves whose week runs/T494 recorded')
    ap.add_argument('--run', type=int, default=0)
    ap.add_argument('--lock-held', action='store_true')
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if not args.lock_held:
        lock = open(ROOT / '.cache/capture.lock', 'w')
        fcntl.flock(lock, fcntl.LOCK_EX)
    import oracle
    rows = None
    if args.card:
        sys.path.insert(0, str(ROOT / 'runs/T478'))
        import configuration as cfg
        import shots
        raw = (ROOT / '.cache/saves' / args.card / 'SAVE1.1-0').read_bytes()
        o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')     # loaded as runs/T494/match.py loads it
        cfg.set_watch(o, 1)
        rows = shots.install(o.w, {}, {})
        watch = 1
    else:
        raw = SAVE.read_bytes()
        o = oracle.Oracle(raw)
        watch = o.image()[_load('t646_cfg', ROOT / 'runtime/emul/configuration.py').WATCH]
        assert watch == 1, 'the save has Watch match off'
    run = args.run or 1
    while (out / f'summary-r{run:04d}.json').exists() or (out / f'window-kick-off-r{run:04d}.json').exists():
        run += 1
    recorder = Recorder(o, out, run, args.stop_ticks)
    if args.card:
        recorder.only, recorder.kept['kick-off'] = ('yellow', 'red'), None
    events_at_start, draws_at_start = len(o.w.events), o.w.draws
    stopped, info = None, None
    try:
        _, info = o.week()
    except Done:
        stopped = f'after tick {args.stop_ticks}'
    except Exception as error:
        stopped = f'{type(error).__name__}: {error}'
    if recorder.g.error is not None:
        stopped = f'{type(recorder.g.error).__name__}: {recorder.g.error}'
    draws = [[e['n'], e['callers'][:4]] for e in o.w.events[events_at_start:] if e['kind'] == 'draw']
    summary = {'task': 'T646', 'edition': '96', 'run': run, 'save_sha256': hashlib.sha256(raw).hexdigest(),
               'watch_match': watch, 'week': 1, 'stopped': stopped, 'draws': len(draws),
               'draws_sha256': hashlib.sha256(json.dumps(draws, separators=(',', ':')).encode()).hexdigest(),
               'recorded_week': RECORDED}
    if info:
        summary.update(image_sha256=info['image_sha256'], result=info['result'], key_waits=info['key_waits'],
                       actions=info['actions'], unsupported=info['unsupported'],
                       equals_the_recorded_week=(info['draws'] == RECORDED['draws']
                                                 and info['image_sha256'] == RECORDED['image_sha256']))
    if args.card:
        screens, count = [], 0
        for e in o.w.events[events_at_start:]:
            if e['kind'] == 'draw':
                count += 1
            elif e['kind'] == 'screen':
                screens.append([count, e.get('action'), e['digest']])
        summary.update(save=args.card, week=None, recorded_week=f'runs/T494/match-{args.card}-r0001.json',
                       rows=[dict(r, draw=r['draw'] - draws_at_start) for r in rows], screens=screens)
    summary.update(recorder.totals())
    with open(out / f'summary-r{run:04d}.json', 'x') as f:
        json.dump(summary, f, separators=(',', ':'))
        f.write('\n')
    print('done', {k: summary.get(k) for k in ('stopped', 'draws', 'image_sha256', 'equals_the_recorded_week',
                                              'mismatches_by_routine', 'ticks', 'seconds')}, flush=True)


if __name__ == '__main__':
    main()
