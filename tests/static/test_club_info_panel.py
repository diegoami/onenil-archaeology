"""T230 (F227): the main screen's middle panel, view 1: the support, the cash, the drawing of the club information, the reading of a panel, the values read from a saved game, the controls and the record."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t230_check", ROOT / "runs/T230/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T230/panel-r0001.json'
HAVE_SAVES = (ROOT / '.cache/saves/new-season/SAVE1.1-0').exists()
Panel, Values = check.Panel, check.Values
MAIN = ROOT / 'runs/T45/session-r0001/step-0016.json'          # a committed main screen: the panel of Blackburn R with the second block
JOB = ROOT / 'runs/T53/session-r0001/step-0029.json'           # a committed application screen: the panel of Aston Villa
SAMPLE = Panel('Blackburn R', 'ENGLAND', 'PREMIER LEAGUE', 1, 31000, 'very good', 18, 452000, 2920000)
OTHER = Panel('Manchester City', 'ENGLAND', 'DIVISION ONE', 1, 28000, 'huge', 17, None, None)


def text_of(p):
    return '\n'.join(check.blank(l) for l in check.draw(p)[:check.ROWS])


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 603


def test_a_changed_cited_text_is_refused(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    assert check.listing_errors() == [f'{f} {a}: {t} x']
    monkeypatch.setattr(check, 'CITED', [(f, '0000', t)])
    assert len(check.listing_errors()) == 1


def test_the_string_is_the_listings_text_and_a_changed_one_is_refused(monkeypatch):
    assert check.string_errors() == []
    f, a, t = check.STRINGS[0]
    assert (f, a, t) == ('seg_1B55_05.asm', '2EF8', '\x02')
    monkeypatch.setattr(check, 'STRINGS', [(f, a, 'x')])
    assert len(check.string_errors()) == 1
    monkeypatch.setattr(check, 'STRINGS', [(f, '0000', t)])
    assert len(check.string_errors()) == 1


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert len(check.TABLE_SHAS) == 7
    base = dict(check.DS)
    for (a, n) in check.TABLE_SHAS:
        for off in (0, n - 1):
            patched = dict(base)
            patched[a + off] += 1
            monkeypatch.setattr(check, 'DS', patched)
            assert check.table_errors() == [f'DS:{a:X}']


def test_the_constants_of_the_routine():
    assert (check.ROWS, check.FIRST, check.LAST, check.SCREEN_ROWS, check.SCREEN_COLS, check.FIELD, check.RIGHT) == (24, 22, 55, 25, 80, 15, 53)
    assert (check.NAME_ROW, check.STRIP_ROW, check.STRIPS, check.STRIP_COLUMNS, check.STRIP) == (4, 6, 3, 0x108B, '☻')
    assert (check.COUNTRY_ROW, check.LEAGUE_ROW, check.POSITION_ROW, check.CAPACITY_ROW, check.SUPPORT_ROW, check.SQUAD_ROW) == (8, 10, 12, 14, 16, 18)
    assert (check.CASH, check.OVERDRAFT, check.CLUB_RECORD, check.SQUAD_AT, check.POSITION_AT, check.LEAGUE_AT) == ((20, 54), (22, 54), 62, 0x32, 0x36, 0x37)
    assert (check.COUNTRIES, check.COUNTRY_NAMES, check.LEAGUES, check.SUPPORT_AT, check.WORDS_AT) == (0x9A2C, 129, 0xDCE6, 0x93EC, 0x8A0C)
    assert (check.SUPPORT_DIVISOR, check.SUPPORT_CAP, check.CAPACITY_UNIT, check.START_UNIT, check.START_FACTOR) == (18, 11, 1000, 800, 2)
    assert (check.TEXT_FIRST, check.NUMBER_FIRST, check.MONEY_LABEL) == (39, 40, 'Cash available')
    assert [check.DS[check.STRIP_COLUMNS + k] for k in range(4)] == [0, 49, 51, 53]


# ---------------------------------------------------------------- the values

SUPPORT = ['tiny', 'very small', 'small', 'low', 'poor', 'fair', 'good', 'very good', 'big', 'very big', 'huge', 'massive']


def test_the_support_is_the_word_of_the_fans_byte_by_18_at_most_11():
    assert [check.support_word(18 * k) for k in range(12)] == SUPPORT
    assert [check.support_word(18 * k + 17) for k in range(12)] == SUPPORT
    assert check.support_word(255) == 'massive' and check.support_word(18 * 11 - 1) == 'huge' and check.support_word(18 * 11) == 'massive'
    assert check.support_word(0) == 'tiny' and check.support_word(17) == 'tiny' and check.support_word(18) == 'very small'
    assert check.support_word(133) == 'very good'
    assert check.support_word(133, divisor=16) == 'big' and check.support_word(133, divisor=20) == 'good'
    assert check.support_word(255, cap=10) == 'huge' and check.support_word(255, cap=5) == 'fair'
    assert check.SUPPORT_SET == set(SUPPORT) and len(check.COUNTRY_SET) == 129


def test_the_start_cash_is_the_rating_twice_the_strength_and_the_fans_times_800():
    assert check.start_cash(139, 154, 133) == 452000
    assert check.start_cash(139, 154, 133, with_fans=False) == 452000 - 133 * 800
    assert check.start_cash(139, 154, 133, factor=1) == (139 + 154 + 133) * 800
    assert check.start_cash(139, 154, 133, unit=400) == 226000
    assert check.start_cash(0, -62, 0) == -62 * 800
    big = check.start_cash(255, 255, 255, unit=10 ** 7)
    assert big == check.T207.w32(1020 * 10 ** 7) and big != 1020 * 10 ** 7


def blank_image():
    save = importlib.util.spec_from_file_location('save', ROOT / 'tools/data/save.py')
    mod = importlib.util.module_from_spec(save)
    save.loader.exec_module(mod)
    return bytearray(mod.SIZE)


def put(img, offset, value, size=1):
    img[offset:offset + size] = value.to_bytes(size, 'little', signed=value < 0)


def synthetic(club=7, chairman=3, rating=100, strength=90, place=3, squad=18, league=1, thousands=31, fans=133, first=0, first_byte5=0):
    """A saved game (zero elsewhere): the club's record and blocks and its chairman's entry."""
    b = check.blocks()
    img = blank_image()
    rec = b['[DS:D7C2]'] + 62 * (club - 1)
    put(img, rec, first, 2)
    put(img, rec + 0x30, chairman, 2)
    img[rec + 0x32] = squad
    img[rec + 0x33] = strength
    img[rec + 0x36] = place
    img[rec + 0x37] = league
    img[b['[DS:DCC8]'] + 4 * chairman + 2] = rating
    img[b['DS:D9E6'] + club - 1] = thousands
    img[b['DS:D936'] + club - 1] = fans
    img[b['[DS:D7BA]'] + 8 * first + 5] = first_byte5
    return check.T225.Image(bytes(img))


def test_the_values_are_read_from_the_record_and_the_blocks_of_the_club():
    v = check.values_of(synthetic(), 7)
    assert v == Values(3, 31000, 'very good', 18, 1, 2 * 1000000, (200 + 100 + 133) * 800)
    assert check.values_of(synthetic(squad=255, place=255, league=4, thousands=255, fans=255), 7)[:5] == (255, 255000, 'massive', 255, 4)
    w = check.values_of(synthetic(club=1, place=0, first=5, first_byte5=20), 1)
    assert w.position == 0 and w.overdraft == 2 * check.T207.club_value(100, 90, 20) and w.start_cash == check.start_cash(100, 0xB1 - 90 + 0x10 - 20, 133)
    assert check.values_of(synthetic(club=176), 176).squad == 18
    assert check.values_of(synthetic(club=176, thousands=40), 176).capacity == 40000 and check.values_of(synthetic(club=175, thousands=40), 175).capacity == 40000


def test_a_changed_reading_changes_the_value():
    im = synthetic()
    base = check.values_of(im, 7)
    assert check.values_of(im, 7, divisor=16).support == 'big'
    assert check.values_of(im, 7, unit=100).capacity == 3100
    assert check.values_of(im, 7, factor=1).overdraft == 1000000
    assert check.values_of(im, 7, position_at=check.LEAGUE_AT).position == 1
    assert check.values_of(im, 7, squad_at=check.POSITION_AT).squad == 3
    assert check.values_of(im, 7, start_factor=1).start_cash == (100 + 100 + 133) * 800
    assert check.values_of(im, 7, with_fans=False).start_cash == (200 + 100) * 800
    assert check.values_of(im, 7, start_unit=400).start_cash == base.start_cash // 2
    assert check.values_of(synthetic(fans=255), 7, cap=10).support == 'huge'


# ---------------------------------------------------------------- the drawing

def test_the_name_is_over_a_dashed_field_both_right_aligned():
    lines = check.draw(SAMPLE)
    assert len(lines) == 25
    assert lines[3].rstrip().endswith('Name           ----Blackburn R │')
    assert check.draw(OTHER)[3].rstrip().endswith('Name           Manchester City │')
    assert check.draw(SAMPLE._replace(name='A'))[3].rstrip().endswith('Name           ' + '-' * 14 + 'A │')


def test_the_three_strips_are_the_faces_at_their_columns():
    lines = check.draw(SAMPLE)
    assert lines[5][48] == lines[5][50] == lines[5][52] == '☻'
    assert lines[5].count('☻') == 3 and lines[5].rstrip().endswith('☻ ☻ ☻ │')


def test_the_six_values_end_on_the_column_53():
    lines = check.draw(SAMPLE)
    for row, text in ((8, 'ENGLAND'), (10, 'PREMIER LEAGUE'), (12, '1'), (14, '31000'), (16, 'very good'), (18, '18')):
        assert lines[row - 1][53 - len(text):53] == text and lines[row - 1][53] == ' ' and lines[row - 1][53 - len(text) - 1] == ' '
    assert check.draw(SAMPLE._replace(position=255, capacity=255000, squad=255))[11][50:53] == '255'


def test_the_labels_are_the_stored_screens():
    tpl = check.T221.template(0x23D8)
    lines = check.draw(OTHER)
    for r in range(3, 20):
        assert lines[r - 1][:30].rstrip() == tpl[r - 1][:30].rstrip()
    assert [l.rstrip() for l in lines[19:]] == [''] * 6 and [l.rstrip() for l in lines[:2]] == ['', '']
    assert tpl[3].strip() == '\u2502 Name                           \u2502' and tpl[17].strip() == '\u2502 Squad size                     \u2502'


def test_the_second_block_is_drawn_over_the_first_when_there_is_cash():
    with_block = check.draw(SAMPLE)
    without = check.draw(SAMPLE._replace(cash=None, overdraft=None))
    tpl = check.T221.template(0x2522)
    for r in (19, 20, 21, 22, 23):
        assert with_block[r - 1][:55].rstrip() == tpl[r - 1].rstrip() or r in (20, 22)
    assert with_block[:18] == without[:18] and without[18].strip().startswith('└') and with_block[18].strip().startswith('├──────────────┬')
    assert 'Cash available' in with_block[19] and 'Max. overdraft' in with_block[21] and 'Cash' not in ''.join(without)
    assert with_block[23] == without[23] and with_block[24] == without[24]
    assert with_block[19].rstrip().endswith('│4│5│2,0│0│0│') and with_block[21].rstrip().endswith('│2,9│2│0,0│0│0│')


def test_the_money_is_drawn_by_101e():
    assert check.draw(SAMPLE._replace(cash=-48000))[19].rstrip().endswith('│-│4│8,0│0│0│')
    assert check.draw(SAMPLE._replace(cash=391527))[19].rstrip().endswith('│3│9│1,5│2│7│')
    assert check.draw(SAMPLE._replace(cash=0))[19].rstrip().endswith('│0│')
    assert check.draw(SAMPLE._replace(cash=999))[19].rstrip().endswith('│9│9│9│')


# ---------------------------------------------------------------- the reading of a panel

def test_a_panel_drawn_from_its_values_is_read_back():
    for p in (SAMPLE, OTHER, SAMPLE._replace(cash=-48000), SAMPLE._replace(cash=0, overdraft=0), SAMPLE._replace(position=255, capacity=255000, squad=255),
              SAMPLE._replace(cash=99999999, overdraft=2000000), SAMPLE._replace(cash=-9999999), SAMPLE._replace(name='A', country='UNKNOWN')):
        assert check.read(text_of(p)) == p
        assert check.differences(text_of(p)) == [] and check.explain(text_of(p)) == []


def test_the_reading_ignores_the_cells_around_the_values():
    text = text_of(SAMPLE).split('\n')
    for row in (4, 8, 10, 12, 14, 16, 18):
        lines = list(text)
        lines[row - 1] = lines[row - 1][:53] + 'X' + lines[row - 1][54:]               # the column 54: not read
        assert check.read('\n'.join(lines)) == SAMPLE
        lines[row - 1] = lines[row - 1][:20] + 'X' + lines[row - 1][21:]               # the column 21: not read
        assert check.read('\n'.join(lines)) == SAMPLE
    lines = list(text)
    lines[3] = lines[3][:37] + 'X' + lines[3][38:]                                      # the column 38: before the field
    assert check.read('\n'.join(lines)) == SAMPLE
    lines = list(text)
    lines[13] = lines[13][:38] + 'X' + lines[13][39:]                                   # the column 39: the label of the capacity
    assert check.read('\n'.join(lines)) == SAMPLE


def test_the_reading_takes_the_first_cell_of_the_widest_text():
    wide = SAMPLE._replace(country='A' * 15, league='B' * 15, support='C' * 15)
    assert check.read(text_of(wide)) == wide
    lines = text_of(SAMPLE).split('\n')
    lines[7] = lines[7][:38] + 'Z' + lines[7][39:]                                       # the column 39 of the country row
    assert check.read('\n'.join(lines)).country == 'Z' + ' ' * 7 + 'ENGLAND'


def test_the_money_is_read_off_the_digit_cells_only():
    pad = lambda text: [l.ljust(80) for l in text.split('\n')]
    rows = pad(text_of(SAMPLE))
    assert check.read_money(rows, 20) == 452000 and check.read_money(rows, 22) == 2920000
    neg = pad(text_of(SAMPLE._replace(cash=-48000)))
    assert check.read_money(neg, 20) == -48000
    plain = pad(text_of(SAMPLE._replace(cash=None, overdraft=None)))
    assert check.read_money(plain, 20) is None
    commas = [r.replace(',', 'x') for r in rows]
    assert check.read_money(commas, 20) == 452000


def test_a_number_is_all_digits_or_nothing():
    assert check.number('18') == 18 and check.number('') is None and check.number('1x') is None and check.number('-1') is None


def test_the_second_block_is_read_when_its_label_is():
    assert check.read(text_of(SAMPLE)).cash == 452000 and check.read(text_of(OTHER)).cash is None and check.read(text_of(OTHER)).overdraft is None
    lines = text_of(SAMPLE).split('\n')
    lines[19] = lines[19].replace('Cash available', 'Cash availabxx')
    assert check.read('\n'.join(lines)).cash is None


def test_a_changed_cell_is_a_difference_in_its_row():
    text = text_of(SAMPLE)
    changed = text.split('\n')
    changed[3] = changed[3].replace('Name', 'Nane')
    assert [r for r, _, _ in check.differences('\n'.join(changed))] == [4]
    assert check.explain('\n'.join(changed))[0].startswith('row 4: drawn ')
    other = text.split('\n')
    other[5] = other[5].replace('☻ ☻', '☻ x')
    assert [r for r, _, _ in check.differences('\n'.join(other))] == [6]


def test_a_panel_that_does_not_read_is_one_difference():
    lines = text_of(SAMPLE).split('\n')
    lines[11] = lines[11][:48] + 'xx' + lines[11][50:]
    assert check.differences('\n'.join(lines)) == [(0, 'a value', 'unreadable')]
    nodigits = text_of(SAMPLE).split('\n')
    nodigits[19] = nodigits[19][:36] + ' ' * 18
    assert check.differences('\n'.join(nodigits)) == [(0, 'a value', 'unreadable')]
    both = text_of(SAMPLE).split('\n')
    both[19] = both[19][:36] + ' ' * 18
    both[21] = both[21][:36] + ' ' * 18
    assert check.differences('\n'.join(both)) == [(0, 'a value', 'unreadable')]
    for row, at in ((14, 49), (18, 50)):
        broken = text_of(SAMPLE).split('\n')
        broken[row - 1] = broken[row - 1][:at] + 'xx' + broken[row - 1][at + 2:]
        assert check.differences('\n'.join(broken)) == [(0, 'a value', 'unreadable')]


def test_the_blank_keeps_the_cells_of_the_panel():
    line = 'L' * 21 + 'M' * 34 + 'R' * 10
    assert check.blank(line) == ' ' * 21 + 'M' * 34
    assert check.blank('short') == ''
    assert check.blank(' ' * 25 + 'x') == ' ' * 25 + 'x'


# ---------------------------------------------------------------- the rules of a panel

def test_the_rules_of_a_panel():
    assert check.panel_rules(SAMPLE) == [] and check.panel_rules(OTHER) == []
    assert check.panel_rules(SAMPLE._replace(name='')) == ['the name'] and check.panel_rules(SAMPLE._replace(name='A')) == []
    assert check.panel_rules(SAMPLE._replace(name='A' * 15)) == [] and check.panel_rules(SAMPLE._replace(name='A' * 16)) == ['the name']
    assert check.panel_rules(SAMPLE._replace(country='ATLANTIS')) == ['the country']
    assert check.panel_rules(SAMPLE._replace(league='')) == ['the league'] and check.panel_rules(SAMPLE._replace(league='B' * 15)) == []
    assert check.panel_rules(SAMPLE._replace(league='B')) == []
    assert check.panel_rules(SAMPLE._replace(league='B' * 16)) == ['the league']
    assert check.panel_rules(SAMPLE._replace(capacity=31001)) == ['the capacity'] and check.panel_rules(SAMPLE._replace(capacity=0)) == []
    assert check.panel_rules(SAMPLE._replace(support='great')) == ['the support']
    assert check.panel_rules(SAMPLE._replace(overdraft=10000)) == ['the overdraft'] and check.panel_rules(SAMPLE._replace(overdraft=20000)) == []
    assert check.panel_rules(SAMPLE._replace(overdraft=0)) == []


def test_the_invariants_count_the_panels_and_refuse_a_broken_one():
    other = SAMPLE._replace(name='Everton', cash=-48000, position=2)
    panels = {text_of(SAMPLE): ['a', 3], text_of(OTHER): ['b', 2], text_of(other): ['c', 1]}
    main = {text_of(SAMPLE), text_of(other)}
    counts, bad = check.invariants(panels, {}, main)
    assert bad == [] and counts == {'clubs': 3, 'countries': 1, 'leagues': 2, 'negative cash': 1, 'panels': 3, 'panels of the main screen': 2, 'panels with the second block': 2,
                                    'records': 6, 'screens of the left panels paired': 0, 'support words': 2}
    assert check.invariants(panels, {}, main | {text_of(OTHER)})[1] == [('b', 'the second block is drawn on the main screen only')]
    for cash, negative in ((0, 0), (-1, 1), (1, 0)):
        edge = SAMPLE._replace(cash=cash)
        assert check.invariants({text_of(edge): ['a', 1]}, {}, {text_of(edge)})[0]['negative cash'] == negative
    assert check.invariants(panels, {}, {text_of(OTHER)})[1][0] == ('a', 'the second block is drawn on the main screen only')
    broken = text_of(SAMPLE).replace('very good', 'very goox')
    assert check.invariants({broken: ['a', 1]}, {}, set()) == ({}, [('a', 'the support')])
    wrong = SAMPLE._replace(country='ATLANTIS')
    assert check.invariants({text_of(wrong): ['a', 1]}, {}, {text_of(wrong)}) == ({}, [('a', 'the country')])
    unexplained = text_of(SAMPLE).replace('Name', 'Nane')
    assert check.invariants({unexplained: ['a', 1]}, {}, set())[1][0][1].startswith('row 4: drawn ')


def test_the_cash_and_the_title_are_the_left_panels():
    panels = {text_of(SAMPLE): ['a', 3]}
    main = {text_of(SAMPLE)}
    assert check.invariants(panels, {452000: {('Blackburn R', text_of(SAMPLE))}}, main)[1] == []
    assert check.invariants(panels, {452000: {('Everton', text_of(SAMPLE))}}, main)[1] == [(452000, "the title is not the left panel's club")]
    assert check.invariants(panels, {452001: {('Blackburn R', text_of(SAMPLE))}}, main)[1] == [(452001, "the cash is not the left panel's money")]
    counts, bad = check.invariants(panels, {452000: {('Blackburn R', text_of(SAMPLE))}}, main)
    assert counts['screens of the left panels paired'] == 1


# ---------------------------------------------------------------- the corpus

def record_text(lines):
    return json.dumps({'text': '\n'.join(lines)})


def write(tmp, rel, content):
    f = tmp / 'runs' / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(content)


def committed(path):
    return json.loads(path.read_text())['text'].split('\n')


def test_the_corpus_is_the_panels_of_the_records_that_show_the_club_information(monkeypatch, tmp_path):
    main, job = committed(MAIN), committed(JOB)
    write(tmp_path, 'a/step-0001.json', record_text(main))
    write(tmp_path, 'a/step-0002.json', record_text(main))
    write(tmp_path, 'b/step-0001.json', record_text(job))
    over = list(main)
    over[2] = over[2][:21] + 'X' + over[2][22:]
    write(tmp_path, 'c/step-0001.json', record_text(over))                       # something over the frame's corner
    write(tmp_path, 'c/step-0002.json', record_text(main[:24]))                  # 24 rows: not a screen
    write(tmp_path, 'c/step-0003.json', json.dumps({'other': 'Stadium capacity'}))   # no text
    write(tmp_path, 'c/step-0004.json', json.dumps(['Stadium capacity']))        # not a record
    write(tmp_path, 'c/step-0005.json', record_text(['x'] * 25))                 # without the label
    nolabel = list(main)
    nolabel[17] = nolabel[17].replace('Squad size', 'Squad')
    write(tmp_path, 'c/step-0006.json', record_text(nolabel))                    # without the label of the squad size
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    panels, pairs, main_keys, other, over_count = check.corpus_panels()
    assert sorted(v[1] for v in panels.values()) == [1, 2] and len(main_keys) == 1 and other == 1 and over_count == 2
    assert {v[0] for v in panels.values()} == {'runs/a/step-0001.json', 'runs/b/step-0001.json'}
    assert all(len(k.split('\n')) == 24 and all(l[:21].strip() == '' for l in k.split('\n')) and all(len(l) <= 55 for l in k.split('\n')) for k in panels)
    assert sum(len(g) for g in pairs.values()) == 1


def test_a_record_with_something_over_the_panel_is_counted_not_read(monkeypatch, tmp_path):
    main = committed(MAIN)
    over = list(main)
    over[2] = over[2][:21] + 'X' + over[2][22:]
    write(tmp_path, 'c/step-0001.json', record_text(over))
    write(tmp_path, 'c/step-0002.json', record_text(main))
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    panels, pairs, main_keys, other, over_count = check.corpus_panels()
    assert len(panels) == 1 and over_count == 1 and other == 0
    squad = list(main)
    squad[17] = squad[17].replace('Squad size', 'Squad  xxx')
    write(tmp_path, 'c/step-0003.json', record_text(squad))
    assert check.corpus_panels()[4] == 2


def test_the_committed_corpus_is_the_5_panels_of_33_records():
    panels, pairs, main_keys, other, over = check.corpus_panels()
    assert len(panels) == 5 and sum(n for _, n in panels.values()) == 33 and len(main_keys) == 3 and other == 5 and over == 0
    counts, bad = check.invariants(panels, pairs, main_keys)
    assert bad == [] and counts['panels'] == 5 and counts['records'] == 33 and counts['clubs'] == 3 and counts['screens of the left panels paired'] == 3
    assert all(check.explain(t) == [] and check.panel_rules(check.read(t)) == [] for t in panels)
    assert sorted(check.read(t).cash for t in panels if check.read(t).cash is not None) == [-48000, 391527, 452000]
    assert sorted(len(v) for v in pairs.values()) == [1, 1, 1]


def test_the_committed_main_screens_show_the_human_club_and_its_cash():
    panels, pairs, main_keys, _, _ = check.corpus_panels()
    for money, group in pairs.items():
        for club, text in group:
            p = check.read(text)
            assert p.name == club and p.cash == money and text in main_keys and p.overdraft == 2920000


# ---------------------------------------------------------------- the states

def drawing_of(v, **kw):
    return Panel('Everton', 'ENGLAND', 'PREMIER LEAGUE', v.position, v.capacity, v.support, v.squad, kw.get('cash'), v.overdraft if kw.get('cash') is not None else None)


def test_the_panel_shows_the_values_of_the_club():
    v = Values(3, 31000, 'very good', 18, 1, 2000000, 0)
    p = Panel('x', 'c', 'l', 3, 31000, 'very good', 18, None, None)
    assert check.shows(p, v) and check.shows(p._replace(cash=5, overdraft=2000000), v)
    for field, value in (('position', 4), ('capacity', 30000), ('support', 'big'), ('squad', 17), ('overdraft', 2020000)):
        assert not check.shows(p._replace(cash=5, **{field: value}), v)
    assert check.shows(p._replace(overdraft=None), v._replace(overdraft=1))
    assert not check.shows(p._replace(overdraft=2000000), v._replace(overdraft=1))


def test_the_matches_are_the_clubs_whose_values_the_panel_shows():
    states = [('x', synthetic(club=7), 'sha'), ('y', synthetic(club=9, thousands=40), 's')]
    v = check.values_of(states[0][1], 7)
    text = text_of(drawing_of(v, cash=100))
    found = check.matches({text: ['f', 1]}, states)
    assert found == {text: [('x', 7)]}
    other = text_of(drawing_of(check.values_of(states[1][1], 9)))
    assert check.matches({other: ['f', 1]}, states)[other] == [('y', 9)]
    assert check.matches({text: ['f', 1]}, states, divisor=16) == {text: []}
    assert check.matches({text: ['f', 1]}, states, unit=100) == {text: []}


def test_every_club_of_the_save_is_a_candidate():
    empty = [('x', check.T225.Image(bytes(blank_image())), 's')]
    zero = Panel('x', 'ENGLAND', 'l', 0, 0, 'tiny', 0, None, None)
    found = check.matches({text_of(zero): ['f', 1]}, empty)[text_of(zero)]
    assert [c for _, c in found] == list(range(1, check.T225.CLUBS + 1))
    for club in (1, check.T225.CLUBS):
        s = [('x', synthetic(club=club, thousands=40), 's')]
        p = zero._replace(position=3, capacity=40000, support='very good', squad=18)
        assert check.matches({text_of(p): ['f', 1]}, s)[text_of(p)] == [('x', club)]


def test_the_drawing_from_the_values_is_the_panel():
    v = check.values_of(synthetic(), 7)
    p = drawing_of(v, cash=-5)
    text = text_of(p)
    assert check.drawn_by(text, v)
    assert not check.drawn_by(text, v._replace(position=9)) and not check.drawn_by(text, v._replace(capacity=1000)) and not check.drawn_by(text, v._replace(support='tiny'))
    assert not check.drawn_by(text, v._replace(squad=1)) and not check.drawn_by(text, v._replace(overdraft=0))
    plain = text_of(drawing_of(v))
    assert check.drawn_by(plain, v) and check.drawn_by(plain, v._replace(overdraft=0))


def test_the_triples_are_the_panel_the_state_and_the_club():
    assert check.triples({'t': [('a', 1), ('b', 2)], 'u': []}) == {('t', 'a', 1), ('t', 'b', 2)}


def test_the_state_matches_say_whether_the_club_draws_the_panel(monkeypatch):
    states = [('x', synthetic(club=7), 'sha')]
    v = check.values_of(states[0][1], 7)
    text = text_of(drawing_of(v, cash=100))
    assert check.state_matches({text: ['f', 1]}, states) == [('x', 7, True)]
    assert check.state_matches({text: ['f', 1]}, states, divisor=16) == []
    monkeypatch.setattr(check, 'drawn_by', lambda t, vv: False)
    assert check.state_matches({text: ['f', 1]}, states) == [('x', 7, False)]


def test_the_league_bytes_and_names_are_one_to_one():
    check._STATES[:] = [('x', synthetic(club=7, league=1), 's'), ('y', synthetic(club=8, league=2), 's')]
    a = text_of(drawing_of(check.values_of(check._STATES[0][1], 7))._replace(league='PREMIER LEAGUE'))
    b = text_of(drawing_of(check.values_of(check._STATES[1][1], 8))._replace(league='DIVISION ONE'))
    names, bad = check.learn({}, {a: [('x', 7)], b: [('y', 8)]})
    assert names == {1: 'PREMIER LEAGUE', 2: 'DIVISION ONE'} and bad == []
    c = text_of(drawing_of(check.values_of(check._STATES[0][1], 7))._replace(league='DIVISION TWO'))
    names, bad = check.learn({}, {a: [('x', 7)], c: [('x', 7)]})
    assert bad == ['the league byte 1 shows PREMIER LEAGUE and DIVISION TWO']
    names, bad = check.learn({}, {a: [('x', 7)], b: [('x', 7)]})
    assert 'a league name for two bytes' not in bad
    check._STATES[:] = [('x', synthetic(club=7, league=1), 's'), ('y', synthetic(club=8, league=2, squad=17), 's')]
    d = text_of(drawing_of(check.values_of(check._STATES[1][1], 8))._replace(league='PREMIER LEAGUE'))
    assert check.learn({}, {a: [('x', 7)], d: [('y', 8)]})[1] == ['a league name for two bytes']
    check._STATES[:] = []


def test_the_states_are_cached_once(monkeypatch):
    check._STATES[:] = []
    calls = []
    monkeypatch.setattr(check, 'states', lambda: calls.append(1) or [('x', None, 's')])
    assert check.states_cache() == [('x', None, 's')] and check.states_cache() == [('x', None, 's')] and calls == [1]
    check._STATES[:] = []


def test_the_survey_counts_the_branches_and_refuses_a_broken_value(monkeypatch):
    sts = [('x', synthetic(club=7, league=5, place=0, fans=255, first=0), 's')]
    counts, bad = check.survey(sts)
    assert bad == [] and counts['clubs'] == 176 and counts['clubs of the support tiny'] == 175 and counts['clubs of the support massive'] == 1
    assert counts['clubs without a place'] == 176 and counts['clubs of a league byte above 4'] == 1
    negative = synthetic(club=3, place=255, rating=0, strength=0, fans=0)
    assert check.survey([('x', negative, 's')])[0].get('clubs with a negative start cash', 0) >= 1
    monkeypatch.setattr(check, 'SUPPORT_SET', set())
    assert check.survey(sts)[1][0] == 'x club 1: the support'
    monkeypatch.undo()
    for place, count in ((193, 0), (194, 1)):          # the start cash 0 is not negative, -800 is
        edge = synthetic(club=3, place=place, rating=0, strength=0, fans=0)
        assert check.values_of(edge, 3).start_cash == (0 if place == 193 else -800)
        assert check.survey([('x', edge, 's')])[0].get('clubs with a negative start cash', 0) == count
    bad_v = Values(0, 0, 'tiny', 0, 0, 10000, 0)
    monkeypatch.setattr(check, 'values_of', lambda im, club, **kw: bad_v)
    assert check.survey(sts)[1][0] == 'x club 1: the overdraft'


def test_the_start_cash_matches_are_the_clubs_whose_357b_is_the_cash_shown():
    states = [('x', synthetic(club=7), 'sha')]
    v = check.values_of(states[0][1], 7)
    text = text_of(drawing_of(v, cash=v.start_cash))
    found = check.matches({text: ['f', 1]}, states)
    assert check.start_matches({text: ['f', 1]}, found, states) == [('x', 7)]
    assert check.start_matches({text: ['f', 1]}, found, states, with_fans=False) == []
    assert check.start_matches({text: ['f', 1]}, found, states, start_factor=1) == []
    assert check.start_matches({text: ['f', 1]}, found, states, start_unit=400) == []
    other = text_of(drawing_of(v, cash=v.start_cash + 1))
    assert check.start_matches({other: ['f', 1]}, check.matches({other: ['f', 1]}, states), states) == []
    plain = text_of(drawing_of(v))
    assert check.start_matches({plain: ['f', 1]}, check.matches({plain: ['f', 1]}, states), states) == []


def test_the_state_counts_of_a_synthetic_save_refuse_what_the_data_do_not_refuse(monkeypatch):
    sts = [('x', synthetic(club=7, fans=0), 'sha')]
    v = check.values_of(sts[0][1], 7)
    shown = text_of(drawing_of(v, cash=v.start_cash))
    monkeypatch.setattr(check, 'states', lambda: sts)
    counts, bad = check.state_counts({shown: ['f', 1]})
    assert counts['saved games'] == 1 and counts['clubs of saved games drawing a committed panel'] == 1 and counts['panels drawn by a club of a saved game'] == 1
    assert counts['panels of the main screen with the start cash of a club'] == 1 and counts['league names learned'] == 1
    assert 'control not refused: the support steps of 16 fans' in bad and 'control not refused: the support steps of 20 fans' in bad
    assert 'control not refused: the capacity in hundreds' not in bad and 'control not refused: the overdraft once the value' not in bad
    assert 'control not refused: a unit of 400' not in bad and 'control not refused: the rating counted once' not in bad
    assert 'control not refused: the fans not added' in bad          # the fans byte is 0: the reading changes nothing
    none = text_of(drawing_of(v))
    counts, bad = check.state_counts({none: ['f', 1]})
    assert counts['panels of the main screen with the start cash of a club'] == 0
    assert all(f'control not refused: {k}' in bad for k in check.START_CONTROLS)
    assert counts['clubs drawing a committed panel with the support steps capped at 10'] == 1


def test_the_controls_are_the_changed_readings():
    assert list(check.CONTROLS) == ['the support steps of 16 fans', 'the support steps of 20 fans', 'the capacity in hundreds', 'the overdraft once the value',
                                    'the place from the league byte', 'the squad size from the place byte']
    assert check.CONTROLS['the support steps of 16 fans'] == dict(divisor=16) and check.CONTROLS['the support steps of 20 fans'] == dict(divisor=20)
    assert check.CONTROLS['the capacity in hundreds'] == dict(unit=100) and check.CONTROLS['the overdraft once the value'] == dict(factor=1)
    assert check.CONTROLS['the place from the league byte'] == dict(position_at=0x37) and check.CONTROLS['the squad size from the place byte'] == dict(squad_at=0x36)
    assert check.START_CONTROLS == {'the rating counted once': dict(start_factor=1), 'the fans not added': dict(with_fans=False), 'a unit of 400': dict(start_unit=400)}
    assert check.UNWITNESSED == {'the support steps capped at 10': dict(cap=10)}


def test_without_saved_games_the_state_counts_are_empty(monkeypatch):
    monkeypatch.setattr(check, 'states', lambda: [])
    assert check.state_counts({}) == ({}, [])


@pytest.mark.skipif(not HAVE_SAVES, reason='the saved games are private (.cache/saves)')
def test_the_saved_games_draw_the_committed_panels():
    panels, pairs, main_keys, _, _ = check.corpus_panels()
    counts, bad = check.state_counts(panels)
    assert bad == []
    assert counts['saved games'] == 12 and counts['clubs of saved games drawing a committed panel'] == 8 and counts['panels drawn by a club of a saved game'] == 5
    assert counts['league names learned'] == 2 and counts['panels of the main screen with the start cash of a club'] == 1
    assert counts['survey: clubs'] == 2112 and counts['clubs drawing a committed panel with the support steps capped at 10'] == 8
    assert counts['clubs drawing a committed panel with the support steps of 16 fans'] == 0 and counts['clubs drawing a committed panel with the overdraft once the value'] == 5


@pytest.mark.skipif(not HAVE_SAVES, reason='the saved games are private (.cache/saves)')
def test_every_changed_start_cash_is_refused():
    panels, *_ = check.corpus_panels()
    counts, bad = check.state_counts(panels)
    for key in check.START_CONTROLS:
        assert counts[f'panels of the main screen with the start cash of a club with {key}'] == 0


# ---------------------------------------------------------------- the record

def test_the_record_agrees_with_the_corpus():
    panels, pairs, main_keys, other, over = check.corpus_panels()
    counts, bad = check.invariants(panels, pairs, main_keys)
    counts['records of the application screen'] = other
    counts['records with something over the panel'] = over
    data = json.loads(REC.read_text())
    assert data['task'] == 'T230' and data['counts'] == counts and bad == []


@pytest.mark.skipif(not HAVE_SAVES, reason='the saved games are private (.cache/saves)')
def test_the_record_agrees_with_the_saved_games():
    panels, *_ = check.corpus_panels()
    counts, bad = check.state_counts(panels)
    assert json.loads(REC.read_text())['states'] == counts and bad == []
