"""T229 (F226): the main screen's middle panel, view 2: the rating word, the drawing of the five staff, the reading of a panel, the people read from a saved game, the controls and the record."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t229_check", ROOT / "runs/T229/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T229/panel-r0001.json'
HAVE_SAVES = (ROOT / '.cache/saves/new-season/SAVE1.1-0').exists()
Person, Panel = check.Person, check.Panel
ANCHOR = ROOT / 'runs/T45/session-r0001/step-0017.json'      # a committed screen: the staff of Blackburn R
PEOPLE = (Person('K', 'Dalglish', 'ENGLAND', 'Very good'), Person('R', 'Harford', 'ENGLAND', 'Good'), Person('S', 'Foster', 'ENGLAND', 'Talented'),
          Person('T', 'Parkes', 'ENGLAND', 'Observant'), Person('R', 'Coar', 'ENGLAND', 'Opulent'))
SAMPLE = Panel('Blackburn R', PEOPLE)


def text_of(p, **kw):
    return '\n'.join(check.blank(l) for l in check.draw(p, **kw)[:check.ROWS])


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 263


def test_a_changed_cited_text_is_refused(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    assert check.listing_errors() == [f'{f} {a}: {t} x']
    monkeypatch.setattr(check, 'CITED', [(f, '0000', t)])
    assert len(check.listing_errors()) == 1


def test_the_string_is_the_listings_text_and_a_changed_one_is_refused(monkeypatch):
    assert check.string_errors() == []
    assert check.JOKE == 'Large chin'
    f, a, t = check.STRINGS[0]
    assert (f, a, t) == ('seg_1B55_03.asm', '1D73', 'Large chin')
    monkeypatch.setattr(check, 'STRINGS', [(f, a, 'x')])
    assert len(check.string_errors()) == 1
    monkeypatch.setattr(check, 'STRINGS', [(f, '0000', t)])
    assert len(check.string_errors()) == 1


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert len(check.TABLE_SHAS) == 5
    base = dict(check.DS)
    for (a, n) in check.TABLE_SHAS:
        for off in (0, n - 1):
            patched = dict(base)
            patched[a + off] += 1
            monkeypatch.setattr(check, 'DS', patched)
            assert check.table_errors() == [f'DS:{a:X}']


def test_the_constants_of_the_routine():
    assert (check.ROWS, check.FIRST, check.LAST, check.FIELD, check.CLUB, check.PEOPLE, check.FIRST_ROW, check.STEP, check.RIGHT, check.TEXT) == (24, 22, 55, 15, (2, 34), 5, 4, 4, 53, 15)
    assert (check.STAFF_AT, check.CLUB_RECORD, check.LEVEL_CAP, check.ASSISTANTS_AT, check.OTHERS_AT) == (0x28, 62, 0xB0, 0xFE1, 0xFE0)
    assert (check.COUNTRIES, check.COUNTRY_NAMES, check.JOKE_ID, check.JOKE_LEAGUE, check.SURNAME) == (0x9A2C, 129, 0x3BE, 9, 10)


# ---------------------------------------------------------------- the rating

def test_the_role_is_the_kind_at_least_one():
    assert [check.role_of(k) for k in (0, 1, 2, 3, 4, 5)] == [1, 1, 2, 3, 4, 5]


def word(index):
    return check.T215.pstr(0x8A0C + 16 * index)


@pytest.mark.parametrize('level,steps', [(1, 0), (2, 0), (8, 0), (9, 1), (16, 1), (17, 2), (176, 21), (177, 21), (255, 21), (0, 0)])
def test_the_assistants_rating_steps_every_8_levels(level, steps):
    index = check.DS[0xFE1 + steps + 1]
    assert check.rating_word(1, level) == word(index)[:1].upper() + word(index)[1:]
    assert check.rating_word(0, level) == check.rating_word(1, level)


@pytest.mark.parametrize('role', [2, 3, 4])
@pytest.mark.parametrize('level,steps', [(1, 0), (16, 0), (17, 1), (32, 1), (33, 2), (176, 10), (177, 10), (0, 0)])
def test_the_other_roles_rating_steps_every_16_levels(role, level, steps):
    index = check.DS[0xFE0 + 12 * role + steps + 1]
    assert check.rating_word(role, level) == word(index)[:1].upper() + word(index)[1:]


def test_the_first_letter_is_upper_cased_unless_the_control_says_not():
    assert check.rating_word(1, 100)[0].isupper()
    assert check.rating_word(1, 100, upper=False) == check.rating_word(1, 100)[0].lower() + check.rating_word(1, 100)[1:]


def test_the_level_is_capped_and_the_cap_is_a_parameter():
    assert check.rating_word(1, 0xB0) == check.rating_word(1, 0xFF)
    assert check.rating_word(1, 0x80) != check.rating_word(1, 0xB0)
    assert check.rating_word(1, 0xB0, cap=0x80) == check.rating_word(1, 0x80)
    assert check.rating_word(1, 0xFF, cap=0xFFFF) != check.rating_word(1, 0xB0)
    assert check.rating_word(2, 0xB0) == check.rating_word(2, 0xFF)


def test_the_role_is_a_parameter_of_the_control():
    assert check.rating_word(0, 100, role=lambda kind: kind) != check.rating_word(0, 100)
    assert check.rating_word(2, 100, role=lambda kind: 1) == check.rating_word(1, 100)


def test_the_joke_is_the_staff_0x3be_in_the_league_country_9():
    assert check.rating_word(1, 100, 0x3BE, 9) == 'Large chin'
    assert check.rating_word(3, 1, 0x3BE, 9) == 'Large chin'
    assert check.rating_word(1, 100, 0x3BE, 8) == check.rating_word(1, 100)
    assert check.rating_word(1, 100, 0x3BF, 9) == check.rating_word(1, 100)
    assert check.rating_word(1, 100, 0x3BD, 9) == check.rating_word(1, 100)


def test_the_countries_are_the_16_byte_names():
    assert [check.country_name(k) for k in (0, 1, 128)] == ['UNKNOWN', 'ALBANIA', 'YEMEN AR']
    assert len(check.COUNTRY_SET) == 129


def test_the_rating_set_has_the_reachable_words():
    assert check.rating_word(1, 1) in check.RATING_SET and check.rating_word(4, 176) in check.RATING_SET
    assert 'Large chin' in check.RATING_SET and 'xx' not in check.RATING_SET
    assert {'Very good', 'Good', 'Talented', 'Observant', 'Opulent'} <= check.RATING_SET
    reached = {check.rating_word(kind, level) for kind in range(5) for level in range(1, 177)}
    assert check.RATING_SET == reached | {'Large chin'}
    assert (check.ROLES, check.ASSISTANT_STEPS, check.OTHER_STEPS) == (4, 22, 11)


# ---------------------------------------------------------------- the drawing

def test_the_people_are_drawn_at_their_cells():
    lines = check.draw(SAMPLE)
    assert len(lines) == 25
    assert lines[1][21:56].rstrip() == '│ STAFF for Blackburn R----      │'
    for k, who in enumerate(PEOPLE):
        row = 4 + 4 * k
        name = lines[row - 1]
        assert name[53 - len(who.surname):53] == who.surname and name[53] == ' '
        assert name[53 - len(who.surname) - 2] == who.initial and name[53 - len(who.surname) - 1] == ' '
        assert lines[row][53 - len(who.country):53] == who.country
        assert lines[row + 1][53 - len(who.rating):53] == who.rating


def test_the_rows_of_the_country_and_of_the_rating_follow_the_name():
    lines = check.draw(SAMPLE)
    assert lines[4].rstrip().endswith('ENGLAND │') and lines[5].rstrip().endswith('Very good │')
    swapped = check.draw(SAMPLE, swap=True)
    assert swapped[4].rstrip().endswith('Very good │') and swapped[5].rstrip().endswith('ENGLAND │')


def test_an_empty_place_keeps_its_labels():
    people = (None,) + PEOPLE[1:]
    lines = check.draw(Panel('Blackburn R', people))
    tpl = check.T221.template(0x39AA)
    for r in (3, 4, 5):
        assert lines[r] == tpl[r].rstrip()
    assert lines[7].rstrip().endswith('Harford │')


def test_the_panel_agrees_with_a_committed_screen():
    d = json.loads(ANCHOR.read_text())
    screen = [check.blank(l) for l in d['text'].split('\n')[:check.ROWS]]
    assert [check.blank(l) for l in check.draw(SAMPLE)[:check.ROWS]] == screen
    assert check.read('\n'.join(screen)) == SAMPLE


def test_the_widest_panel_is_read_back_whole():
    who = Person('W', 'Abcdefghij', 'N' * 15, 'R' * 15)
    p = Panel('Slo. Bratislava', (who,) * 5)
    assert check.read('\n'.join(check.draw(p))) == p
    assert check.differences(text_of(p)) == []


def test_the_blank_keeps_the_cells_of_the_panel():
    line = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
    assert check.blank(line) == ' ' * 21 + line[21:55]
    assert check.blank('') == ''


# ---------------------------------------------------------------- the reading

def test_the_reading_ignores_the_cells_around_the_values():
    text = check.draw(SAMPLE)
    want = check.read('\n'.join(text))
    around = [(2, 33), (2, 49)] + [(r, c) for r in (4, 5, 6, 8, 9, 10, 12, 13, 14, 16, 17, 18, 20, 21, 22) for c in (38, 54)]
    for row, col in around:
        lines = [l.ljust(80) for l in text]
        lines[row - 1] = lines[row - 1][:col - 1] + 'X' + lines[row - 1][col:]
        assert check.read('\n'.join(lines)) == want, (row, col)


def test_the_reading_takes_the_first_cell_of_the_widest_text():
    text = check.draw(SAMPLE)
    for row in (4, 5, 6):
        lines = [l.ljust(80) for l in text]
        lines[row - 1] = lines[row - 1][:38] + 'X' + lines[row - 1][39:]
        assert check.read('\n'.join(lines)) != check.read('\n'.join(text)), row
    lines = [l.ljust(80) for l in text]
    lines[1] = lines[1][:33] + 'X' + lines[1][34:]
    assert check.read('\n'.join(lines)).club == 'Xlackburn R'


def test_the_club_is_read_without_its_dashes():
    assert check.read('\n'.join(check.draw(Panel('Ab', PEOPLE)))).club == 'Ab'
    assert check.read('\n'.join(check.draw(Panel('', PEOPLE)))).club == ''
    assert check.read('\n'.join(check.draw(Panel('Ab C', PEOPLE)))).club == 'Ab C'


def with_text(lines, row, text):
    """The screen rows with the cells 39 ... 53 of the row blank and the text right-aligned to end on the column 53."""
    out = [l.ljust(80) for l in lines]
    out[row - 1] = out[row - 1][:38] + text.rjust(15) + out[row - 1][53:]
    return out


def test_a_name_is_an_initial_a_space_and_a_surname():
    lines = [l.ljust(80) for l in check.draw(SAMPLE)]
    assert check.read('\n'.join(lines)).people[0] == Person('K', 'Dalglish', 'ENGLAND', 'Very good')
    assert check.read('\n'.join(with_text(lines, 4, 'KxDalglish'))).people[0] == Person('', 'KxDalglish', 'ENGLAND', 'Very good')
    assert check.panel_rules(Panel('Blackburn R', (Person('', 'KxDalglish', 'ENGLAND', 'Very good'),) + PEOPLE[1:])) == ['the initial']
    assert check.read('\n'.join(with_text(lines, 4, 'K '))).people[0].initial == ''
    assert check.read('\n'.join(with_text(lines, 4, 'K'))).people[0] == Person('', 'K', 'ENGLAND', 'Very good')
    assert check.read('\n'.join(with_text(lines, 4, 'K D'))).people[0] == Person('K', 'D', 'ENGLAND', 'Very good')
    assert check.read('\n'.join(with_text(lines, 4, 'G Le Saux'))).people[0] == Person('G', 'Le Saux', 'ENGLAND', 'Very good')
    assert check.read('\n'.join(with_text(lines, 4, 'KK Dalglish'))).people[0] == Person('', 'KK Dalglish', 'ENGLAND', 'Very good')


def test_a_place_without_text_is_nobody():
    p = Panel('Blackburn R', (None,) + PEOPLE[1:])
    assert check.read('\n'.join(check.draw(p))).people[0] is None
    only = list(check.draw(SAMPLE))
    only[4] = only[4][:40] + ' ' * 13 + only[4][53:]
    assert check.read('\n'.join(only)).people[0] == Person('K', 'Dalglish', '', 'Very good')
    rating = list(check.draw(SAMPLE))
    rating[5] = rating[5][:40] + ' ' * 13 + rating[5][53:]
    assert check.read('\n'.join(rating)).people[0].rating == ''
    for keep in (4, 5, 6):          # one cell alone makes a person: the name, the country or the rating
        lines = list(check.draw(SAMPLE))
        for row in (4, 5, 6):
            if row != keep:
                lines[row - 1] = lines[row - 1][:40] + ' ' * 13 + lines[row - 1][53:]
        who = check.read('\n'.join(lines)).people[0]
        assert who is not None and [bool(v) for v in (who.surname, who.country, who.rating)].count(True) == 1


# ---------------------------------------------------------------- the rules of a panel

def test_a_panel_drawn_from_its_values_is_explained():
    text = text_of(SAMPLE)
    assert check.differences(text) == [] and check.explain(text) == []
    changed = text.split('\n')
    changed[3] = changed[3].replace('Name', 'Nane')
    assert [r for r, _, _ in check.differences('\n'.join(changed))] == [4]
    assert check.explain('\n'.join(changed))[0].startswith('row 4: drawn ')
    assert [r for r, _, _ in check.differences(text, swap=True)][:2] == [5, 6]
    assert len(check.differences(text, swap=True)) == 10
    assert check.differences(text_of(SAMPLE, swap=True)) == []


def test_the_rules_of_a_person():
    ok = PEOPLE[0]
    assert check.person_rules(ok) == []
    assert check.person_rules(ok._replace(initial='')) == ['the initial']
    assert check.person_rules(ok._replace(initial='KK')) == ['the initial']
    assert check.person_rules(ok._replace(surname='')) == ['the surname']
    assert check.person_rules(ok._replace(surname='A')) == []
    assert check.person_rules(ok._replace(surname='A' * 10)) == []
    assert check.person_rules(ok._replace(surname='A' * 11)) == ['the surname']
    assert check.person_rules(ok._replace(country='ATLANTIS')) == ['the country']
    assert check.person_rules(ok._replace(rating='Splendid')) == ['the rating']
    assert check.panel_rules(SAMPLE) == []
    assert check.panel_rules(Panel('x', (None, ok._replace(rating='x')) + (None,) * 3)) == ['the rating']


def test_the_invariants_count_the_panels_and_refuse_a_broken_one():
    other = Panel('Everton', (None,) + PEOPLE[1:4] + (Person('A', 'Brown', 'WALES', 'Opulent'),))
    panels = {text_of(SAMPLE): ['a', 3], text_of(other): ['b', 2]}
    counts, bad = check.invariants(panels)
    assert bad == [] and counts == {'clubs': 2, 'countries': 2, 'empty places': 1, 'panels': 2, 'people': 9, 'ratings': 5, 'records': 5, 'surnames': 6}
    broken = text_of(SAMPLE).replace('Very good', 'Very goox')
    assert check.invariants({broken: ['a', 1]}) == ({}, [('a', 'the rating')])
    unexplained = text_of(SAMPLE).replace('Name', 'Nane')
    assert check.invariants({unexplained: ['a', 1]})[1][0][1].startswith('row 4: drawn ')
    wrong = Panel('Blackburn R', (Person('K', 'Dalglish', 'ENGLAND', 'Splendid'),) + PEOPLE[1:])
    assert check.invariants({text_of(wrong): ['a', 1]})[1] == [('a', 'the rating')]
    same = Panel('Blackburn R', tuple(Person('K', 'Dalglish', 'ENGLAND', 'ENGLAND') if k == 0 else None for k in range(5)))
    assert check.panel_rules(same) == ['the rating']
    tied = Panel('Blackburn R', tuple(Person('K', 'Dalglish', 'Good', 'Good') if k == 0 else None for k in range(5)))
    counts, bad = check.invariants({text_of(tied): ['a', 1]})
    assert bad == [('a', 'the country')] and counts == {}
    nobody = Panel('Blackburn R', (None,) * 5)       # the exchanged rows draw it as well: it cannot show the order of the rows
    assert check.invariants({text_of(nobody): ['a', 1]}) == ({}, [('swap', 'a panel the exchanged rows of the country and of the rating draw as well')])


# ---------------------------------------------------------------- the corpus

def record_text(lines):
    return json.dumps({'text': '\n'.join(lines)})


def write(tmp, rel, content):
    f = tmp / 'runs' / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(content)


def screen(p=SAMPLE):
    return [l.ljust(80) for l in check.draw(p)]


def test_the_corpus_is_the_panels_of_the_records_that_show_the_staff(monkeypatch, tmp_path):
    a = screen()
    b = screen(Panel('Everton', PEOPLE[:2] + (None,) * 3))
    write(tmp_path, 'a/step-0001.json', record_text(a))
    write(tmp_path, 'a/step-0002.json', record_text(a))
    write(tmp_path, 'b/step-0001.json', record_text(b))
    left = list(a)
    left[1] = 'XXXXXXXXXXXXXXXXXXXX' + left[1][20:]
    write(tmp_path, 'c/step-0001.json', record_text(left))                        # the left cells are not the panel's: the same panel
    write(tmp_path, 'c/step-0002.json', record_text(a[:24]))                      # 24 rows: not a screen
    write(tmp_path, 'c/step-0003.json', json.dumps({'other': 'STAFF for'}))        # no text
    write(tmp_path, 'c/step-0004.json', json.dumps(['STAFF for']))                 # not a record
    write(tmp_path, 'c/step-0005.json', record_text(['STAFF for'] + ['x'] * 24))   # not in the row 2
    write(tmp_path, 'c/step-0006.json', record_text(['x'] * 25))                   # without the header
    shifted = list(a)
    shifted[1] = shifted[1][:21] + 'X' + shifted[1][22:]
    write(tmp_path, 'c/step-0007.json', record_text(shifted))                      # the header is not on the column 22
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    panels = check.corpus_panels()
    assert sorted(v[1] for v in panels.values()) == [1, 3]
    assert {v[0] for v in panels.values()} == {'runs/a/step-0001.json', 'runs/b/step-0001.json'}
    assert all(len(k.split('\n')) == 24 and all(l[:21].strip() == '' for l in k.split('\n')) and all(len(l) <= 55 for l in k.split('\n')) for k in panels)


def test_the_committed_corpus_is_the_3_panels_of_16_records():
    panels = check.corpus_panels()
    assert len(panels) == 3 and sum(n for _, n in panels.values()) == 16
    counts, bad = check.invariants(panels)
    assert bad == [] and counts['panels'] == 3 and counts['records'] == 16 and counts['people'] == 15
    assert all(check.explain(t) == [] and check.panel_rules(check.read(t)) == [] for t in panels)


def test_the_committed_panels_refuse_the_exchanged_rows():
    assert all(check.differences(t, swap=True) for t in check.corpus_panels())


# ---------------------------------------------------------------- the people of a saved game

def save_module():
    s = importlib.util.spec_from_file_location('save', ROOT / 'tools/data/save.py')
    mod = importlib.util.module_from_spec(s)
    s.loader.exec_module(mod)
    return mod


def put(img, offset, value, size=1):
    img[offset:offset + size] = value.to_bytes(size, 'little', signed=value < 0)


def synthetic(club=7, staff=((5, 'Smith', 0x4B, 9, 20, 2), (6, 'Jones', 0x4A, 3, 100, 1), (0,), (958, 'Chin', 0x43, 1, 60, 3), (8, 'Abcdefghij', 0x5A, 0, 177, 4)), league=9):
    """A saved game (zero elsewhere): the club's five staff words and the entries: (id, surname, initial, country, level, kind)."""
    b = check.T228.blocks()
    img = bytearray(save_module().SIZE)
    put(img, b['DS:DCD8'], league)
    rec = b['[DS:D7C2]'] + 62 * (club - 1) + 0x28
    for k, s in enumerate(staff):
        put(img, rec + 2 * k, s[0], 2)
        if s[0]:
            _, name, initial, country, level, kind = s
            n = b['[DS:DCCC]'] + 11 * s[0]
            img[n] = len(name)
            img[n + 1:n + 1 + len(name)] = name.encode('latin1')
            put(img, b['[DS:DCD4]'] + s[0], initial)
            put(img, b['[DS:DCD0]'] + s[0], country)
            e = b['[DS:DCC8]'] + 4 * s[0]
            put(img, e + 2, level)
            put(img, e + 3, kind)
    return check.T225.Image(bytes(img))


def test_a_person_is_read_from_the_entry_of_the_staff_id():
    im = synthetic()
    p = check.person_of(im, 5, 9)
    assert p == Person('K', 'Smith', check.country_name(9), check.rating_word(2, 20, 5, 9))
    p = check.person_of(im, 8, 9)
    assert p == Person('Z', 'Abcdefghij', check.country_name(0), check.rating_word(4, 177, 8, 9))
    swapped = check.person_of(im, 5, 9, columns=True)
    assert swapped.initial == chr(9) and swapped.country == check.country_name(0x4B)
    assert check.person_of(im, 5, 9, upper=False).rating[0].islower()
    assert check.person_of(im, 5, 9, cap=1).rating == check.rating_word(2, 1, 5, 9)


def test_the_people_of_a_club_are_the_five_words_at_0x28_of_its_record():
    im = synthetic()
    people = check.people_of(im, 7)
    assert len(people) == 5 and people[2] is None
    assert [p.surname for p in people if p] == ['Smith', 'Jones', 'Chin', 'Abcdefghij']
    assert people[3].rating == 'Large chin' and people[4].initial == 'Z'
    assert check.people_of(synthetic(league=8), 7)[3].rating != 'Large chin'
    assert check.people_of(im, 8) == (None,) * 5
    assert check.people_of(im, 7, cap=1)[0].rating == check.rating_word(2, 1, 5, 9)


def test_the_matches_are_the_clubs_whose_people_the_panel_shows():
    im = synthetic()
    people = check.people_of(im, 7)
    text = text_of(Panel('Blackburn R', people))
    states = [('x', im, 'sha')]
    assert check.matches({text: ['f', 1]}, states) == {text: [('x', 7)]}
    assert check.matches({text: ['f', 1]}, [('x', synthetic(club=9), 's')])[text] == [('x', 9)]
    other = text_of(Panel('Blackburn R', people[:1] + (None,) * 4))
    assert check.matches({other: ['f', 1]}, states) == {other: []}
    assert check.matches({text: ['f', 1]}, states, upper=False) == {text: []}
    assert check.matches({text: ['f', 1]}, states, columns=True) == {text: []}
    empty = text_of(Panel('Blackburn R', (None,) * 5))      # the clubs nobody staffs: every club of the save
    blank = [('x', synthetic(club=7, staff=((0,),) * 5), 's')]
    assert [c for _, c in check.matches({empty: ['f', 1]}, blank)[empty]] == list(range(1, check.T225.CLUBS + 1))
    for club in (1, check.T225.CLUBS):
        assert check.matches({text: ['f', 1]}, [('x', synthetic(club=club), 's')])[text] == [('x', club)]


def test_the_controls_are_the_changed_readings():
    assert list(check.CONTROLS) == ['the role is the kind itself', 'the level is capped at 0x80', 'the initial and the country bytes exchanged', 'the first letter of the rating not upper-cased']
    assert check.CONTROLS['the role is the kind itself']['role'](0) == 0
    assert check.CONTROLS['the level is capped at 0x80'] == dict(cap=0x80)
    assert check.CONTROLS['the initial and the country bytes exchanged'] == dict(columns=True)
    assert check.CONTROLS['the first letter of the rating not upper-cased'] == dict(upper=False)
    assert check.UNWITNESSED == {'the level is not capped': dict(cap=0xFFFF)}


# ---------------------------------------------------------------- the record

def test_the_record_agrees_with_the_corpus():
    rec = json.loads(REC.read_text())
    counts, bad = check.invariants(check.corpus_panels())
    assert bad == [] and rec['counts'] == counts and rec['task'] == 'T229'
    assert rec['counts']['panels'] == 3 and rec['counts']['records'] == 16
    assert rec['states']['saved games'] == 12


def test_the_record_is_never_overwritten(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['check.py', '--record'])
    with pytest.raises(SystemExit) as e:
        check.main()
    assert 'records are immutable' in str(e.value) or REC.exists() is False


# ---------------------------------------------------------------- the saved games (private)

pytestmark_saves = pytest.mark.skipif(not HAVE_SAVES, reason='no saved games under .cache/saves')


@pytestmark_saves
def test_two_committed_panels_are_drawn_by_clubs_of_the_saved_games():
    panels = check.corpus_panels()
    counts, bad = check.state_counts(panels)
    assert bad == [] and json.loads(REC.read_text())['states'] == counts
    assert counts['committed panels drawn by a club of a saved game'] == 2 and counts['clubs of saved games drawing a committed panel'] == 4
    assert counts['saved games drawing a committed panel'] == 2
    for key in check.CONTROLS:
        assert counts[f'clubs drawing a committed panel with {key}'] < 4
    assert counts['clubs drawing a committed panel with the level is not capped'] == 4


@pytestmark_saves
def test_every_club_of_every_saved_game_obeys_the_rules():
    counts, bad = check.survey(check.T228.states())
    assert bad == [] and counts['clubs'] == 12 * 176 and counts['places'] == 12 * 176 * 5 and counts['places without a person'] == 0
    assert counts['people of the joke'] == 12 and counts['people of a level above the cap'] == 5


@pytestmark_saves
def test_a_control_the_saved_games_cannot_refuse_is_reported(monkeypatch):
    monkeypatch.setitem(check.CONTROLS, 'the same reading', dict())
    counts, bad = check.state_counts(check.corpus_panels())
    assert bad == ['control not refused: the same reading']


@pytestmark_saves
def test_without_a_matching_panel_the_saved_games_are_refused(monkeypatch):
    monkeypatch.setattr(check, 'matches', lambda *a, **k: {'x': []})
    counts, bad = check.state_counts({'x': ['f', 1]})
    assert 'no saved game draws a committed panel' in bad


@pytestmark_saves
def test_the_survey_refuses_a_person_outside_the_rules(monkeypatch):
    monkeypatch.setattr(check, 'COUNTRY_SET', set())
    counts, bad = check.survey(check.T228.states()[:1])
    assert any('the country' in b for b in bad)
