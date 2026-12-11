"""T226 (F223): what a match result does to the staff ratings of the two clubs: the value of a club, the two moves, the clamp, and the replay of a week against the saves."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t226_check", ROOT / "runs/T226/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T226/result-r0001.json'
HAVE_SAVES = len(check.games()) >= 2


def image(week, clubs):
    """A synthetic save image of the given week (zero everywhere else)."""
    check.T225._offsets()
    o = check.T225.BLOCKS
    save = importlib.util.module_from_spec(importlib.util.spec_from_file_location('save', ROOT / 'tools/data/save.py'))
    save.__spec__.loader.exec_module(save)
    img = bytearray(save.SIZE)
    img[o['[DS:D7D2]']] = week
    return img


def put_club(img, club, strength, place, words, player=0):
    o = check.T225.BLOCKS['[DS:D7C2]'] + 62 * (club - 1)
    img[o:o + 2] = player.to_bytes(2, 'little')
    img[o + check.CLUB_STRENGTH], img[o + check.CLUB_PLACE] = strength, place
    img[o + 0x28:o + 0x2C] = words[0].to_bytes(2, 'little') + words[1].to_bytes(2, 'little')


def put_rating(img, entry, rating):
    img[check.T225.BLOCKS['[DS:DCC8]'] + 4 * entry + 2] = rating


def put_fixture(img, club, week, kind, opponent, venue, status, score):
    o = check.T225.BLOCKS['[DS:D7CA]'] + 174 * (club - 1) + 3 * (week - 1)
    img[o:o + 3] = bytes([kind, opponent, status << 4 | venue])
    img[check.T225.BLOCKS['[DS:D7CE]'] + 58 * (club - 1) + week - 1] = score


def pair(vh=(100, 10), va=(100, 10), ratings=((100, 100), (100, 100)), score=(2, 0), kind=0, week=5):
    """Two games one week apart with one fixture between the clubs 1 (home) and 2 (away): `vh`, `va` = (strength, place); `ratings` = the staff ratings of club 1 and club 2 before; the later game holds the result."""
    pre, post = image(week - 1, None), image(week, None)
    for img in (pre, post):
        put_club(img, 1, vh[0], vh[1], (10, 11))
        put_club(img, 2, va[0], va[1], (20, 21))
        for (e, r) in zip((10, 11, 20, 21), (*ratings[0], *ratings[1])):
            put_rating(img, e, r)
        put_fixture(img, 1, week, kind, 2, check.HOME, check.PLAYED, score[0] | score[1] << 4)
        put_fixture(img, 2, week, kind, 1, 0, check.PLAYED, score[1] | score[0] << 4)
    return check.Game(bytes(pre)), check.Game(bytes(post))


def with_ratings(game_bytes_owner, ratings):
    """A game like `game_bytes_owner` with the staff ratings of the entries 10, 11, 20, 21 replaced."""
    img = bytearray(game_bytes_owner.img)
    for e, r in zip((10, 11, 20, 21), ratings):
        put_rating(img, e, r)
    return check.Game(bytes(img))


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 229


def test_a_changed_cited_text_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'CITED', [check.CITED[0][:2] + ('nop',)])
    assert check.listing_errors() != []


# ---------------------------------------------------------------- the pieces of the rule

def test_the_division_truncates_toward_zero():
    assert [check.divide(a) for a in (0, 31, 32, 63, 64, -1, -31, -32, -33, -64)] == [0, 0, 1, 1, 2, 0, 0, -1, -1, -2]
    assert [check.divide(a, floor=True) for a in (31, 32, -1, -31, -32, -33)] == [0, 1, -1, -1, -1, -2]


def test_the_value_of_a_club():
    assert check.value(120, 15, 99) == 0xB1 - 120 + 0x10 - 15
    assert check.value(120, 0, 9) == 0xB1 - 120 + 0x10 - 9          # place 0: the first player's byte 5
    assert check.value(0, 1, 0) == 0xB1 + 0x10 - 1


def test_the_value_terms_are_what_the_opponent_is_worth_above_the_club():
    assert check.terms(100, 140) == (1, -1)
    assert check.terms(140, 100) == (-1, 1)
    assert check.terms(100, 131) == (0, 0)                          # below 32 either way: nothing
    assert check.terms(100, 69) == (0, 0)
    assert check.terms(100, 68) == (-1, 1)
    assert check.terms(100, 164, sign=-1) == (-2, 2)
    assert check.terms(100, 69, floor=True) == (-1, 0)


def test_the_moves_of_a_home_win_a_draw_and_a_defeat():
    assert check.deltas(100, 100, 2, 0) == (2, -2)                   # a home win: +margin, the away club -margin
    assert check.deltas(100, 100, 3, 2) == (1, -1)
    assert check.deltas(100, 100, 0, 1) == (-2, 2)                   # a home defeat: -2 margin, the away club +2 margin
    assert check.deltas(100, 100, 1, 3) == (-4, 4)
    assert check.deltas(100, 100, 2, 2) == (0, 0)
    assert check.deltas(100, 100, 0, 0) == (0, 0)


def test_the_value_term_is_added_to_both_moves():
    assert check.deltas(100, 140, 0, 1) == (1 - 2, -1 + 2)           # the home club (the weaker) loses: +1 -2
    assert check.deltas(140, 100, 2, 0) == (-1 + 2, 1 - 2)
    assert check.deltas(100, 140, 1, 1) == (1, -1)


def test_the_weights_and_signs_can_be_changed_for_the_controls():
    assert check.deltas(100, 100, 2, 0, weights=(2, 1, 1, 2)) == (4, -4)
    assert check.deltas(100, 100, 0, 1, weights=(1, 2, 2, 1)) == (-2, 2)
    assert check.deltas(100, 140, 1, 1, sign=-1) == (-1, 1)
    assert check.deltas(100, 100, 2, 0, weights=(1, 3, 1, 5)) == (2, -10)


def test_a_staff_rating_is_moved_within_one_and_0xb0():
    assert check.moved(100, 3) == 103 and check.moved(100, -3) == 97
    assert check.moved(0xAF, 5) == 0xB0 and check.moved(0xB0, 1) == 0xB0 and check.moved(0xB0, 0) == 0xB0
    assert check.moved(2, -5) == 1 and check.moved(1, -1) == 1 and check.moved(1, 0) == 1 and check.moved(2, -1) == 1
    assert check.moved(0xB0, 3, clamp=False) == 0xB3 and check.moved(1, -3, clamp=False) == -2
    assert all(check.moved(r, check.T224.REWARD) == check.T224.raised(r) for r in (1, 100, 0xAD, 0xB0))      # F221's raise is the same routine


def test_the_controls_are_the_five_changed_readings():
    assert check.CONTROLS == {
        'the value term with the other sign': dict(sign=-1),
        'the weights of home and away exchanged': dict(weights=(2, 1, 1, 2)),
        'the value term rounded down': dict(floor=True),
        'the home club read as the venue 0': dict(home=0),
        'no clamp': dict(clamp=False),
    }
    assert check.WEIGHTS == (1, 2, 2, 1) and check.DIVISOR == 32 and (check.BASE, check.BONUS, check.RATING_MAX) == (0xB1, 0x10, 0xB0)


def test_the_kinds_that_do_not_count():
    assert check.NOT_COUNTED == (1, 2, 9)
    assert check.STAFF_WORDS == (0, 1) and check.CLUBS == 176


# ---------------------------------------------------------------- the reading of a game

def test_a_game_reads_the_club_the_calendar_and_the_scores():
    pre, post = pair(vh=(120, 15), va=(90, 4), score=(3, 1), kind=5, week=7)
    assert post.week == 7 and pre.week == 6
    assert post.calendar(1, 7) == (5, 2, 4 << 4 | 1) and post.calendar(2, 7) == (5, 1, 4 << 4)
    assert post.score(1, 7) == 3 | 1 << 4 and post.score(2, 7) == 1 | 3 << 4
    assert post.value(1) == 0xB1 - 120 + 0x10 - 15 and post.value(2) == 0xB1 - 90 + 0x10 - 4
    assert post.rating(1, 0) == 100 and post.rating(3, 0) is None and post.rating(1, 1) == 100


def test_a_club_without_a_place_takes_its_first_players_strength():
    img = image(5, None)
    put_club(img, 1, 100, 0, (0, 0), player=300)
    img[check.T225.BLOCKS['[DS:D7BA]'] + 8 * 300 + 5] = 22
    g = check.Game(bytes(img))
    assert g.player5(300) == 22 and g.value(1) == 0xB1 - 100 + 0x10 - 22


def test_the_fixtures_are_the_played_home_entries_of_the_week():
    pre, post = pair(score=(2, 1), week=5)
    assert check.fixtures(post) == [(1, 2, 0, 2, 1)]
    assert check.fixtures(post, home=0) == [(2, 1, 0, 1, 2)]
    img = bytearray(post.img)
    put_fixture(img, 1, 5, 0, 2, check.HOME, 0, 0x12)                  # not played yet
    assert check.fixtures(check.Game(bytes(img))) == []
    img = bytearray(post.img)
    put_fixture(img, 1, 5, 3, 2, check.HOME, check.PLAYED, 0)
    assert check.fixtures(check.Game(bytes(img))) == [(1, 2, 3, 0, 0)]
    img = bytearray(post.img)
    put_fixture(img, 1, 5, 0, 2, check.HOME, check.PLAYED, 0x1F)
    assert check.fixtures(check.Game(bytes(img))) == [(1, 2, 0, 15, 1)]       # the nibbles are 4 bits each
    img[check.T225.BLOCKS['[DS:D7D2]']] = 6                               # another week: the fixtures of that week
    assert check.fixtures(check.Game(bytes(img))) == []


def test_a_club_record_is_62_bytes_and_the_clubs_are_the_first_176():
    pre, post = pair()
    assert len(post.record(1)) == 62 and len(post.record(176)) == 62
    o = check.T225.BLOCKS['[DS:D7C2]']
    assert bytes(post.record(2)) == bytes(post.img[o + 62:o + 124])


def test_the_clubs_outside_one_to_176_are_not_read():
    """What lies in the bytes before the first club's calendar and after the 176th is not a club's: a played home entry there is not a fixture."""
    pre, post = pair(score=(2, 0))
    img = bytearray(post.img)
    for club in (0, 177):
        put_fixture(img, club, 5, 0, 2, check.HOME, check.PLAYED, 0x21)
    g = check.Game(bytes(img))
    assert check.fixtures(g) == [(1, 2, 0, 2, 0)]
    pimg, qimg = bytearray(pre.img), bytearray(g.img)
    for im in (pimg, qimg):
        for club in (0, 177):
            o = check.T225.BLOCKS['[DS:D7C2]'] + 62 * (club - 1)
            im[o + 0x28:o + 0x2C] = bytes([30, 0, 31, 0])
    put_rating(pimg, 30, 50)
    put_rating(qimg, 30, 60)
    c = check.replay(check.Game(bytes(pimg)), check.Game(bytes(qimg)))
    assert c['other entries moved'] == 0 and c['other entries compared'] == 0


def test_the_last_club_has_its_fixture():
    pre, post = pair(score=(2, 0))
    pimg, qimg = bytearray(pre.img), bytearray(post.img)
    for im in (pimg, qimg):
        put_club(im, 176, 90, 3, (40, 41))
        put_club(im, 175, 80, 4, (50, 51))
        for e in (40, 41, 50, 51):
            put_rating(im, e, 100)
        put_fixture(im, 176, 5, 0, 175, check.HOME, check.PLAYED, 1)
        put_fixture(im, 175, 5, 0, 176, 0, check.PLAYED, 1 << 4)
    for e, r in zip((40, 41, 50, 51), (101, 101, 99, 99)):
        put_rating(qimg, e, r)
    g = check.Game(bytes(qimg))
    assert (176, 175, 0, 1, 0) in check.fixtures(g)
    c = check.replay(check.Game(bytes(pimg)), g)
    assert c['fixtures'] == 2 and c['entries compared'] == 8 and c['other entries compared'] == 0


# ---------------------------------------------------------------- the replay of a week

def test_a_week_is_explained_when_the_ratings_moved_as_the_rule_says():
    pre, post = pair(score=(2, 0))
    post = with_ratings(post, (102, 102, 98, 98))
    c = check.replay(pre, post)
    assert c['fixtures'] == 1 and c['counted fixtures'] == 1 and c['home wins'] == 1 and c['draws'] == 0 and c['away wins'] == 0
    assert c['entries compared'] == 4 and c['entries exact'] == 4 and c['other entries moved'] == 0 and c['entries moved by the rule'] == 4
    assert c['fixtures with a value term'] == 0 and c['entries clamped'] == 0


def test_an_entry_that_did_not_move_as_the_rule_says_is_not_exact():
    pre, post = pair(score=(2, 0))
    post = with_ratings(post, (102, 101, 98, 98))
    c = check.replay(pre, post)
    assert c['entries compared'] == 4 and c['entries exact'] == 3


def test_the_results_are_counted_by_kind_of_result():
    for score, key in (((2, 0), 'home wins'), ((1, 1), 'draws'), ((0, 3), 'away wins')):
        pre, post = pair(score=score)
        c = check.replay(pre, post)
        assert c[key] == 1 and c['counted fixtures'] == 1


def test_a_friendly_moves_nothing_and_does_not_count():
    for kind in (1, 2, 9):
        pre, post = pair(score=(3, 0), kind=kind)
        c = check.replay(pre, post)
        assert c['fixtures'] == 1 and c['counted fixtures'] == 0 and c['entries compared'] == 0
        assert c['other entries compared'] == 4 and c['other entries moved'] == 0
    pre, post = pair(score=(3, 0), kind=3)
    assert check.replay(pre, post)['counted fixtures'] == 1


def test_a_club_without_a_fixture_must_not_move():
    pre, post = pair(score=(2, 0))
    img = bytearray(post.img)
    put_club(img, 3, 50, 5, (30, 31))
    put_rating(img, 30, 70)
    pre_img = bytearray(pre.img)
    put_club(pre_img, 3, 50, 5, (30, 31))
    put_rating(pre_img, 30, 69)
    c = check.replay(check.Game(bytes(pre_img)), check.Game(bytes(img)))
    assert c['other entries compared'] == 2 and c['other entries moved'] == 1


def test_the_value_term_and_the_clamp_are_part_of_the_week():
    pre, post = pair(vh=(150, 12), va=(60, 3), ratings=((100, 0xB0), (100, 2)), score=(0, 2))        # the strong home club loses
    vh, va = pre.value(1), pre.value(2)
    dh, da = check.deltas(vh, va, 0, 2)
    post = with_ratings(post, (check.moved(100, dh), check.moved(0xB0, dh), check.moved(100, da), check.moved(2, da)))
    c = check.replay(pre, post)
    assert c['entries exact'] == 4 and c['fixtures with a value term'] == 1
    assert c['entries clamped'] == (check.moved(0xB0, dh) != 0xB0 + dh) + (check.moved(2, da) != 2 + da)
    assert dh < 0 < da


def test_a_club_with_one_staff_word_moves_only_that_one():
    pre, post = pair(score=(2, 0))
    img = bytearray(pre.img)
    put_club(img, 1, 100, 10, (10, 0))
    pre1 = check.Game(bytes(img))
    c = check.replay(pre1, with_ratings(post, (102, 100, 98, 98)))
    assert c['entries compared'] == 3 and c['entries exact'] == 3


def test_each_changed_reading_fails_on_a_week_that_shows_it():
    pre, post = pair(vh=(150, 12), va=(60, 3), score=(2, 1))
    vh, va = pre.value(1), pre.value(2)
    dh, da = check.deltas(vh, va, 2, 1)
    post = with_ratings(post, (check.moved(100, dh),) * 2 + (check.moved(100, da),) * 2)
    base = check.replay(pre, post)
    assert base['entries exact'] == 4
    for label, kw in check.CONTROLS.items():
        r = check.replay(pre, post, **kw)
        assert r['entries exact'] < base['entries exact'] or label in ('no clamp',), label
    big = pair(ratings=((0xB0, 0xB0), (1, 1)), score=(3, 0))
    pre2, post2 = big
    post2 = with_ratings(post2, (0xB0, 0xB0, 1, 1))
    assert check.replay(pre2, post2)['entries exact'] == 4
    assert check.replay(pre2, post2, clamp=False)['entries exact'] == 0         # the clamp acted on all four


# ---------------------------------------------------------------- the survey and the invariants

def states_of(*games):
    return [(f's{i}', g, 'sha') for i, g in enumerate(games)]


def test_the_survey_takes_only_pairs_one_week_apart_outside_the_award_weeks():
    pre, post = pair(score=(2, 0), week=5)
    post = with_ratings(post, (102, 102, 98, 98))
    s = check.survey(states_of(pre, post))
    assert s['pairs of one week'] == 1 and s['entries exact'] == 4 and 'pairs in an award week skipped' not in s
    assert all(s[f'control, {label}: entries not exact'] >= 0 for label in check.CONTROLS)
    pre9, post9 = pair(score=(2, 0), week=9)                                  # the week 9 has the award (F221)
    s = check.survey(states_of(pre9, post9))
    assert s['pairs in an award week skipped'] == 1 and 'pairs of one week' not in s
    pre7, post7 = pair(score=(2, 0), week=5)
    img = bytearray(post7.img)
    img[check.T225.BLOCKS['[DS:D7D2]']] = 7                                  # two weeks apart
    s = check.survey(states_of(pre7, check.Game(bytes(img))))
    assert 'pairs of one week' not in s and 'pairs in an award week skipped' not in s


def clean():
    c = {'pairs of one week': 1, 'entries compared': 4, 'entries exact': 4, 'other entries moved': 0, 'counted fixtures': 1, 'home wins': 1, 'draws': 0, 'away wins': 0}
    c.update({f'control, {label}: entries not exact': 1 for label in check.CONTROLS})
    return c


def test_the_invariants_hold_for_clean_counts_and_each_is_refused_when_broken():
    assert check.invariants(clean()) == []
    for key, bad in (('pairs of one week', 0), ('entries exact', 3), ('other entries moved', 1), ('draws', 1)):
        c = clean()
        c[key] = bad
        assert check.invariants(c) != [], key
    for label in check.CONTROLS:
        c = clean()
        c[f'control, {label}: entries not exact'] = 0
        assert check.invariants(c) == [label]


# ---------------------------------------------------------------- the saves and the record

@pytest.mark.skipif(not HAVE_SAVES, reason='no saves under .cache (rule 14)')
def test_the_saves_give_the_record():
    counts = check.survey(check.games())
    assert counts == json.loads(REC.read_text())['counts']
    assert check.invariants(counts) == []


def test_the_record_agrees_with_the_invariants():
    rec = json.loads(REC.read_text())
    c = rec['counts']
    assert check.invariants(c) == []
    assert c['fixtures'] == c['counted fixtures'] == 40 and c['home wins'] + c['draws'] + c['away wins'] == 40
    assert c['entries compared'] == c['entries exact'] == 160 and c['other entries moved'] == 0 and c['other entries compared'] == 192
    assert c['pairs of one week'] == 1 and sorted(rec['games']) == sorted(check.T225.SEQ)
