"""T217 (F214): the bars of the PLAYER DETAILS panel 0AB9:8D6F: their lengths and colours, as the rules give them and as the committed screenshots show them."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t217_check", ROOT / "runs/T217/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T217/bars-r0001.json'
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
NAMES = ['J Gould', 'M Lipcak', 'M Hooper', 'T Flowers', 'T Sheringham', 'D Holdsworth']


def players():
    return {p['name']: p for p in json.loads(check.T216.RECORD.read_text())['counts']['players']}


def rec(name='T Sheringham', **kw):
    r = copy.deepcopy(players()[name]['rec'])
    for k, v in kw.items():
        for i, x in v.items():
            r[k][i] = x
    return r


def image(*cells):
    """A screen of 80 x 25 cells with the given (row, col, rgb) cells coloured."""
    im = Image.new('RGB', check.SIZE, check.PANEL)
    for row, col, rgb in cells:
        for x in range(9):
            for y in range(16):
                im.putpixel((9 * (col - 1) + x, 16 * (row - 1) + y), rgb)
    return im


GREY, RED = check.ATTRS[0x70], check.ATTRS[0x40]


# ---------------------------------------------------------------- the listing and the screenshots

def test_the_cited_instructions_and_the_tables_are_pinned():
    assert check.listing_errors() == [] and check.table_errors() == []
    assert len(check.CITED) == 273 and len(check.TABLE_SHAS) == 2


def test_a_changed_cited_instruction_or_table_is_refused(monkeypatch):
    name, addr, text = check.CITED[100]
    monkeypatch.setattr(check, 'CITED', [(name, addr, text + ' ')])
    assert check.listing_errors() == [f'{name} {addr}: {text} ']
    monkeypatch.setitem(check.TABLE_SHAS, (0x935B, 149), '0' * 64)
    assert check.table_errors() == ['DS:935B']


def test_a_cell_is_read_at_its_top_left_pixel():
    im = image((6, 14, GREY))
    assert check.cell_bg(im, 14, 6) == GREY and check.cell_bg(im, 13, 6) == check.PANEL and check.cell_bg(im, 15, 6) == check.PANEL
    assert check.cell_bg(im, 14, 5) == check.PANEL and check.cell_bg(im, 14, 7) == check.PANEL


def test_a_bar_is_the_run_of_coloured_cells_from_the_words_first_cell():
    im = image(*[(6, 14 + k, GREY) for k in range(5)])
    assert check.bar_of(im, 6, 14, 16) == (5, 0x70, True)
    assert check.bar_of(image(), 6, 14, 16) == (0, None, True)
    assert check.bar_of(image(*[(7, 14 + k, RED) for k in range(3)]), 7, 14, 16) == (3, 0x40, True)
    assert check.bar_of(image(*[(8, 14 + k, GREY) for k in range(16)]), 8, 14, 16) == (16, 0x70, True)


def test_a_bar_with_a_gap_a_mixed_colour_or_an_unknown_colour_is_not_ok():
    gap = image((6, 14, GREY), (6, 15, GREY), (6, 17, GREY))
    assert check.bar_of(gap, 6, 14, 16) == (2, 0x70, False)
    assert check.bar_of(image((6, 14, GREY), (6, 15, RED)), 6, 14, 16)[2] is False
    assert check.bar_of(image((6, 14, (1, 2, 3))), 6, 14, 16)[2] is False
    assert check.bar_of(image((6, 14, GREY), (6, 15, GREY), (6, 40, GREY)), 6, 14, 16)[2] is True      # far away: another bar's cells


def test_the_five_cells_after_a_tracks_end_belong_to_the_bar_too():
    bar = [(6, 14 + k, GREY) for k in range(2)]
    for col, ok in ((14 + 16, False), (14 + 16 + 4, False), (14 + 16 + 5, True), (14 + 3, False)):
        assert check.bar_of(image(*bar, (6, col, GREY)), 6, 14, 16)[2] is ok, col


def test_the_bars_geometry_and_a_full_leadership_bar():
    assert check.BARS == {'confidence': (6, 14, 16), 'fitness': (7, 14, 16), 'energy': (8, 14, 16), 'hardness': (9, 14, 16), 'leadership': (7, 42, 8), 'rating': (23, 10, 16)}
    im = image(*[(7, 42 + k, GREY) for k in range(8)])
    assert check.measured(im)['leadership'] == (8, 0x70, True)
    assert check.bar_of(image(*[(7, 42 + k, GREY) for k in range(9)]), 7, 42, 8)[2] is False


def test_a_screenshot_of_another_size_is_refused():
    with pytest.raises(ValueError):
        check.measured(Image.new('RGB', (640, 400)))
    assert set(check.measured(image())) == set(check.BARS)


# ---------------------------------------------------------------- the model

def test_the_confidence_bar_is_half_the_byte_rounded_up_and_none_from_32():
    for b, n in ((0, 0), (1, 1), (2, 1), (3, 2), (11, 6), (30, 15), (31, 16)):
        assert check.bars(rec(p15={6: b}))['confidence'] == check.paint(n, 0x70), b
    assert check.bars(rec(p15={6: 32}))['confidence'] == (0, None)
    assert check.bars(rec(p15={6: 100}))['confidence'] == (0, None)


def test_the_fitness_bar_is_half_the_fitness_byte_and_red_with_the_recovery_when_injured():
    assert check.bars(rec(p15={7: 31, 8: 20}))['fitness'] == (16, 0x70)
    assert check.bars(rec(p15={7: 10, 8: 20}))['fitness'] == (5, 0x70)
    assert check.bars(rec(p15={7: 10, 8: 0, 0xE: 7}))['fitness'] == (7, 0x40)
    assert check.bars(rec(p15={7: 10, 8: 0, 0xE: 40}))['fitness'] == (16, 0x40)
    assert check.bars(rec(p15={7: 10, 8: 0, 0xE: 16}))['fitness'] == (16, 0x40)
    assert check.bars(rec(p15={7: 10, 8: 0, 0xE: 0}))['fitness'] == (0, None)
    assert check.bars(rec(p15={7: 10, 8: 1}))['fitness'] == (5, 0x70)


def test_the_energy_bar_is_half_the_energy_byte_rounded_up():
    for b, n in ((0, 0), (1, 1), (2, 1), (20, 10), (31, 16)):
        assert check.bars(rec(p15={8: b}))['energy'] == check.paint(n, 0x70), b


def test_the_hardness_bar_is_the_hardness_byte_and_the_leadership_bar_is_ten_eighths_of_the_word():
    for name, hard, lead in (('M Hooper', 16, 0), ('M Lipcak', 4, 2), ('T Sheringham', 2, 2), ('D Holdsworth', 14, 0)):
        b = check.bars(rec(name))
        assert b['hardness'][0] == hard and b['leadership'][0] == lead, name
    seen = {}
    for p3 in range(0, 64):
        r = rec(p8={3: p3, 5: 0, 1: 30})
        seen[check.T215.leadership(r['p8'])] = check.bars(r)['leadership'][0]
    assert seen == {0: 0, 1: 1, 2: 2, 3: 3, 4: 5, 5: 6, 6: 7, 7: 8}


def test_the_rating_bar_is_the_words_index_and_none_without_a_word():
    assert check.bars(rec('T Sheringham'))['rating'] == (8, 0x70)
    assert check.bars(rec('J Gould'))['rating'] == (6, 0x70)
    assert check.bars(rec('T Sheringham', p15={0xB: 0x80}))['rating'] == (0, None)      # Can't play
    assert check.bars(rec('T Sheringham', p8={1: 17}))['rating'] == (0, None)          # too young to tell


# ---------------------------------------------------------------- the oracle: T50's six and the committed panels

def test_the_six_players_of_t50_have_the_bars_the_model_gives_on_their_screenshots():
    p = players()
    assert sorted(p) == sorted(NAMES)
    assert check.replay_players(list(p.values())) == []
    got = check.t50_measure(p['T Sheringham']['step'])
    assert [got[k][0] for k in check.BARS] == [3, 2, 2, 2, 2, 8] and all(v[2] for v in got.values())


def test_the_replay_names_a_player_and_the_bar_that_differs():
    q = copy.deepcopy(players()['T Flowers'])
    q['rec']['p15'][6] = 30
    assert check.replay_players([q]) == [('T Flowers', ['confidence', 'rating'])]      # the form byte is in the rating's value too
    q = copy.deepcopy(players()['M Lipcak'])
    q['rec']['p8'][5] += 1
    assert check.replay_players([q]) == [('M Lipcak', ['hardness', 'leadership'])]
    q = copy.deepcopy(players()['D Holdsworth'])
    q['rec']['p15'][8] = 0
    assert [d for _, d in check.replay_players([q])] == [['fitness', 'energy', 'rating']]


def test_the_replay_compares_the_attribute_and_whether_the_bar_is_a_run(monkeypatch):
    q = players()['T Flowers']
    want = check.t50_measure(q['step'])
    for k in ('fitness', 'energy'):
        assert want[k][2]
        monkeypatch.setattr(check, 't50_measure', lambda step, k=k: dict(want, **{k: (want[k][0], 0x40 if want[k][1] == 0x70 else 0x70, True)}))
        assert check.replay_players([q]) == [('T Flowers', [k])]
        monkeypatch.setattr(check, 't50_measure', lambda step, k=k: dict(want, **{k: (want[k][0], want[k][1], False)}))
        assert check.replay_players([q]) == [('T Flowers', [k])]
        monkeypatch.setattr(check, 't50_measure', lambda step, k=k: dict(want, **{k: (want[k][0] + 1, want[k][1], True)}))
        assert check.replay_players([q]) == [('T Flowers', [k])]


def corpus():
    return check.corpus_bars()


def test_every_committed_panel_screenshot_agrees_with_the_words_its_bars_sit_on():
    panels = corpus()
    counts, bad = check.invariants(panels)
    assert bad == [] and len(panels) == 150 and counts['panels'] == 149 and counts['empty'] == 1
    assert counts['injured'] == 19 and counts['rating_none'] == 36
    assert json.loads(REC.read_text())['counts']['invariants'] == counts


def broken(pred, change):
    for upper, lower, m in corpus():
        if check.T215.header_of(upper) and pred(upper, lower, m):
            m = {k: tuple(v) for k, v in m.items()}
            change(m)
            return [(upper, lower, m)]
    raise AssertionError


@pytest.mark.parametrize('what,pred,change,kind', [
    ('confidence', lambda u, l, m: m['confidence'][0] > 0, lambda m: m.update(confidence=(m['confidence'][0] + 1, 0x70, True)), 'the confidence bar against its word'),
    ('energy', lambda u, l, m: m['energy'][0] > 1, lambda m: m.update(energy=(m['energy'][0] - 1, 0x70, True)), 'the energy bar against its word'),
    ('fitness', lambda u, l, m: m['fitness'][1] == 0x70 and m['fitness'][0] > 1, lambda m: m.update(fitness=(m['fitness'][0] - 1, 0x70, True)), 'the fitness bar against its word'),
    ('hardness', lambda u, l, m: m['hardness'][0] > 0, lambda m: m.update(hardness=(m['hardness'][0] - 1, 0x70, True)), 'the hardness bar against its word'),
    ('leadership', lambda u, l, m: m['leadership'][0] > 0, lambda m: m.update(leadership=(m['leadership'][0] + 1, 0x70, True)), 'the leadership bar against its word'),
    ('rating', lambda u, l, m: m['rating'][0] > 1, lambda m: m.update(rating=(m['rating'][0] - 1, 0x70, True)), 'the rating bar against its word'),
    ('rating_none', lambda u, l, m: m['rating'][0] == 0, lambda m: m.update(rating=(5, 0x70, True)), 'a rating bar beside a word that has none'),
    ('injured_red', lambda u, l, m: m['fitness'][1] == 0x40, lambda m: m.update(fitness=(m['fitness'][0], 0x70, True)), 'the injured fitness bar is not red'),
    ('red_without_injury', lambda u, l, m: m['fitness'][1] == 0x70, lambda m: m.update(fitness=(m['fitness'][0], 0x40, True)), 'a red fitness bar on a player who is not injured'),
    ('red_elsewhere', lambda u, l, m: m['energy'][1] == 0x70, lambda m: m.update(energy=(m['energy'][0], 0x40, True)), 'a red bar other than the fitness bar'),
    ('gap', lambda u, l, m: True, lambda m: m.update(hardness=(m['hardness'][0], m['hardness'][1], False)), 'the hardness bar is not a run from its word'),
])
def test_a_panel_whose_bar_breaks_a_rule_is_flagged_for_that_rule(what, pred, change, kind):
    _, bad = check.invariants(broken(pred, change))
    assert kind in [k for k, _ in bad], (what, bad)


def test_a_missing_confidence_bar_is_allowed_only_beside_the_word_of_a_byte_from_32():
    top = check.T215.word(check.DS[0x935B + 32])
    seen = {'allowed': 0, 'flagged': 0}
    for upper, lower, m in corpus():
        if not check.T215.header_of(upper) or not m['confidence'][0]:
            continue
        w = check.word_at((upper + lower)[6 - 2], 14)
        n = len(check.invariants([(upper, lower, dict(m, confidence=(0, None, True)))])[1])
        seen['allowed' if w == top else 'flagged'] += 1
        assert (n == 0) == (w == top), w
    assert seen['flagged'] > 0


def test_a_bar_on_the_empty_panel_is_flagged():
    for upper, lower, m in corpus():
        if check.T215.header_of(upper) is None:
            m = dict(m)
            m['energy'] = (3, 0x70, True)
            assert check.invariants([(upper, lower, m)])[1]
            assert check.invariants([(upper, lower, dict(m, energy=(0, None, True)))])[1] == []
            return
    raise AssertionError


def test_a_word_is_read_up_to_its_squares_two_spaces_or_the_frame():
    assert check.word_at('│ Confidence below par■■■■■■■         left footed    │', 14) == 'below par'
    assert check.word_at('│ Fitness    total■■■■■■■■■■■ leadership none■■■■    │', 14) == 'total'
    assert check.word_at('│ Fitness    total■■■■■■■■■■■ leadership none■■■■    │', 42) == 'none'
    assert check.word_at(' ' * 41 + 'negligible       │', 42) == 'negligible'
    assert check.word_at('│ RATING too young to tell       │', 10) == 'too young to tell'


# ---------------------------------------------------------------- the saves

def test_the_survey_labels_name_the_branches_of_the_rules():
    assert set(v[0] for v in check.BRANCHES.values()) == set(check.BARS)
    r = rec('T Sheringham')
    assert check.BRANCHES['confidence_bar'][1](r) and not check.BRANCHES['confidence_none_from_32'][1](r)
    assert check.BRANCHES['hardness_from_18'][1](r) and not check.BRANCHES['hardness_below_18'][1](r)
    assert check.BRANCHES['rating_bar'][1](r) and not check.BRANCHES['rating_none_cant_play'][1](r)
    r = rec('T Sheringham', p15={8: 0, 0xE: 0})
    assert check.BRANCHES['fitness_injured_red'][1](r) and check.BRANCHES['fitness_injured_recovery_zero'][1](r) and check.BRANCHES['energy_none'][1](r)
    assert check.BRANCHES['leadership_bar'][1](rec('T Sheringham')) and check.BRANCHES['leadership_none'][1](rec('J Gould'))


@pytest.mark.skipif(not SAVE.exists(), reason='no .cache (rule 14)')
def test_the_record_holds_the_t50_bars_and_the_survey_of_the_saves():
    want = json.loads(REC.read_text())['counts']
    assert sorted(want['t50']) == sorted(NAMES)
    assert want['t50']['T Sheringham']['rating'] == [8, 112]
    assert want['survey']['resolved'] == 144 and want['survey']['bars']['hardness'] == 144
