"""T228 (F225): the main screen's middle panel, view 3: the tactics, the formation, the four averages, the team value, the drawing, the reading of a panel, the first team read from a saved game, the controls and the record."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t228_check", ROOT / "runs/T228/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T228/panel-r0001.json'
HAVE_SAVES = (ROOT / '.cache/saves/new-season/SAVE1.1-0').exists()
Panel = check.Panel
WORDS = ('assured', 'exceptional', 'galvanised', 'assertive')
SAMPLE = Panel('Blackburn R', '3-5-2', WORDS, 17120000, 0x43)
ANCHOR = ROOT / 'runs/T100/session-r0001/step-0001.json'      # a committed screen: the sample's panel beside the main screen's left panel


def mk(pid=1, pos=1, age=25, conf=10, fit=5, energy=20, flags=0, hard=7, byte3=0):
    """A place of the first team: p8 (age [1], byte [3], the count [5] the hardness is made of, position [6]) and p15 (confidence [6], fitness [7], energy [8], flags [0xB])."""
    p8, p15 = bytearray(8), bytearray(15)
    p8[1], p8[3], p8[5], p8[6] = age, byte3, hard, pos
    p15[6], p15[7], p15[8], p15[0xB] = conf & 0xFF, fit & 0xFF, energy & 0xFF, flags
    return check.Place(pid, bytes(p8), bytes(p15))


def eleven(**kw):
    return [mk(pid=k + 1, **kw) for k in range(11)]


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 468


def test_a_changed_cited_text_is_refused(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    assert check.listing_errors() == [f'{f} {a}: {t} x']
    monkeypatch.setattr(check, 'CITED', [(f, '0000', t)])
    assert len(check.listing_errors()) == 1


def test_the_string_is_the_listings_text_and_a_changed_one_is_refused(monkeypatch):
    assert check.string_errors() == []
    assert check.DASH == '-'
    f, a, t = check.STRINGS[0]
    assert (f, a, t) == ('seg_1B55_02.asm', '10AD', '-')
    monkeypatch.setattr(check, 'STRINGS', [(f, a, 'x')])
    assert len(check.string_errors()) == 1
    monkeypatch.setattr(check, 'STRINGS', [(f, '0000', t)])
    assert len(check.string_errors()) == 1


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert len(check.TABLE_SHAS) == 4
    base = dict(check.DS)
    for a, off in ((0x3B82, 495), (0xF22, 13), (0x8608, 255), (0xF10, 15)):
        patched = dict(base)
        patched[a + off] += 1
        monkeypatch.setattr(check, 'DS', patched)
        assert check.table_errors() == [f'DS:{a:X}']


def test_the_constants_of_the_routine():
    assert (check.ROWS, check.FIRST, check.LAST, check.FIELD, check.CLUB, check.FORMATION, check.RIGHT, check.TEXT) == (24, 21, 55, 15, (1, 23), (2, 53), 53, 15)
    assert (check.WORD_ROWS, check.ORDER, check.VALUE, check.TACTIC_ROW, check.TACTICS) == ((4, 5, 6, 7), ('confidence', 'fitness', 'energy', 'hardness'), (14, 54), 15, 8)
    assert (check.TACTIC_TEXT, check.TACTICS_AT, check.GROUP_BASE, check.GROUPS, check.FIRST_TEAM) == (0x85E8, 0x39, 0xF22, (1, 2, 3), 11)
    assert (check.DIVISOR, check.CAP, check.ADULT, check.CLUB_RECORD, check.SCREEN_ROWS, check.SCREEN_COLS) == (11, 0x20, 0x11, 62, 25, 80)
    assert check.WORD_TABLES == {'confidence': 0x935B, 'fitness': 0x93A0, 'energy': 0x93C2, 'hardness': 0x937C}
    assert check.INDEXES == {'confidence': (1, 33), 'fitness': (0, 34), 'energy': (0, 34), 'hardness': (0, 36)}


def test_the_tables_of_the_indexes_end_where_the_next_begins():
    base = check.WORD_TABLES
    assert base['confidence'] + check.INDEXES['confidence'][1] == base['hardness']
    assert base['hardness'] + check.INDEXES['hardness'][1] == base['fitness']
    assert base['fitness'] + check.INDEXES['fitness'][1] == base['energy']
    assert base['energy'] + check.INDEXES['energy'][1] == 0x93E4


# ---------------------------------------------------------------- the small rules

@pytest.mark.parametrize('b,s', [(0, 0), (1, 1), (127, 127), (128, -128), (255, -1)])
def test_a_byte_is_read_signed(b, s):
    assert check.s8(b) == s


def test_the_tactics_are_the_sixteen_byte_strings_two_for_each_of_the_eight_rows():
    want = {1: ('stay back', 'push forward'), 2: ('keep the ball', 'pass quickly'), 3: ('short passes', 'long passes'), 4: ('avoid injury', 'go in hard'),
            5: ('half pitch', 'full pitch'), 6: ('sag back to box', 'stand ground'), 7: ('play safe', 'offside trap'), 8: ('zonal', 'man to man')}
    for k, (a, b) in want.items():
        assert check.tactic(k, 0) == a and check.tactic(k, 1) == b


def test_the_bit_of_a_tactic_is_the_bit_k_less_one_of_the_byte():
    for k in range(1, 9):
        for byte in (0, 255, 1 << (k - 1), 255 ^ (1 << (k - 1))):
            assert check.tactic_bit(byte, k) == (1 if byte >> (k - 1) & 1 else 0)
    assert [check.tactic_bit(0x43, k) for k in range(1, 9)] == [1, 1, 0, 0, 0, 0, 1, 0]


def test_a_word_is_the_text_the_byte_of_its_table_points_to():
    ds = check.DS
    for table, base in check.WORD_TABLES.items():
        for i in range(*check.INDEXES[table]):
            assert check.word(table, i) == check.T215.pstr(0x8A0C + 16 * ds[base + i])
    assert check.word('confidence', 1) != check.word('confidence', 32)
    assert check.word('energy', 0) != check.word('energy', 33)


@pytest.mark.parametrize('flags,out', [(0x00, False), (0x01, False), (0x02, True), (0x04, True), (0x08, False), (0x10, False), (0x20, True), (0x40, False), (0x80, True), (0xFF, True)])
def test_a_place_is_unavailable_by_the_bits_2_3_6_8_of_the_flags(flags, out):
    assert check.unavailable(mk(flags=flags)) is out


@pytest.mark.parametrize('energy,out', [(0, True), (1, False), (127, False), (128, True), (255, True)])
def test_a_place_is_unavailable_below_the_energy_1_signed(energy, out):
    assert check.unavailable(mk(energy=energy)) is out


def test_the_id_0_is_unavailable_whatever_its_records_say():
    assert check.unavailable(mk(pid=0)) is True
    assert check.unavailable(mk(pid=1)) is False


# ---------------------------------------------------------------- the formation

@pytest.mark.parametrize('pos,group', list(enumerate([0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 3, 3])))
def test_the_group_of_a_position_is_the_table(pos, group):
    assert check.DS[check.GROUP_BASE + pos] == group
    counts = [int(x) for x in check.formation([mk(pos=pos)]).split('-')]
    assert counts == [1 if group == g else 0 for g in (1, 2, 3)]


def test_the_formation_counts_the_groups_joined_by_the_dash():
    places = [mk(pid=1, pos=0)] + [mk(pid=2 + k, pos=2) for k in range(4)] + [mk(pid=6 + k, pos=7) for k in range(4)] + [mk(pid=10, pos=12), mk(pid=11, pos=13)]
    assert check.formation(places) == '4-4-2'
    assert check.formation(places[1:]) == '4-4-2'
    assert check.formation([]) == '0-0-0'


def test_the_formation_skips_the_unavailable_places():
    places = [mk(pid=1, pos=1), mk(pid=2, pos=1, flags=0x02), mk(pid=3, pos=5, energy=0), mk(pid=0, pos=12), mk(pid=4, pos=5)]
    assert check.formation(places) == '1-1-0'
    assert check.formation(places, skip=False) == '2-2-1'


def test_the_formation_order_is_the_groups_of_the_argument():
    places = [mk(pid=1, pos=1), mk(pid=2, pos=5), mk(pid=3, pos=5), mk(pid=4, pos=12), mk(pid=5, pos=12), mk(pid=6, pos=12)]
    assert check.formation(places) == '1-2-3'
    assert check.formation(places, groups=(3, 2, 1)) == '3-2-1'


def test_the_longest_formation_is_eight_letters_and_the_store_never_cuts():
    assert check.formation([mk(pid=k + 1, pos=12) for k in range(11)]) == '0-0-11'
    assert len(check.formation([mk(pid=k + 1, pos=12) for k in range(11)])) <= 10


# ---------------------------------------------------------------- the averages

def test_the_averages_are_the_four_sums_over_eleven_floored():
    avg = check.averages(eleven(conf=10, fit=5, energy=20, hard=7))
    assert avg == dict(confidence=10, fitness=5, energy=20, hardness=7)
    avg = check.averages([mk(pid=1, conf=30, fit=30, energy=30, hard=30)])
    assert avg == dict(confidence=2, fitness=2, energy=2, hardness=2)         # the divisor is 11 whatever the number of places
    avg = check.averages([mk(pid=k + 1, conf=3, fit=3, energy=3, hard=3) for k in range(10)] + [mk(pid=11, conf=5, fit=5, energy=5, hard=5)])
    assert avg == dict(confidence=3, fitness=3, energy=3, hardness=3)         # 35 // 11
    avg = check.averages([mk(pid=k + 1, conf=2, fit=2, energy=2, hard=2) for k in range(11)] + [mk(pid=12, conf=0, fit=0, energy=1, hard=0)])
    assert avg['energy'] == 23 // 11


def test_the_divisor_is_a_parameter_of_the_control():
    assert check.averages(eleven(conf=10, fit=10, energy=10, hard=10), divisor=10)['energy'] == 11


def test_the_confidence_is_the_signed_minimum_of_the_byte_and_32():
    assert check.averages(eleven(conf=40))['confidence'] == 32
    assert check.averages(eleven(conf=32))['confidence'] == 32
    assert check.averages(eleven(conf=31))['confidence'] == 31
    assert check.averages(eleven(conf=127))['confidence'] == 32
    assert check.averages(eleven(conf=40), cap=31)['confidence'] == 31
    assert check.averages(eleven(conf=40), cap=40)['confidence'] == 40


def test_the_confidence_is_at_least_one():
    assert check.averages(eleven(conf=0))['confidence'] == 1
    assert check.averages(eleven(conf=1))['confidence'] == 1
    assert check.averages([mk(pid=1, conf=5)])['confidence'] == 1
    assert check.averages([mk(pid=1, conf=11)])['confidence'] == 1
    assert check.averages([mk(pid=1, conf=22)])['confidence'] == 2
    assert check.averages([])['confidence'] == 1
    assert check.averages([])['energy'] == 0


def test_a_negative_sum_is_a_16_bit_word_divided_unsigned():
    assert check.averages(eleven(conf=-3))['confidence'] == (65536 - 33) // 11
    assert check.averages(eleven(fit=-1))['fitness'] == (65536 - 11) // 11


def test_the_fitness_and_the_energy_are_signed_bytes():
    assert check.averages(eleven(fit=-5))['fitness'] == (65536 - 55) // 11
    assert check.averages(eleven(fit=100, energy=100))['fitness'] == 100
    assert check.averages(eleven(fit=127, energy=127))['energy'] == 127


def test_the_unavailable_places_are_in_no_sum():
    places = eleven(conf=10, fit=5, energy=20, hard=7)
    places[0] = mk(pid=1, conf=32, fit=100, energy=0, hard=50)
    places[1] = mk(pid=2, conf=32, fit=100, energy=30, hard=50, flags=0x80)
    places[2] = mk(pid=0, conf=32, fit=100, energy=30, hard=50)
    avg = check.averages(places)
    assert avg == dict(confidence=8 * 10 // 11, fitness=8 * 5 // 11, energy=8 * 20 // 11, hardness=8 * 7 // 11)
    avg = check.averages(places, skip=False)
    assert avg['confidence'] > 8 * 10 // 11 and avg['hardness'] > 8 * 7 // 11


def test_the_hardness_is_4e0c_of_the_players_first_record():
    young = mk(age=17, hard=9)
    old = mk(age=30, hard=9, byte3=1)
    assert check.averages([young] * 11)['hardness'] == check.T215.hardness(young.p8) == 5
    assert check.averages([old] * 11)['hardness'] == check.T215.hardness(old.p8) == 8
    assert check.averages([old] * 11, hardness=lambda p8: 11)['hardness'] == 11


# ---------------------------------------------------------------- the team value

VALUES = {1: 1000, 2: 20000, 3: 300000, 4: 4000000}


def test_the_team_value_sums_the_players_older_than_17():
    places = [mk(pid=1, age=0x11), mk(pid=2, age=0x12), mk(pid=3, age=40), mk(pid=4, age=0xFF)]
    assert check.team_value(places, VALUES) == 20000 + 300000 + 4000000
    assert check.team_value(places, VALUES, age=0x10) == 1000 + 20000 + 300000 + 4000000
    assert check.team_value(places, VALUES, age=0x12) == 300000 + 4000000


def test_the_team_value_skips_the_id_0_and_counts_the_unavailable():
    places = [mk(pid=0, age=30), mk(pid=2, age=30, flags=0x80, energy=0)]
    assert check.team_value(places, VALUES) == 20000
    assert check.team_value([], VALUES) == 0


def test_a_panel_is_made_of_the_formation_the_words_the_value_and_the_tactics():
    places = [mk(pid=1, pos=0)] + [mk(pid=2 + k, pos=1) for k in range(4)] + [mk(pid=6 + k, pos=5) for k in range(4)] + [mk(pid=10, pos=12), mk(pid=11, pos=12)]
    values = {pid: 1000 * pid for pid in range(1, 12)}
    p = check.panel_of('Rangers', places, values, 0x43)
    avg = check.averages(places)
    assert p == Panel('Rangers', '4-4-2', tuple(check.word(k, avg[k]) for k in check.ORDER), sum(values.values()), 0x43)
    assert p.words == (check.word('confidence', 10), check.word('fitness', 5), check.word('energy', 20), check.word('hardness', 7))
    changed = check.panel_of('Rangers', places, values, 0x43, skip=False, cap=1, divisor=1, hardness=lambda p8: 0, groups=(3, 2, 1), age=40, reverse=True, tactics_at=0)
    assert changed.formation == '2-4-4' and changed.value == 0 and changed.words[0] == check.word('confidence', 11)


# ---------------------------------------------------------------- the drawing

def test_the_number_is_drawn_from_the_column_two_cells_a_digit_and_a_comma_in_the_next_cell():
    cv = check.T221.Canvas(['' for _ in range(25)])
    check.draw_number(cv, 14, 54, 17120000)
    row = cv.lines()[13]
    assert row.rstrip() == ' ' * 39 + '1 7,1 2 0,0 0 0'
    assert [row[c - 1] for c in (40, 42, 43, 44, 46, 48, 49, 50, 52, 54)] == list('17,120,000')
    cv = check.T221.Canvas(['' for _ in range(25)])
    check.draw_number(cv, 3, 54, 0)
    assert cv.lines()[2] == ' ' * 53 + '0'
    cv = check.T221.Canvas(['' for _ in range(25)])
    check.draw_number(cv, 3, 10, 123)
    assert cv.lines()[2] == ' ' * 5 + '1 2 3'


@pytest.mark.parametrize('n', [0, 5, 999, 1000, 1001, 17120000, 123456789, 15084000, 1000000, 100000000])
def test_a_number_drawn_is_the_number_read_back(n):
    text = check.draw(SAMPLE._replace(value=n))
    assert check.read_value([l.ljust(80) for l in text]) == n


def test_the_panel_is_the_template_with_the_values_over_it():
    lines = check.draw(SAMPLE)
    tpl = check.T221.template(0x3B82)
    assert len(lines) == 25
    assert lines[0][20:60].rstrip() == '┌─Blackburn R----─────────────────┐'
    assert lines[1].rstrip() == ' ' * 20 + '│ formation                 3-5-2 │'
    assert lines[3].rstrip() == ' ' * 20 + '│ confidence' + ' ' * 14 + 'assured │'
    for row in (3, 4, 5, 6):
        assert lines[row].rstrip().endswith(WORDS[row - 3] + ' │')
    assert lines[2] == tpl[2].rstrip() and lines[7] == tpl[7].rstrip() and lines[24 - 1].rstrip() == tpl[23].rstrip()
    assert lines[24].rstrip() == tpl[24].rstrip() == ''


def test_the_panel_agrees_with_a_committed_screen():
    d = json.loads(ANCHOR.read_text())
    screen = [check.blank(l) for l in d['text'].split('\n')[:check.ROWS]]
    assert [check.blank(l) for l in check.draw(SAMPLE)[:check.ROWS]] == screen
    assert check.read('\n'.join(screen)) == SAMPLE


def test_each_tactic_is_drawn_ending_on_the_column_53_of_its_row():
    lines = check.draw(SAMPLE._replace(tactics=0))
    for k in range(1, 9):
        assert lines[15 + k - 1].endswith(check.tactic(k, 0) + ' │') and lines[15 + k - 1][52 - len(check.tactic(k, 0)) + 1:53] == check.tactic(k, 0)
    lines = check.draw(SAMPLE._replace(tactics=255))
    for k in range(1, 9):
        assert lines[15 + k - 1][53 - len(check.tactic(k, 1)):53] == check.tactic(k, 1)


def test_the_reverse_control_draws_the_tactics_bottom_up():
    lines = check.draw(SAMPLE._replace(tactics=0x01), reverse=True)
    assert lines[15 + 7].endswith(check.tactic(8, 1) + ' │') and lines[15].endswith(check.tactic(1, 0) + ' │')
    lines = check.draw(SAMPLE._replace(tactics=0x80), reverse=True)
    assert lines[15].endswith(check.tactic(1, 1) + ' │')


def test_the_words_the_formation_and_the_club_are_drawn_at_their_cells():
    p = SAMPLE._replace(club='Ab', formation='1-2-3', words=('a', 'bb', 'ccc', 'dddd'))
    lines = check.draw(p)
    assert lines[0][22:37] == 'Ab-------------'
    assert lines[1][48:53] == '1-2-3' and lines[1][47] == ' ' and lines[1][53] == ' '
    for row, w in zip((4, 5, 6, 7), p.words):
        assert lines[row - 1][53 - len(w):53] == w and lines[row - 1][53 - len(w) - 1] == ' '
    assert lines[3][53] == ' ' and lines[3][54] == '│'


def test_the_widest_panel_is_read_back_whole():
    p = Panel('Slo. Bratislava', '11-11-11', ('x' * 15, 'y' * 15, 'z' * 15, 'w' * 15), 123456789, 0xFF)
    assert check.read('\n'.join(check.draw(p))) == p
    q = SAMPLE._replace(club='A' * 15)
    assert check.read('\n'.join(check.draw(q))).club == 'A' * 15


# ---------------------------------------------------------------- the reading

def test_the_reading_ignores_the_cells_around_the_values():
    text = check.draw(SAMPLE)
    want = check.read('\n'.join(text))
    around = [(1, 22), (1, 38), (2, 38), (2, 54)] + [(r, 38) for r in (4, 5, 6, 7)] + [(r, 54) for r in (4, 5, 6, 7)] + [(r, 38) for r in range(16, 24)] + [(r, 54) for r in range(16, 24)]
    for row, col in around:
        lines = [l.ljust(80) for l in text]
        lines[row - 1] = lines[row - 1][:col - 1] + 'X' + lines[row - 1][col:]
        assert check.read('\n'.join(lines)) == want, (row, col)


def test_the_reading_takes_the_first_cell_of_the_widest_text():
    text = check.draw(SAMPLE)
    for row in (2, 4, 5, 6, 7):
        lines = [l.ljust(80) for l in text]
        lines[row - 1] = lines[row - 1][:38] + 'X' + lines[row - 1][39:]
        assert check.read('\n'.join(lines)) != check.read('\n'.join(text)), row
    lines = [l.ljust(80) for l in text]
    lines[0] = lines[0][:22] + 'X' + lines[0][23:]
    assert check.read('\n'.join(lines)).club == 'Xlackburn R'


def test_the_club_is_read_without_its_dashes():
    p = SAMPLE._replace(club='Ab')
    assert check.read('\n'.join(check.draw(p))).club == 'Ab'
    assert check.read('\n'.join(check.draw(SAMPLE._replace(club='')))).club == ''
    assert check.read('\n'.join(check.draw(SAMPLE._replace(club='Ab C')))).club == 'Ab C'


def test_the_tactics_byte_is_read_from_the_eight_texts():
    for byte in (0, 1, 2, 4, 8, 16, 32, 64, 128, 0x43, 255):
        assert check.read('\n'.join(check.draw(SAMPLE._replace(tactics=byte)))).tactics == byte
    lines = check.draw(SAMPLE)
    lines[16] = lines[16][:21] + ' ' * 33 + '│'
    assert check.read('\n'.join(lines)).tactics is None


def test_the_value_reads_none_without_a_digit_in_the_last_cell():
    lines = check.draw(SAMPLE)
    lines[13] = lines[13][:53] + ' │'
    assert check.read_value([l.ljust(80) for l in lines]) is None
    assert check.read('\n'.join(lines)).value is None


def test_the_digits_stop_at_the_first_cell_which_is_not_one():
    rows = [' ' * 80 for _ in range(25)]
    rows[13] = ' ' * 49 + '1 2 3'
    assert check.read_value(rows) == 123
    rows[13] = ' ' * 47 + '9 1 2 3'
    assert check.read_value(rows) == 9123
    rows[13] = ' ' * 47 + 'x 1 2 3'
    assert check.read_value(rows) == 123


def test_the_commas_between_the_digits_are_not_read():
    lines = [l.ljust(80) for l in check.draw(SAMPLE._replace(value=1234))]
    assert check.read_value(lines) == 1234
    for col in (51, 53):
        lines = [l.ljust(80) for l in check.draw(SAMPLE._replace(value=12))]
        lines[13] = lines[13][:col - 1] + ',' + lines[13][col:]
        assert check.read_value(lines) == 12
    lines = [l.ljust(80) for l in check.draw(SAMPLE._replace(value=123456))]
    lines[13] = lines[13][:42] + 'x' + lines[13][43:]
    assert check.read_value(lines) == 123456
    lines[13] = lines[13][:49] + 'x' + lines[13][50:]
    assert check.read_value(lines) == 56


# ---------------------------------------------------------------- the rules of a panel

def test_a_panel_drawn_from_its_values_is_explained():
    text = '\n'.join(check.blank(l) for l in check.draw(SAMPLE)[:check.ROWS])
    assert check.differences(text) == [] and check.explain(text) == []
    changed = text.split('\n')
    changed[10] = changed[10].replace('■', 'x', 1)
    assert [r for r, _, _ in check.differences('\n'.join(changed))] == [11]
    assert check.explain('\n'.join(changed))[0].startswith('row 11: drawn ')
    changed = text.split('\n')
    changed[13] = changed[13][:53] + ' │'
    assert check.differences('\n'.join(changed)) == [(0, 'a value', 'unreadable')]
    changed = text.split('\n')
    changed[19] = changed[19].replace('half pitch', 'half pitcH')
    assert check.differences('\n'.join(changed)) == [(0, 'a value', 'unreadable')]


def test_the_rules_of_a_panel():
    assert check.panel_rules(SAMPLE) == []
    assert check.panel_rules(SAMPLE._replace(formation='3-5')) == ['the formation']
    assert check.panel_rules(SAMPLE._replace(formation='6-6-0')) == ['the formation']
    assert check.panel_rules(SAMPLE._replace(formation='6-5-0')) == []
    assert check.panel_rules(SAMPLE._replace(formation='0-0-11')) == []
    assert check.panel_rules(SAMPLE._replace(words=('x',) + WORDS[1:])) == ['the word of the confidence']
    assert check.panel_rules(SAMPLE._replace(words=WORDS[:3] + ('x',))) == ['the word of the hardness']
    assert check.panel_rules(SAMPLE._replace(value=17120001)) == ['the value is not a multiple of 1000']
    assert check.panel_rules(SAMPLE._replace(value=0)) == []


def test_the_words_of_a_table_are_those_of_its_indexes():
    assert check.words_of('confidence') == {check.word('confidence', i) for i in range(1, 33)}
    assert check.words_of('fitness') == {check.word('fitness', i) for i in range(34)}
    assert check.word('hardness', 35) in check.words_of('hardness')
    assert check.word('energy', 33) in check.words_of('energy')


# ---------------------------------------------------------------- the corpus

def record_text(lines):
    return json.dumps({'text': '\n'.join(lines)})


def write(tmp, rel, content):
    f = tmp / 'runs' / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(content)


def left_panel(money=768408):
    return T227_PANEL(money)


def T227_PANEL(money):
    p = check.T227.Panel('Blackburn R', 'Dalglish', money, 4, 1994, 'League match #1', None)
    return check.T227.draw(p)


def screen(money=768408, header=True, mid=SAMPLE, left=None):
    l = [x.ljust(20)[:20] for x in (left or left_panel(money))[:23]] + ['', '']
    m = check.draw(mid)
    lines = [(l[i] + m[i][20:]).rstrip() if i < 24 else '' for i in range(25)]
    if not header:
        lines[11] = '│ NEXT OPPONENTS  ┌' + lines[11][19:]
    return lines


def test_the_corpus_is_the_panels_of_the_records_that_show_the_first_team_averages(monkeypatch, tmp_path):
    a, b = screen(), screen(mid=SAMPLE._replace(formation='4-4-2'))
    write(tmp_path, 'a/step-0001.json', record_text(a))
    write(tmp_path, 'a/step-0002.json', record_text(a))
    write(tmp_path, 'b/step-0001.json', record_text(b))
    beside = screen(mid=SAMPLE._replace(value=9000000))
    beside[11] = ' ' * 20 + beside[11][20:]                                    # another left panel: no NEXT OPPONENTS header
    write(tmp_path, 'c/step-0001.json', record_text(beside))
    view = list(a)
    view[2] = view[2][:20] + '├─COMMENTS' + view[2][30:]                       # another view of the panel on the main screen
    write(tmp_path, 'c/step-0002.json', record_text(view))
    other = [l for l in beside]
    other[2] = other[2][:20] + '├─COMMENTS' + other[2][30:]                   # another view with another left panel: nothing
    write(tmp_path, 'c/step-0003.json', record_text(other))
    write(tmp_path, 'c/step-0004.json', record_text(a[:24]))                  # 24 rows: not a screen
    write(tmp_path, 'c/step-0005.json', json.dumps({'other': 'NEXT OPPONENTS'}))    # no text
    write(tmp_path, 'c/step-0006.json', json.dumps(['NEXT OPPONENTS']))        # not a record
    write(tmp_path, 'c/step-0007.json', record_text(['x'] * 25))              # without the header
    write(tmp_path, 'c/step-0008.json', record_text(['FIRST TEAM AVERAGES'] + ['x'] * 24))
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    panels, pairs, other_view, beside_n = check.corpus_panels()
    assert sorted(v[1] for v in panels.values()) == [1, 1, 2]
    assert {v[0] for v in panels.values()} == {'runs/a/step-0001.json', 'runs/b/step-0001.json', 'runs/c/step-0001.json'}
    assert other_view == 1 and beside_n == 1
    assert set(pairs) == {768408} and len(pairs[768408]) == 2
    assert {c for c, _ in pairs[768408]} == {'Blackburn R'}
    assert all(len(k.split('\n')) == 24 and all(l[:20].strip() == '' for l in k.split('\n')) and all(len(l) <= 55 for l in k.split('\n')) for k in panels)
    assert {k for _, k in pairs[768408]} == {k for k, v in panels.items() if v[0] != 'runs/c/step-0001.json'}


def test_the_corpus_blanks_the_cells_outside_the_box(monkeypatch, tmp_path):
    lines = [l.ljust(80) for l in screen()]
    lines[3] = lines[3][:19] + 'X' + 'Y' + lines[3][21:54] + 'ZW' + lines[3][56:]
    write(tmp_path, 'a/step-0001.json', record_text(lines))
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    (key, _), = check.corpus_panels()[0].items()
    assert key.split('\n')[3] == ' ' * 20 + 'Y' + lines[3][21:54] + 'Z'.rstrip() or key.split('\n')[3].endswith('Z')
    assert key.split('\n')[3][19] == ' ' and key.split('\n')[3][20] == 'Y' and key.split('\n')[3][54] == 'Z' and len(key.split('\n')[3]) == 55


def test_the_committed_corpus_is_the_348_panels_of_2751_records():
    panels, pairs, other, beside = check.corpus_panels()
    assert len(panels) == 348 and sum(n for _, n in panels.values()) == 2751
    assert other == 42 and beside == 1769 and sum(len(g) for g in pairs.values()) == 81
    counts, bad = check.invariants(panels, pairs)
    assert bad == []
    assert counts['panels'] == 348 and counts['records'] == 2751 and counts['clubs'] == 177


def test_every_committed_panel_is_drawn_exactly_by_the_routine():
    panels = check.corpus_panels()[0]
    assert all(check.explain(t) == [] and check.panel_rules(check.read(t)) == [] for t in panels)


def test_a_title_other_than_the_left_panels_club_is_refused():
    text = '\n'.join(check.blank(l) for l in check.draw(SAMPLE)[:check.ROWS])
    counts, bad = check.invariants({text: ['a', 1]}, {768408: {('Blackburn R', text)}})
    assert bad == [] and counts['panels'] == 1 and counts['clubs'] == 1 and counts['screens of the left panels paired'] == 1
    counts, bad = check.invariants({text: ['a', 1]}, {768408: {('Everton', text)}})
    assert bad == [(768408, "the title is not the left panel's club")] and counts == {}
    changed = text.replace('3-5-2', '3-5-9')
    counts, bad = check.invariants({changed: ['a', 1]}, {})
    assert bad and bad[0][0] == 'a'
    broken = text.replace('assured', 'xxxxxxx')
    assert check.invariants({broken: ['a', 1]}, {})[1] == [('a', 'the word of the confidence')]


def test_the_counts_of_the_panels():
    a = SAMPLE
    b = SAMPLE._replace(club='Everton', formation='4-4-2', words=('bold',) + WORDS[1:], value=15000000, tactics=0)
    c = SAMPLE._replace(value=9000000)
    d = SAMPLE._replace(value=10000000, words=WORDS[:3] + ('mild',))
    panels = {'\n'.join(check.blank(l) for l in check.draw(p)[:check.ROWS]): ['f', n] for p, n in ((a, 2), (b, 1), (c, 4), (d, 8))}
    counts, bad = check.invariants(panels, {})
    assert bad == []
    assert counts == {'clubs': 2, 'formations': 2, 'panels': 4, 'panels with a team value of 8 digits or more': 3, 'records': 15, 'screens of the left panels paired': 0,
                      'tactics bytes': 2, 'team values': 4, 'words of the confidence': 2, 'words of the energy': 1, 'words of the fitness': 1, 'words of the hardness': 2}


# ---------------------------------------------------------------- the rules of the first team

AVG = dict(confidence=1, fitness=0, energy=0, hardness=0)


def test_an_average_is_outside_when_its_index_is_not_one_of_its_table():
    assert check.outside(AVG) == []
    assert check.outside(dict(confidence=32, fitness=33, energy=33, hardness=35)) == []
    assert check.outside(dict(AVG, confidence=0)) == ['confidence']
    assert check.outside(dict(AVG, confidence=33)) == ['confidence']
    assert check.outside(dict(AVG, fitness=34)) == ['fitness']
    assert check.outside(dict(AVG, energy=34)) == ['energy']
    assert check.outside(dict(AVG, hardness=36)) == ['hardness']
    assert check.outside(dict(AVG, hardness=65535)) == ['hardness']
    assert check.outside(dict(confidence=0, fitness=34, energy=34, hardness=36)) == list(check.ORDER)


def test_the_places_show_the_branches_of_the_routine():
    places = [mk(pid=1, age=0x11), mk(pid=2, age=0x12), mk(pid=0, age=3), mk(pid=3, conf=32), mk(pid=4, conf=31), mk(pid=5, conf=33), mk(pid=6, fit=-1),
              mk(pid=7, fit=-1, energy=0), mk(pid=8, fit=-2, flags=0x04), mk(pid=9, fit=0), mk(pid=10, conf=-1)]
    assert check.place_counts(places) == {'places': 11, 'places without a player': 1, 'places of an unavailable player': 3, 'places of a player at the cap of the confidence': 2,
                                          'places of a player of the age 17 or less': 1, 'places of an available player with a negative fitness': 1}
    assert sum(check.place_counts([]).values()) == 0
    young = mk(pid=1, age=3)
    assert check.place_counts([young])['places of a player of the age 17 or less'] == 1
    assert check.place_counts([young._replace(p8=bytes([0, 0x11, 0x00, 0, 0, 0, 0, 0]))])['places of a player of the age 17 or less'] == 1


def test_the_account_of_the_age_reads_the_second_byte_of_the_first_record():
    p8 = bytearray(8)
    p8[1], p8[2] = 40, 5
    assert check.place_counts([mk(pid=1, age=40)._replace(p8=bytes(p8))])['places of a player of the age 17 or less'] == 0


def test_the_account_of_the_fitness_reads_the_eighth_byte_of_the_second_record():
    q = mk(pid=1, fit=20)
    p15 = bytearray(q.p15)
    p15[6] = 0xFF
    p15[8] = 7
    assert check.place_counts([q._replace(p15=bytes(p15))])['places of an available player with a negative fitness'] == 0
    p15[7] = 0xFF
    assert check.place_counts([q._replace(p15=bytes(p15))])['places of an available player with a negative fitness'] == 1


# ---------------------------------------------------------------- the first team of a saved game

def save_module():
    s = importlib.util.spec_from_file_location('save', ROOT / 'tools/data/save.py')
    mod = importlib.util.module_from_spec(s)
    s.loader.exec_module(mod)
    return mod


def put(img, offset, value, size=1):
    img[offset:offset + size] = value.to_bytes(size, 'little', signed=value < 0)


def synthetic(club=7, ids=tuple(range(1, 12)), tactics=0x43, human=1, money=123456):
    """A saved game (zero elsewhere): the human manager 1 with the club, its eleven first-team ids, the players' records, the tactics byte."""
    b = check.blocks()
    img = bytearray(save_module().SIZE)
    g = b['[DS:D7D2]']
    put(img, g + 4, human)
    put(img, b['DS:DCBA'] + human - 1, club)
    put(img, b['[DS:DCC4]'] + 94 * (human - 1) + 82, money, 4)
    rec = b['[DS:D7C2]'] + 62 * (club - 1)
    for k, pid in enumerate(ids):
        put(img, rec + 2 * k, pid, 2)
        p8, p15 = b['[DS:D7BA]'] + 8 * pid, b['[DS:D7BE]'] + 15 * pid
        img[p8:p8 + 8] = bytes([club, 25, 100, 0, 0, 7, 1 if k else 0, 1])
        img[p15:p15 + 15] = bytes([0, 0, 0, 0, 0, 0, 10, 5, 20, 0, 0, 0, 0, 0, 0])
    put(img, rec + 0x39, tactics)
    put(img, rec + 0x38, 0x99)
    return check.T225.Image(bytes(img))


def test_the_first_team_is_the_eleven_words_of_the_clubs_record():
    im = synthetic()
    places, values, tactics = check.squad_of(im, 7)
    assert [p.pid for p in places] == list(range(1, 12)) and tactics == 0x43
    assert all(p.p8 == bytes([7, 25, 100, 0, 0, 7, 1 if p.pid > 1 else 0, 1]) and len(p.p8) == 8 for p in places)
    assert all(p.p15 == bytes([0, 0, 0, 0, 0, 0, 10, 5, 20, 0, 0, 0, 0, 0, 0]) and len(p.p15) == 15 for p in places)
    assert set(values) == set(range(1, 12))
    assert all(values[pid] == check.T213.value_of(im.img, pid) for pid in values)
    assert check.squad_of(im, 7, tactics_at=0x38)[2] == 0x99


def test_an_empty_place_has_no_value_and_a_club_is_its_own_record():
    im = synthetic(ids=(1, 0, 3), tactics=1)
    places, values, tactics = check.squad_of(im, 7)
    assert [p.pid for p in places[:3]] == [1, 0, 3] and [p.pid for p in places[3:]] == [0] * 8
    assert set(values) == {1, 3}
    assert check.squad_of(im, 8)[0][0].pid == 0 and check.squad_of(im, 8)[2] == 0


def test_the_saved_game_draws_the_committed_panel_of_its_money():
    im = synthetic()
    places, values, tactics = check.squad_of(im, 7)
    avg = check.averages(places)
    p = check.panel_of('Rangers', places, values, tactics)
    assert p.formation == '10-0-0' and p.tactics == 0x43 and p.club == 'Rangers'
    text = '\n'.join(check.blank(l) for l in check.draw(p)[:check.ROWS])
    states = [('x', im, 'sha')]
    pairs = {123456: {('Rangers', text)}}
    assert check.explained(states, pairs) == [('x', True)]
    assert check.explained(states, {123456: {('Rangers', text.replace('10-0-0', '9-1-0'))}}) == [('x', False)]
    assert check.explained(states, {123457: {('Rangers', text)}}) == [('x', False)]
    assert check.explained(states, {}) == [('x', False)]
    assert check.explained(states, {123456: {('Other', text), ('Rangers', text)}}) == [('x', True)]
    assert avg['energy'] == 20 and check.averages(places, divisor=1)['energy'] == 220
    assert check.explained(states, pairs, divisor=1) == [('x', False)]
    assert check.explained(states, pairs, reverse=True) == [('x', False)]
    assert check.explained(states, pairs, tactics_at=0x38) == [('x', False)]


def test_the_controls_are_the_seven_changed_readings():
    assert list(check.CONTROLS) == ['the unavailable players counted', 'the confidence capped at 31', 'the averages over ten places', 'the formation read attack first',
                                    'the tactics in the opposite order', 'the tactics byte at +0x38', 'the hardness as the byte p8[5]']
    assert check.CONTROLS['the unavailable players counted'] == dict(skip=False)
    assert check.CONTROLS['the confidence capped at 31'] == dict(cap=31)
    assert check.CONTROLS['the averages over ten places'] == dict(divisor=10)
    assert check.CONTROLS['the formation read attack first'] == dict(groups=(3, 2, 1))
    assert check.CONTROLS['the tactics in the opposite order'] == dict(reverse=True)
    assert check.CONTROLS['the tactics byte at +0x38'] == dict(tactics_at=0x38)
    assert check.CONTROLS['the hardness as the byte p8[5]']['hardness'](bytes([0, 0, 0, 1, 0, 9, 0, 0])) == 9
    assert check.UNWITNESSED == {'the team value from the age 17': dict(age=0x10), 'the team value from the age 19': dict(age=0x12)}


# ---------------------------------------------------------------- the record

def test_the_record_agrees_with_the_corpus():
    rec = json.loads(REC.read_text())
    panels, pairs, other, beside = check.corpus_panels()
    counts, bad = check.invariants(panels, pairs)
    counts['records of another view of the panel'] = other
    counts['records of the panel beside another left panel'] = beside
    assert bad == [] and rec['counts'] == counts and rec['task'] == 'T228'
    assert rec['counts']['panels'] == 348 and rec['counts']['records'] == 2751
    assert rec['states']['saved games'] == 12


def test_the_record_is_never_overwritten(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['check.py', '--record'])
    with pytest.raises(SystemExit) as e:
        check.main()
    assert 'records are immutable' in str(e.value) or REC.exists() is False


# ---------------------------------------------------------------- the saved games (private)

pytestmark_saves = pytest.mark.skipif(not HAVE_SAVES, reason='no saved games under .cache/saves')


@pytestmark_saves
def test_the_twelve_saved_games_draw_a_committed_panel_of_their_money():
    panels, pairs, _, _ = check.corpus_panels()
    sts = check.states()
    assert len(sts) == 12
    assert all(ok for _, ok in check.explained(sts, pairs))
    counts, bad = check.state_counts(panels, pairs)
    assert bad == [] and json.loads(REC.read_text())['states'] == counts
    assert counts['saved games drawn as the committed panel'] == 12
    for key in check.CONTROLS:
        assert counts[f'saved games drawn as the committed panel with {key}'] < 12
    for key in check.UNWITNESSED:
        assert counts[f'saved games drawn as the committed panel with {key}'] == 12


@pytestmark_saves
def test_every_club_of_every_saved_game_obeys_the_rules():
    counts, bad = check.survey(check.states())
    assert bad == [] and counts['clubs'] == 12 * 176 and counts['places'] == 12 * 176 * 11
    assert counts['places without a player'] == 1 and counts['places of an unavailable player'] == 190
    assert counts['places of a player at the cap of the confidence'] == 1364


@pytestmark_saves
def test_a_control_the_saved_games_cannot_refuse_is_reported(monkeypatch):
    panels, pairs, _, _ = check.corpus_panels()
    monkeypatch.setitem(check.CONTROLS, 'the same reading', dict())
    counts, bad = check.state_counts(panels, pairs)
    assert bad == ['control not refused: the same reading']
    assert counts['saved games drawn as the committed panel with the same reading'] == 12


@pytestmark_saves
def test_the_survey_refuses_a_value_outside_the_rules(monkeypatch):
    monkeypatch.setitem(check.INDEXES, 'hardness', (0, 1))
    counts, bad = check.survey(check.states()[:1])
    assert any('the index of the hardness' in b for b in bad)
    monkeypatch.setitem(check.INDEXES, 'hardness', (0, 36))
    monkeypatch.setattr(check, 'panel_rules', lambda p: ['the formation'])
    assert any('club 1: the formation' in b for b in check.survey(check.states()[:1])[1])
