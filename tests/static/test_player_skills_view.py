"""T218 (F215): the PLAYER SKILLS view 1B55:478C: the template, the 22 bars, their rule, as the committed screens show them."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t218_check", ROOT / "runs/T218/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T218/skills-r0001.json'
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
GREY = check.T217.ATTRS[0x70]
ORDER0 = [1, 3, 2, 4, 5, 9, 8, 13, 7, 6, 12, 17, 16, 18, 19, 22, 10, 21, 11, 20, 15, 14]       # DS:957D[k], p8[7] = 0
CURVE1 = {1: 32, 2: 30, 3: 30, 4: 28, 5: 27, 6: 26, 7: 24, 8: 23, 9: 22, 10: 20, 11: 20, 12: 20, 13: 20, 14: 20, 15: 20, 16: 20, 17: 20, 18: 20, 19: 20, 20: 12, 21: 10, 22: 8}   # DS:96B1, p8[5] = 1
FULL = [CURVE1[i] for i in ORDER0]
SKILLS = ['Shot stopping', 'Tackling (1 on 1)', 'Handling crosses', 'Goal kicking', 'Penalty stopping', 'Tackling', 'Blocking', 'Marking', 'Clearing', 'Jumping', 'Short passing',
          'Long passing', 'Crossing', 'Dribbling', 'First touch', 'Finding space', 'Shooting power', 'Shooting accuracy', 'Heading power', 'Heading accuracy', 'Penalty taking', 'Free kick taking']


def p8(level=255, curve=1, order=0):
    return bytes([0, 0, 0, 0, level, curve, 0, order])


def image(*cells):
    im = Image.new('RGB', check.T217.SIZE, check.T217.PANEL)
    for row, col in cells:
        for x in range(9):
            for y in range(16):
                im.putpixel((9 * (col - 1) + x, 16 * (row - 1) + y), GREY)
    return im


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_and_the_tables_are_pinned():
    assert check.listing_errors() == [] and check.table_errors() == []
    assert len(check.CITED) == 77 and len(check.TABLE_SHAS) == 3
    assert [c[1] for c in check.CITED if c[0] == 'seg_1B55_07.asm'][:2] == ['4790', '4793']


def test_a_changed_cited_instruction_or_table_is_refused(monkeypatch):
    name, addr, text = check.CITED[30]
    monkeypatch.setattr(check, 'CITED', [(name, addr, text + ' ')])
    assert check.listing_errors() == [f'{name} {addr}: {text} ']
    monkeypatch.setitem(check.TABLE_SHAS, (0x96B1, 375), '0' * 64)
    assert check.table_errors() == ['DS:96B1']


# ---------------------------------------------------------------- the model

def test_the_tables_are_the_orders_and_the_curves_the_rule_reads():
    assert [check.DS[0x957D + k] for k in range(1, 23)] == ORDER0
    assert {i: check.DS[0x96B1 + 22 + i] for i in range(1, 23)} == CURVE1
    assert all(1 <= check.DS[0x957D + 22 * r + k] <= 22 for r in range(14) for k in range(1, 23))        # an order names skills 1 ... 22 (the orders of p8[7] >= 6 repeat some)
    assert all(sorted(check.DS[0x957D + 22 * r + k] for k in range(1, 23)) == list(range(1, 23)) for r in range(6))
    assert sorted(check.DS[0x957D + 22 * 6 + k] for k in range(1, 23)) != list(range(1, 23))
    assert check.curve_value(1, 0, 1) == 32 and check.curve_value(1, 0, 16) == 8 and check.curve_value(16, 0, 1) == 28 and check.curve_value(1, 1, 1) == check.DS[0x96B1 + 22 + 22]


def test_a_bar_is_the_curve_value_scaled_by_the_level_plus_one_in_256ths():
    assert [n for n, _ in check.bars(p8(255, 1, 0))] == FULL
    assert [n for n, _ in check.bars(p8(127, 1, 0))] == [v >> 1 for v in FULL]
    assert [n for n, _ in check.bars(p8(63, 1, 0))] == [v >> 2 for v in FULL]
    assert [n for n, _ in check.bars(p8(200, 1, 0))] == [v * 201 >> 8 for v in FULL]
    assert [n for n, _ in check.bars(p8(0, 1, 0))] == [0] * 22


def test_the_curve_picks_the_values_and_the_order_the_skills():
    assert [n for n, _ in check.bars(p8(255, 0, 0))] == [0] * 22                      # the curve 0 is zero
    assert [n for n, _ in check.bars(p8(255, 2, 0))] == [check.DS[0x96B1 + 44 + i] for i in ORDER0]
    assert [n for n, _ in check.bars(p8(255, 1, 1))] == [CURVE1[check.DS[0x957D + 22 + k]] for k in range(1, 23)]
    assert [n for n, _ in check.bars(p8(255, 1, 1))] != FULL
    assert [n for n, _ in check.bars(p8(255, 16, 13))][0] == check.DS[0x96B1 + 22 * 16 + check.DS[0x957D + 22 * 13 + 1]]


def test_a_bar_has_the_attribute_0x70_unless_it_is_empty_and_no_player_has_no_bar():
    got = check.bars(p8(127, 1, 0))
    assert all(a == 0x70 for n, a in got if n) and all(a is None for n, a in check.bars(p8(0, 1, 0)))
    assert check.bars(None) == [(0, None)] * 22
    assert len(check.bars(p8())) == 22


def test_the_other_fields_of_the_record_do_not_move_the_bars():
    base = check.bars(p8(150, 3, 5))
    for i in (0, 1, 2, 3, 6):
        r = bytearray(p8(150, 3, 5))
        r[i] = 77
        assert check.bars(bytes(r)) == base, i


# ---------------------------------------------------------------- the template and the screenshots

def test_the_template_is_the_stored_screen_decoded():
    rows = check.template_rows()
    assert len(rows) == 24 and all(len(r) == 54 for r in rows)
    assert rows[0].startswith('┌─PLAYER SKILLS') and rows[23].startswith('└─INS-Details')
    assert [r[2:20].rstrip() for r in rows[1:23]] == SKILLS
    assert all(r[20] == '│' and r[21:53] == '■' * 32 and r[53] == '│' for r in rows[1:23])           # the track: 32 squares from column 22


def test_a_bar_is_the_run_of_cells_from_column_22_of_the_row_below_its_skill():
    assert check.measured(image())[0] == (0, None, True)
    got = check.measured(image(*[(2, 22 + i) for i in range(5)], *[(23, 22 + i) for i in range(32)], *[(12, 22 + i) for i in range(9)]))
    assert got[0] == (5, 0x70, True) and got[21] == (32, 0x70, True) and got[10] == (9, 0x70, True)      # skill k is on row k + 1
    assert sum(1 for n, _, _ in got if n) == 3
    assert check.measured(image((2, 21), (2, 22)))[0][:2] == (1, 0x70)         # column 21 is the frame, not the bar
    assert check.measured(image((2, 22), (2, 23), (2, 25)))[0][2] is False       # a gap
    assert check.measured(image((3, 22)))[1] == (1, 0x70, True) and check.measured(image((3, 22)))[0][0] == 0


def test_a_screenshot_of_another_size_is_refused():
    with pytest.raises(ValueError):
        check.measured(Image.new('RGB', (640, 400)))


def test_the_cursor_is_the_name_on_the_row_of_the_list():
    text = '\n'.join(['┌─PLAYER SKILLS' + ' ' * 40 + '   ╔═FIRST TEAM═══╦═╗', '│ Shot stopping' + ' ' * 41 + '   ║ T Flowers    ║G║  u', '│ Tackling' + ' ' * 46 + '   ║ A Shearer    ║$║', 'x'])
    assert check.cursor_name(text, 1) == 'T Flowers' and check.cursor_name(text, 2) == 'A Shearer'
    assert check.cursor_name(text, 0) is None and check.cursor_name(text, 3) is None


def test_the_cursor_is_found_only_in_the_list_after_column_54():
    pad = lambda n, s: ' ' * n + s
    row = lambda frame_at, name: '\n'.join(['x', ('│ Shot stopping ' + '■' * 36 + '│').ljust(frame_at) + name])
    assert check.cursor_name(row(54, '║ N Marker ║'), 1) == 'N Marker'              # the frame at column 55
    assert check.cursor_name(row(57, '║ N Marker ║'), 1) == 'N Marker'
    assert check.cursor_name('\n'.join(['x', ' ' * 53 + '║ N Marker ║']), 1) is None      # a frame at column 54 is the table's own
    assert check.cursor_name('\n'.join(['x', ' ' * 55 + '║ N Marker ║']), 1) == 'N Marker'
    assert check.cursor_name('\n'.join(['x', ' ' * 56 + '║  N Marker   ║']), 1) == 'N Marker'      # padding is not the name
    assert check.cursor_name('\n'.join(['x', ' ' * 56 + '║              ║']), 1) == ''         # an empty slot


# ---------------------------------------------------------------- the oracle: the committed screens

def test_the_rule_explains_each_bar_set_with_a_level_range():
    got = [n for n, _ in check.bars(p8(127, 1, 0))]
    ex = check.explanations(got)
    assert (1, 0, 127, 127) in ex or any(a == 1 and b == 0 and lo <= 127 <= hi for a, b, lo, hi in ex)
    for p5, p7, lo, hi in ex:
        for level in (lo, hi):
            assert [(check.curve_value(p5, p7, k) * (level + 1)) >> 8 for k in range(1, 23)] == got
        for level in (lo - 1, hi + 1):
            if 0 <= level <= 255:
                assert [(check.curve_value(p5, p7, k) * (level + 1)) >> 8 for k in range(1, 23)] != got
    assert check.explanations([33] + [0] * 21) == [] and check.explanations([5] * 22) == []
    assert len(check.explanations([0] * 22)) == 17 * 14 and all(lo == 0 and hi == 255 for p5, _, lo, hi in check.explanations([0] * 22) if p5 == 0)
    assert check.explanations([n for n, _ in check.bars(p8(255, 16, 13))])[0][:2] != (0, 0)
    assert any((p5, p7) == (16, 13) for p5, p7, _, _ in check.explanations([n for n, _ in check.bars(p8(255, 16, 13))]))


def test_the_levels_of_a_pair_are_exactly_those_that_reproduce_the_bars():
    for p5, p7, level in ((1, 0, 200), (1, 0, 77), (16, 13, 77), (5, 3, 1), (9, 12, 250), (2, 7, 33), (12, 5, 128)):
        got = [n for n, _ in check.bars(p8(level, p5, p7))]
        want = [lv for lv in range(256) if [(check.curve_value(p5, p7, k) * (lv + 1)) >> 8 for k in range(1, 23)] == got]
        mine = [(lo, hi) for a, b, lo, hi in check.explanations(got) if (a, b) == (p5, p7)]
        assert mine == [(want[0], want[-1])] and want == list(range(want[0], want[-1] + 1)), (p5, p7, level)


def test_the_committed_screens_agree_with_the_template_the_bars_and_the_rule():
    screens, total = check.corpus_screens()
    counts, bad = check.invariants(screens)
    assert bad == [] and total == 2725 and len(screens) == 428
    assert counts == {'screens': 428, 'empty': 10, 'with_bars': 418, 'cursor': 417}
    assert max(n for _, _, g in screens for n, _, _ in g) == 31           # no bar fills the track in the committed screens
    assert json.loads(REC.read_text())['counts']['screens'] == dict(counts, committed=total)


def broken(change):
    screens, _ = check.corpus_screens()
    for text, hl, got in screens:
        if any(n for n, _, _ in got):
            return [change(text, hl, list(got))]
    raise AssertionError


@pytest.mark.parametrize('what,change,kind', [
    ('template', lambda t, h, g: (t.replace('Marking', 'Marcing'), h, tuple(g)), 'the template'),
    ('red', lambda t, h, g: (t, h, tuple([(g[0][0] or 3, 0x40, True)] + g[1:])), 'a bar is not a run of at most 32 cells of 0x70'),
    ('long', lambda t, h, g: (t, h, tuple([(33, 0x70, True)] + g[1:])), 'a bar is not a run of at most 32 cells of 0x70'),
    ('gap', lambda t, h, g: (t, h, tuple([(g[0][0], g[0][1], False)] + g[1:])), 'a bar is not a run of at most 32 cells of 0x70'),
    ('unexplained', lambda t, h, g: (t, h, tuple([(33 - 1, 0x70, True)] * 22)), 'no (curve, order, level) gives the 22 bars'),
])
def test_a_screen_that_breaks_a_rule_is_flagged_for_that_rule(what, change, kind):
    _, bad = check.invariants(broken(change))
    assert kind in [k for k, _ in bad], (what, bad)


def test_the_empty_view_has_no_bars_and_is_not_asked_for_an_explanation():
    for text, hl, got in check.corpus_screens()[0]:
        if not any(n for n, _, _ in got):
            counts, bad = check.invariants([(text, hl, got)])
            assert counts == {'screens': 1, 'empty': 1} and bad == []
            return
    raise AssertionError


# ---------------------------------------------------------------- the saves (private)

@pytest.mark.skipif(not SAVE.exists(), reason='no .cache (rule 14)')
def test_the_record_holds_the_survey_of_the_saves():
    want = json.loads(REC.read_text())['counts']['survey']
    assert want['screens'] == 428 and want['resolved'] == 395 and want['exact'] == 393 and want['exact_supplied'] == 382 and want['level_other'] == 2
    assert want['curves'] == list(range(1, 17)) and want['orders'] == list(range(14))
    assert want['no_cursor_name'] == 11 and want['unresolved'] == 22


@pytest.mark.skipif(not SAVE.exists(), reason='no .cache (rule 14)')
def test_the_survey_of_the_saves_is_the_record():
    screens, _ = check.corpus_screens()
    saves, _ = check.T215.load_saves()
    got = check.survey(screens, saves, check.LEAGUE.read_bytes())
    assert got == json.loads(REC.read_text())['counts']['survey']
