"""T646 (F641): one drawing call of a watched match, done by F638's model (`runs/T643/model.py`, unchanged).

A screen is kept as 2000 tokens, one a cell: `B` (0,0), the cell of the stored screens the view is made of, as the
background holds it (its character and attribute are never read out); `S` (0,1), any other cell of a stored screen or
a cell nobody's write was seen; else the (character, attribute) the program's printers wrote. The model works on 4000
bytes, so `B` and `S` are two byte pairs that no printer writes; the model itself is run as it stands."""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MODEL = _load('t646_model', ROOT / 'runs/T643/model.py')
B, S = b'\0\0', b'\0\x01'
VIEW = (0x63E2, 0x66B4, 0x19DE)                       # the three stored screens of the view, in the order drawn
CLOCK_BOX = 0x19DE


def empty():
    return bytearray(S * 2000)


def speed_f638(ball):
    """The speed as F638 reads `0B3F`: (|vx| + |vy|) / t. It is what the model of F638 is given here."""
    return (abs(ball['vx']) + abs(ball['vy'])) // ball['t'] if ball['t'] else 0


def speed_product(ball):
    """The speed as `0B3F` computes it (F641): `26C9:0A2A` is the long multiplication, so (|vx| + |vy|) * t, of which
    the low word is returned (compared with 2 unsigned)."""
    return (abs(ball['vx']) + abs(ball['vy'])) * ball['t'] & 0xFFFF


def ball_in(ball, speed):
    return {'position': tuple(ball['position']), 'previous': tuple(ball['previous']), 'airborne': ball['airborne'],
            'speed': speed(ball)}


def mark_in(mark):
    return {'position': tuple(mark['position']), 'previous': tuple(mark['previous']), 'glyph': tuple(mark['glyph'])}


class Model:
    def __init__(self, ds, stored_cells, model=MODEL, speed=speed_f638):
        """`ds`: the data segment's initial image (committed listing); `stored_cells`: {address: [cell, ...]}."""
        self.ds, self.m, self.speed = ds, model, speed
        self.blocks = [[(cell, 0, 0) for cell in stored_cells[at]] for at in VIEW]
        self.box = self.blocks[2]

    def board(self, mem):
        screen = empty()
        self.m.board(screen, self.ds, self.blocks, mem['names'], mem['outfield'], mem['label'], mem['goals'],
                     mem['attendance'])
        return screen

    def apply(self, name, mem, screen, background):
        """The screen after the call, and the memory the model says the call leaves (None where it says nothing)."""
        m, ds, out = self.m, self.ds, bytearray(screen)
        left = None
        if name == '6E28':
            player = dict(mem['player'], position=tuple(mem['player']['position']),
                          previous=tuple(mem['player']['previous']))
            game = {'first_half': mem['first_half'], 'carrier': mem['carrier'], 'loose': mem['loose'],
                    'ball': ball_in(mem['ball'], self.speed)}
            m.player_draw(out, background, ds, mem['style'], player, game, mem['outfield'], mem['keeper'])
            left = {'toggle': player['toggle'], 'previous': list(player['previous']),
                    'ball_position': list(game['ball']['position']), 'ball_previous': list(game['ball']['previous'])}
        elif name == '0A16':
            ball = ball_in(mem['ball'], self.speed)
            m.ball_draw(out, background, ball, ds)
            left = {'ball_previous': list(ball['previous'])}
        elif name == '087B':
            mark = mark_in(mem['mark'])
            m.official_draw(out, background, mark)
            left = {'previous': list(mark['previous'])}
        elif name == '09A3':
            mark = mark_in(mem['mark'])
            if not mem['d074']:
                m.mark_beside(out, background, ds, mark, tuple(mem['position']), tuple(mem['shape']))
                left = {'position': list(mark['position']), 'previous': list(mark['previous'])}
        elif name == '093F':
            mark = mark_in(mem['mark'])
            if not mem['d074']:
                m.put_away(out, background, mark)
                left = {'position': list(mark['position']), 'previous': list(mark['previous'])}
        elif name == '0F94':
            ring = {int(at): None if e is None else tuple(e) for at, e in mem['ring'].items()}
            names = {int(p): v for p, v in mem['names'].items()}
            index = m.say(out, ds, ring, mem['index'], tuple(mem['entry']), names.__getitem__, mem['outfield'])
            left = {'index': index}
        elif name == '02DF':
            m.score(out, mem['goals'])
        elif name == '00D6':
            m.clock(out, ds, self.box, mem['value'])
        elif name == '78B7':
            m.speed(out, mem['n'])
        else:
            raise ValueError(name)
        return out, left

    # ---- what draws nothing by itself: the officials' characters and the linesmen's columns
    def official_glyphs(self, mem):
        officials = [{'position': tuple(o['position']), 'previous': tuple(o['previous'])} for o in mem['officials']]
        keeper = dict(mem['keeper'])
        self.m.official_glyphs(self.ds, officials, keeper, mem['first_half'])
        return {'glyphs': [list(o['glyph']) for o in officials], 'toggle': keeper['toggle']}

    def linesmen(self, mem):
        """The columns of the two linesmen: linesman i watches side i (slots 13..22 for side 0, 2..11 for side 1)."""
        columns = {int(s): c for s, c in mem['columns'].items()}
        out = []
        for i in range(2):
            way = self.m.direction(self.ds, 1 if i else 12, mem['first_half'])
            out.append(self.m.offside_column(way, [columns[s] for s in (range(2, 12) if i else range(13, 23))]))
        return {'columns': out}


# ---- the tokens of a screen --------------------------------------------------------------------------------------
def token(cell):
    """A cell's two bytes as the record writes them: [] for `B`, ['S'] for `S`, else [character, attribute]."""
    return [] if cell == B else ['S'] if cell == S else [cell[0], cell[1]]


def cell_bytes(tok):
    return B if not tok else S if tok == ['S'] else bytes(tok)


def differences(before, after):
    """The cells that differ, as [cell, token...]."""
    if before == after:
        return []
    return [[i] + token(bytes(after[2 * i:2 * i + 2])) for i in range(2000) if after[2 * i:2 * i + 2] != before[2 * i:2 * i + 2]]


def change(screen, diff):
    out = bytearray(screen)
    for entry in diff:
        out[2 * entry[0]:2 * entry[0] + 2] = cell_bytes(entry[1:])
    return out


def packed(screen):
    """A whole screen: the cells that are not `B`."""
    return [[i] + token(bytes(screen[2 * i:2 * i + 2])) for i in range(2000) if screen[2 * i:2 * i + 2] != B]


def unpacked(cells):
    return change(B * 2000, cells)
