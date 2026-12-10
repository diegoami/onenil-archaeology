"""T213 (F210): the scout's search: the human manager's conditions record, the filter 01EF:1324 with its six tests, the walk 01EF:13BD and the list 1B55:453D."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t213_check", ROOT / "runs/T213/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

K0 = [0] * check.KSIZE
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'


def kflags(*on):
    k = list(K0)
    for i in on:
        k[i] = 1
    return k


def player(**kw):
    return dict(dict(club=5, age=26, count=9, byte3=0, position=13, nationality=9, confidence=0x20, energy=20, injury=1, value=900000), **kw)


ALL = kflags(*range(0, 8), *range(8, 0x16), *range(0x16, 0x1C), *range(0x1D, 0x25))


def test_the_cited_instructions_and_the_tables_are_in_the_listing_and_the_dump():
    assert check.listing_errors() == [] and check.table_errors() == []
    assert len(check.CITED) == 533


def test_a_changed_cited_instruction_is_refused(monkeypatch):
    name, addr, text = check.CITED[40]
    monkeypatch.setattr(check, 'CITED', [(name, addr, text + ' ')])
    assert check.listing_errors() == [f'{name} {addr}: {text} ']


def test_a_changed_table_is_refused(monkeypatch):
    monkeypatch.setitem(check.TABLE_SHAS, (0x1E4, 8), '0' * 64)
    assert check.table_errors() == ['DS:1E4']


def test_the_bounds_are_the_dump_s():
    assert check.AGE_BOUND[1:] == [18, 21, 24, 27, 30, 33, 255, 0]
    assert check.LOW[1:] == [0, 150000, 300000, 500000, 750000, 1000000, 2000000, 4000000, 100000000, 0x10050102]
    assert check.OTHER[1:] == [2, 1]


def test_each_price_band_holds_its_lower_bound_and_not_its_upper():
    for row in range(1, 9):
        k = kflags(row - 1)
        lo, hi = check.LOW[row], check.LOW[row + 1]
        assert check.price_ok(lo, k) and check.price_ok(hi - 1, k) and not check.price_ok(hi, k)
        if lo:
            assert not check.price_ok(lo - 1, k)


def test_no_band_set_matches_nothing_and_the_ninth_turn_reads_the_goalkeepers_flag():
    assert not check.price_ok(860000, K0)
    assert not check.price_ok(860000, kflags(3)) and check.price_ok(860000, kflags(4))
    assert check.price_ok(100000000, kflags(8)) and not check.price_ok(99999999, kflags(8))
    assert max(check.T211.WORDS) * 1000 < 100000000          # no value reaches the ninth turn's range


def test_each_age_band_and_the_two_ends():
    for band, (lo, hi) in enumerate([(18, 21), (21, 24), (24, 27), (27, 30), (30, 33), (33, 255)]):
        k = kflags(0x16 + band)
        assert check.age_ok(lo, k) and check.age_ok(hi - 1, k) and not check.age_ok(hi, k) and not check.age_ok(lo - 1, k)
    assert not check.age_ok(17, ALL) and check.age_ok(254, ALL) and not check.age_ok(255, ALL)
    assert not check.age_ok(255, kflags(0x1C))                # the DONE flag is the seventh band and never holds


def test_nationality_domestic_and_foreign():
    assert check.nationality_ok(9, 9, kflags(0x23)) and not check.nationality_ok(10, 9, kflags(0x23))
    assert check.nationality_ok(10, 9, kflags(0x24)) and not check.nationality_ok(9, 9, kflags(0x24))
    assert check.nationality_ok(9, 9, kflags(0x23, 0x24)) and check.nationality_ok(10, 9, kflags(0x23, 0x24)) and not check.nationality_ok(9, 9, K0)


def test_hardness_of_a_young_player_and_of_a_grown_one():
    assert check.hardness_of(17, 5, 1) == 1 and check.hardness_of(17, 4, 0) == 0 and check.hardness_of(10, 9, 0) == 0
    assert check.hardness_of(18, 9, 1) == 8 and check.hardness_of(18, 9, 0) == 9 and check.hardness_of(30, 0, 1) == 255
    assert check.hardness_of(18, 9, 2) == 9 and check.hardness_of(18, 9, 3) == 8           # only the low bit of p8[3]


def test_soft_below_nine_hard_from_nine():
    assert check.hardness_ok(8, kflags(0x1D)) and not check.hardness_ok(9, kflags(0x1D))
    assert check.hardness_ok(9, kflags(0x1E)) and not check.hardness_ok(8, kflags(0x1E))
    assert check.hardness_ok(255, kflags(0x1E)) and not check.hardness_ok(0, K0)


def test_confidence_is_a_signed_byte_against_seventeen():
    assert check.confidence_ok(0x10, kflags(0x1F)) and not check.confidence_ok(0x11, kflags(0x1F))
    assert check.confidence_ok(0x11, kflags(0x20)) and not check.confidence_ok(0x10, kflags(0x20))
    assert check.confidence_ok(0x80, kflags(0x1F)) and not check.confidence_ok(0x80, kflags(0x20))     # -128


def test_an_injured_player_with_energy_is_unfit_and_fit_together():
    assert check.fitness_ok(20, 0, kflags(0x21)) and check.fitness_ok(20, 0, kflags(0x22))
    assert check.fitness_ok(8, 1, kflags(0x21)) and not check.fitness_ok(8, 1, kflags(0x22))
    assert check.fitness_ok(9, 1, kflags(0x22)) and not check.fitness_ok(9, 1, kflags(0x21))
    assert check.fitness_ok(0x90, 1, kflags(0x21)) and not check.fitness_ok(0x90, 1, kflags(0x22))     # -112 energy


def test_the_filter_refuses_the_humans_own_club_and_a_position_not_set():
    assert check.fits(player(), ALL, 130, 9)
    assert not check.fits(player(club=130), ALL, 130, 9)
    k = kflags(*range(0, 8), 8 + 12, *range(0x16, 0x1C), *range(0x1D, 0x25))
    assert not check.fits(player(position=13), k, 130, 9) and check.fits(player(position=12), k, 130, 9)


def test_the_filter_needs_every_test():
    def only(lo, hi, keep):
        k = list(ALL)
        k[lo:hi] = [1 if i == keep else 0 for i in range(lo, hi)]
        return k
    cases = [(only(0, 8, 4), dict(value=900000), dict(value=10)), (only(0x16, 0x1C, 0x18), dict(age=26), dict(age=30)),
             (only(0x23, 0x25, 0x23), dict(nationality=9), dict(nationality=1)), (only(0x1D, 0x1F, 0x1D), dict(count=5), dict(count=9)),
             (only(0x1F, 0x21, 0x20), dict(confidence=0x20), dict(confidence=0x10)), (only(0x21, 0x23, 0x22), dict(energy=20), dict(energy=8))]
    for k, good, bad in cases:
        assert check.fits(player(**good), k, 130, 9), good
        assert not check.fits(player(**bad), k, 130, 9), bad


def test_the_walk_skips_the_own_club_and_keeps_the_order_of_clubs_and_slots():
    squads = {1: [30, 0, 10], 2: [99, 20], 3: [5]}
    got = check.search([2, 1, 3], 3, lambda c: squads[c], [], lambda pid: pid != 99)
    assert got == [20, 30, 10]


def test_the_other_human_managers_own_list_is_scanned_after_the_clubs():
    squads = {1: [30], 2: [20]}
    assert check.search([1, 2], 9, lambda c: squads[c], [7, 0, 8], lambda pid: True) == [30, 20, 7, 8]


def test_the_list_holds_four_hundred():
    got = check.search([1], 9, lambda c: list(range(1, 501)), [900], lambda pid: True)
    assert got == list(range(1, 401)) and len(got) == check.CAP == 0x190


def test_the_conditions_screen_gives_the_record():
    flags, names, det = check.screens()
    want = [0] * 4 + [1] + [0] * 3 + [0] * 13 + [1] + [0, 0, 1, 1, 0, 0] + [0] + [1] * 8
    assert flags == want and len(flags) == check.KSIZE
    assert len(names) == 15 and names[0] == 'T Sheringham' and names[-1] == 'A Hoehener'
    assert det[52] == dict(name='T Sheringham', age=28, club='Tottenham H', wage=1720, games=12, value=860000)
    assert det[53] == dict(name='D Holdsworth', age=26, club='Wimbledon', wage=1950, games=131, value=985000)


def test_the_record_agrees_with_the_screens():
    rec = json.loads((ROOT / 'runs/T213/scout-r0001.json').read_text())['counts']
    flags, names, _ = check.screens()
    assert rec['marks'] == flags and rec['names'] == names


def test_the_filter_and_the_walk_on_the_supplied_save_return_the_screens_names():
    if not SAVE.exists():
        pytest.skip('no saves under .cache (rule 14)')
    rep = check.replay(SAVE.read_bytes(), (ROOT / '.cache/One-Nil96/ENGL-95.DAT').read_bytes())
    flags, names, det = check.screens()
    assert rep['marks'] == flags and rep['names'] == names
    assert rep['details']['T Sheringham']['value'] == 860000 and rep['details']['D Holdsworth']['wage'] == 1950
    assert rep['stages']['fits_all'] == 15 and rep['stages']['and_price'] == 15


def test_the_value_of_a_player_of_the_image():
    img = bytearray(check.T189.GAME + 400)
    pid, club = 7, 3
    a, b = check.T193.P8 + 8 * pid, check.T197.P15 + 15 * pid
    img[a:a + 8] = bytes([club, 20, 20, 0, 100, 9, 0, 13])
    img[b + 2:b + 4] = (600).to_bytes(2, 'little')
    img[check.T189.CLUB + 62 * (club - 1) + 0x37] = 0
    words = check.T211.WORDS
    assert check.value_of(img, pid) == words[160] * 1000 != words[100] * 1000      # 100 + 600 / 10, the factor 16
    img[a + 7] = 0                                                                  # a goalkeeper adds no word
    assert check.value_of(img, pid) == check.T211.transfer_value(100, 0, 20, 20, True, 600) != words[160] * 1000
    img[a + 7], img[a + 1] = 13, 40                                                 # over the rating byte + 2: none either
    assert check.value_of(img, pid) == check.T211.transfer_value(100, 0, 40, 20, False, 0)


def _replay(**kw):
    league = (ROOT / '.cache/One-Nil96/ENGL-95.DAT').read_bytes()
    return check.replay(kw.pop('save', SAVE.read_bytes()), league, **kw), league


def test_every_flag_set_walks_every_player_of_the_other_clubs():
    if not SAVE.exists():
        pytest.skip('no saves under .cache (rule 14)')
    rep, _ = _replay(k=ALL, cap=10 ** 6)
    save = SAVE.read_bytes()
    assert len(rep['ids']) == len(set(rep['ids'])) == 3010
    assert all(check.T193.p8(save, i)[0] not in (0, 130) for i in rep['ids'])
    assert len(_replay(k=ALL)[0]['ids']) == 400                                       # the list stops at 400


def test_domestic_and_foreign_split_the_players_on_the_leagues_country():
    if not SAVE.exists():
        pytest.skip('no saves under .cache (rule 14)')
    base = list(ALL)
    dom, league = _replay(k=base[:0x23] + [1, 0], cap=10 ** 6)
    fo, _ = _replay(k=base[:0x23] + [0, 1], cap=10 ** 6)
    assert len(dom['ids']) + len(fo['ids']) == 3010 and set(dom['ids']).isdisjoint(fo['ids'])
    assert 0 < len(dom['ids']) < 3010 and 0 < len(fo['ids']) < 3010
    assert 'T Sheringham' in dom['names'] and 'M Lacatus' in fo['names']


def test_the_other_human_managers_list_is_appended_after_the_clubs():
    if not SAVE.exists():
        pytest.skip('no saves under .cache (rule 14)')
    save = bytearray(SAVE.read_bytes())
    sys.path.insert(0, str(ROOT / 'runs/T156'))
    import world
    save[world.R37 + 1] = 131                                                          # a second human manager, club 131
    assert save[world.R32 + 4] == 1
    save[world.R32 + 0x80:world.R32 + 0x82] = (1971).to_bytes(2, 'little')             # his own list: T Sheringham
    rep, _ = _replay(save=bytes(save))
    assert rep['ids'][-1] == 1971 and rep['ids'][0] == 1971 and len(rep['ids']) == 16
