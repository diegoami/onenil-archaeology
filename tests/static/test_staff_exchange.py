"""T225 (F222): the weekly exchange of staff between neighbouring leagues: the weeks, the attempts, the event (36E5 with 2DDA, 2E1C, 2E68), the order of a club's two (23B9), and the replay against the saves."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t225_check", ROOT / "runs/T225/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T225/exchange-r0001.json'
HAVE_SAVES = all((ROOT / '.cache/saves' / n / 'SAVE1.1-0').exists() for n in check.SEQ)


def entry(team, rating, kind, name=b'x', prev=0, d0=0, d4=0):
    return dict(team=team, prev=prev, rating=rating, kind=kind, name=name, d0=d0, d4=d4)


class WeekBase(check.Base):
    week = 0


def world(humans=(0, 0), excluded=(0, 0)):
    """72 clubs, the club c in the slot c; the manager of c is the entry c, the assistant the entry 300 + c; free managers 73 ... 80, free assistants 273 ... 280."""
    b = WeekBase(humans=humans, excluded=excluded)
    for c in range(1, 73):
        b.slots[c] = c
        b.entries[c] = entry(c, 10 + c, 0, name=b'm%d' % c)
        b.entries[300 + c] = entry(c, 5 + c, 1, name=b'a%d' % c)
        b.words[c, 0], b.words[c, 1] = c, 300 + c
    for i in range(73, 81):
        b.entries[i] = entry(0, 1, 0, name=b'fm%d' % i)
        b.entries[200 + i] = entry(0, 1, 1, name=b'fa%d' % i)
    return b


def materialize(w, week):
    b = WeekBase(entries={**w.base.entries, **w.e}, words={**w.base.words, **w.w}, humans=w.base.humans, slots=w.base.slots, excluded=w.base.excluded)
    b.week = week
    return b


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 394


def test_the_tables_and_the_message_are_those_the_pass_reads():
    assert check.table_errors() == []
    assert check.pstr_errors() == []
    assert [(a, n) for (a, n) in check.TABLE_SHAS] == [(0x2AD, 4), (0x272, 10)]
    assert [bytes(check.DS[0x2AD + i] for i in range(4))] == [bytes([0, 16, 32, 48])]
    assert [check.DS[0x272 + 2 * i] | check.DS[0x273 + 2 * i] << 8 for i in range(5)] == list(check.WINDOWS)


def test_a_changed_cited_text_or_message_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'CITED', [check.CITED[0][:2] + ('nop',)])
    assert check.listing_errors() != []
    monkeypatch.setattr(check, 'PSTRS', [('seg_01EF_05.asm', '36C8', ': your assistant has left ')])
    assert check.pstr_errors() != []
    monkeypatch.setattr(check, 'TABLE_SHAS', {(0x2AD, 4): '0' * 64})
    assert check.table_errors() == ['DS:2AD']


# ---------------------------------------------------------------- the weeks

def test_the_pass_follows_the_month_weeks_inside_the_limits():
    assert check.pass_weeks() == [18, 25, 31, 37, 43]


def test_the_weeks_at_the_limits(monkeypatch):
    monkeypatch.setattr(check.T224, 'month_weeks', lambda: [9, 10, 47, 48, 53])
    assert check.pass_weeks() == [10, 47]                      # 4EE9: week <= 9 skips; 4EEF: week >= 0x30 skips


def test_the_passes_between_two_saves():
    assert check.passes(16, 19) == [18]
    assert check.passes(17, 18) == [18]
    assert check.passes(18, 24) == []                          # the pass of week 18 is in the save of week 18
    assert check.passes(18, 25) == [25]
    assert check.passes(16, 25) == [18, 25]
    assert check.passes(47, 56) == [] and check.passes(4, 9) == []


# ---------------------------------------------------------------- the attempts

def test_the_attempts_run_the_leagues_one_to_three_each_for_both_kinds():
    assert check.ATTEMPTS == [(1, 0), (1, 1), (2, 0), (2, 1), (3, 0), (3, 1)]


def test_the_clubs_of_a_draw():
    assert [check.slot_a(1, d) for d in (1, 8)] == [25, 32]
    assert [check.slot_b(1, d) for d in (1, 8)] == [33, 40]
    assert [check.slot_a(3, d) for d in (1, 8)] == [57, 64]
    assert [check.slot_b(3, d) for d in (1, 8)] == [65, 72]
    assert check.slot_a(2, 1) == 41 and check.slot_b(2, 1) == 49
    assert check.slot_b(1, 8) + 1 == check.slot_a(2, 1)            # B's eight slots are the upper half of league 2, A's the lower half of the next league's pairing: the halves meet


# ---------------------------------------------------------------- the pieces of an event

def test_sacking_sends_the_entry_to_the_pool_and_clears_the_clubs_word():
    w = check.World(world())
    check.sack(w, 25, 25)
    e = w.entry(25)
    assert (e['team'], e['prev']) == (0, 25) and w.word(25, 0) == 0 and w.word(25, 1) == 325
    assert w.base.entries[25]['team'] == 25                    # the base is not touched
    check.sack(w, 325, 25)                                     # the clubs's word of the entry's own kind
    assert w.word(25, 1) == 0 and w.word(25, 0) == 0
    check.sack(w, 0, 26)
    assert w.word(26, 0) == 26 and 0 not in w.e


def test_hiring_gives_the_entry_to_the_club_and_remembers_the_club_it_left():
    w = check.World(world())
    check.hire(w, 30, 25)                                      # a manager who has a club
    e = w.entry(30)
    assert (e['team'], e['prev']) == (25, 30) and w.word(25, 0) == 30 and w.word(25, 1) == 325
    check.hire(w, 75, 26)                                      # a free one: prev stays
    e = w.entry(75)
    assert (e['team'], e['prev']) == (26, 0) and w.word(26, 0) == 75
    check.hire(w, 330, 25)                                     # the word of the entry's kind
    assert w.word(25, 1) == 330


def test_the_pool_takes_the_drawn_entry_or_the_next_free_one():
    w = check.World(world())
    assert check.pool(w, 0, 75) == 75
    assert check.pool(w, 0, 1) == 73                           # the entries 1 ... 72 have a club
    assert check.pool(w, 1, 75) == 275
    assert check.pool(w, 1, 1) == 201                          # the window of the assistants starts at 201: an entry nobody has is free
    w.e[273] = entry(7, 1, 1)
    assert check.pool(w, 1, 73) == 274


def test_the_pool_skips_the_two_excluded_entries_and_wraps_inside_its_window():
    b = world(excluded=(73, 74))
    assert check.pool(check.World(b), 0, 73) == 75
    b = world()
    for i in range(73, 200):                                   # the window of kind 0 is 1 ... 200: all taken but 5 and the end
        b.entries[i] = entry(9, 1, 0)
    b.entries[200] = entry(9, 1, 0)
    b.entries[5] = entry(0, 1, 0)                              # a free one at the start
    assert check.pool(check.World(b), 0, 199) == 5             # 199, 200 taken: the scan ends after 200 and starts again at the base
    b.entries[201] = entry(0, 1, 1)
    b.entries[200] = entry(0, 1, 0)
    assert check.pool(check.World(b), 0, 200) == 200


def test_the_scan_of_the_pool_stops_at_the_last_entry_of_the_window_not_after_it():
    b = world()
    for i in range(1, 202):
        b.entries[i] = entry(9, 1, 0)
    b.entries[201] = entry(0, 1, 0)                            # the 201st entry is past the window (base + 0xC7 = 200)
    b.entries[1] = entry(0, 1, 0)
    assert check.pool(check.World(b), 0, 200) == 1


def test_the_order_puts_the_better_second_into_the_managers_entry():
    w = check.World(world())
    w.e[25] = entry(25, 10, 0, name=b'low')
    w.e[325] = entry(25, 40, 1, name=b'high', d0=7, d4=8)
    assert check.better_second(w, 25)
    assert check.order(w, 25) is True
    assert w.entry(25) == entry(25, 40, 0, name=b'high', d0=7, d4=8)           # the contents are exchanged, the entry numbers stay
    assert w.entry(325) == entry(25, 10, 1, name=b'low')
    assert w.word(25, 0) == 25 and w.word(25, 1) == 325
    assert check.order(w, 25) is False                                          # now the first is the better
    assert w.entry(25)['name'] == b'high'


def test_the_order_keeps_an_equal_pair_and_exchanges_only_a_strictly_better_second():
    w = check.World(world())
    w.e[25] = entry(25, 20, 0, name=b'one')
    w.e[325] = entry(25, 20, 1, name=b'two')
    assert check.order(w, 25) is False and w.entry(25)['name'] == b'one'
    w.e[325] = entry(25, 21, 1, name=b'two')
    assert check.order(w, 25) is True and w.entry(25)['name'] == b'two'


def test_the_order_leaves_a_human_club_and_a_club_missing_a_member():
    w = check.World(world(humans=(25, 0)))
    w.e[325] = entry(25, 90, 1)
    assert check.order(w, 25) is None and w.entry(25)['rating'] == 35
    w = check.World(world())
    w.w[26, 1] = 0
    w.e[326] = entry(26, 90, 1)
    assert check.order(w, 26) is None
    w.w[26, 0], w.w[26, 1] = 0, 326
    assert check.order(w, 26) is None


def test_a_forced_decision_overrides_the_rating():
    w = check.World(world())
    assert check.order(w, 25, True) is True and w.entry(25)['name'] == b'a25' and w.entry(25)['kind'] == 0
    w = check.World(world())
    w.e[325] = entry(25, 90, 1, name=b'high')
    assert check.order(w, 25, False) is False and w.entry(25)['name'] == b'm25'


def test_the_guards_of_an_attempt():
    w = check.World(world())
    assert check.attempt_ok(w, 25, 35, 0)                      # 35 < 45
    assert not check.attempt_ok(w, 35, 25, 0)
    w.e[26] = entry(26, 36, 0)                                 # equal ratings: jae skips
    w.e[35] = entry(35, 36, 0)
    assert not check.attempt_ok(w, 26, 35, 0)
    assert check.attempt_ok(world_with(humans=(25, 0)), 26, 35, 0)
    assert not check.attempt_ok(world_with(humans=(25, 0)), 25, 35, 0)         # A is never human
    assert not check.attempt_ok(world_with(humans=(35, 0)), 25, 35, 0)         # B human: only for the assistants
    assert check.attempt_ok(world_with(humans=(35, 0)), 25, 35, 1)


def world_with(**kw):
    return check.World(world(**kw))


# ---------------------------------------------------------------- the event

def test_an_event_of_managers():
    w = check.World(world())
    t = check.event(w, 25, 35, 0, 75)
    assert t.word(25, 0) == 35 and t.entry(35)['team'] == 25 and t.entry(35)['prev'] == 35     # B's manager now manages A
    assert t.entry(25)['team'] == 0 and t.entry(25)['prev'] == 25                            # A's manager is out
    assert t.word(35, 0) == 75 and t.entry(75)['team'] == 35                                 # B hires the pool entry
    assert t.word(25, 1) == 325 and t.word(35, 1) == 335                                     # the assistants stay
    assert w.word(25, 0) == 25 and w.entry(35)['team'] == 35                                 # the world is not changed


def test_an_event_runs_the_order_for_both_clubs():
    w = check.World(world())
    w.e[75] = entry(0, 1, 0, name=b'poor')
    w.e[335] = entry(35, 99, 1, name=b'star')
    log = []
    t = check.event(w, 25, 35, 0, 75, None, None, log)
    assert [(c, do, rule) for c, do, rule, _ in log] == [(25, False, False), (35, True, True)]
    assert log[1][3] == 98                                                                   # the margin: |99 - 1|
    assert t.entry(75)['name'] == b'star' and t.entry(335)['name'] == b'poor'


def test_the_forced_decisions_are_logged_against_the_rule():
    w = check.World(world())
    log = []
    check.event(w, 25, 35, 0, 75, True, False, log)
    assert [(c, do, rule) for c, do, rule, _ in log] == [(25, True, False), (35, False, True)]


def test_a_human_assistant_is_taken_without_a_replacement():
    w = check.World(world(humans=(35, 0)))
    log = []
    t = check.event(w, 25, 35, 1, 75, None, None, log)
    assert t.word(25, 1) == 335 and t.word(35, 1) == 0 and t.word(35, 0) == 35
    assert t.entry(325)['team'] == 0 and t.entry(335)['team'] == 25
    assert [c for c, *_ in log] == [25]                                                       # 23B9 does not run for the human club


def test_the_pool_is_read_after_the_sacks_and_the_hire():
    w = check.World(world())
    for i in range(73, 81):
        w.e[i] = entry(9, 1, 0)                                # no free manager but the two sacked
    w.e[335] = entry(35, 1, 1, name=b'a35')                    # so that 23B9 leaves the pair
    t = check.event(w, 25, 35, 0, 1)
    assert t.word(35, 0) == 25 and t.entry(25)['team'] == 35 and t.entry(25)['prev'] == 25     # A's sacked manager (team 0 in the middle state, the club he left kept) is the first free: entries 1 ... 24 are taken
    assert t.entry(25)['name'] == b'm25'


def test_the_two_clubs_of_one_event_keep_their_other_staff():
    t = check.event(check.World(world()), 26, 40, 1, 75)
    assert t.word(26, 0) == 26 and t.word(40, 0) == 40 and t.word(26, 1) == 340


# ---------------------------------------------------------------- the solver

def explained(w, sols):
    return [s for s in sols if all(ev is None or ev[:2] in check.ATTEMPTS for ev in s)]


def test_the_solver_finds_the_event_that_made_a_change():
    pre = world()
    t = check.event(check.World(pre), 26, 35, 0, 76, False, False)           # league 1, kind 0: A in the lower half of league 1, B in the upper half of league 2
    # the slots: A = slot_a(1, 2) = 26; B = slot_b(1, 3) = 35
    post = materialize(t, 18)
    sols, n, clubs = check.solve(pre, post)
    assert len(sols) == 1 and n == len(check.changed_entries(pre, post))
    assert clubs == [26, 35]
    ev = sols[0][0]
    assert sols[0][1:] == [None] * 5
    assert ev == (1, 0, 2, 3, 26, 35, 76, False, False)


def test_the_solver_finds_the_exchange_flags_and_the_draw_of_the_pool():
    pre = world()
    w = check.World(pre)
    w.e[335] = entry(35, 99, 1, name=b'star')
    pre = materialize(w, 17)
    t = check.event(check.World(pre), 26, 35, 0, 76, False, True)
    t = check.event(t, 42, 52, 1, 73, False, False)                            # league 2: A = slot 42 (lower half of league 2: 40 + 2), B = slot 52 = 48 + 4: assistants
    sols, _, _ = check.solve(pre, materialize(t, 18))
    assert len(sols) == 1
    e0, e1 = [e for e in sols[0] if e]
    assert e0[:2] == (1, 0) and e0[4:] == (26, 35, 76, False, True)
    assert e1[:2] == (2, 1) and e1[4] == 42 and e1[5] == 52 and e1[6] == 273


def test_the_solver_finds_no_event_when_nothing_changed_and_none_for_the_reverse():
    pre = world()
    sols, n, clubs = check.solve(pre, materialize(check.World(pre), 18))
    assert sols == [[None] * 6] and n == 0 and clubs == []
    t = check.event(check.World(pre), 26, 35, 0, 76, False, False)
    post = materialize(t, 18)
    assert check.solve(post, pre)[0] == []                                    # the model does not undo


def test_the_solver_does_not_move_a_human_club_out_of_the_a_side():
    pre = world(humans=(26, 0))
    t = check.event(check.World(world()), 26, 35, 0, 76)
    sols, _, _ = check.solve(pre, materialize(t, 18))
    assert sols == []


def test_the_solver_allows_a_human_b_only_for_the_assistants():
    pre = world(humans=(35, 0))
    t = check.event(check.World(pre), 26, 35, 1, 1)
    sols, _, _ = check.solve(pre, materialize(t, 18))
    assert len(sols) == 1 and sols[0][1][:2] == (1, 1) and sols[0][1][6] is None
    t = check.event(check.World(pre), 26, 35, 0, 1)
    assert check.solve(pre, materialize(t, 18))[0] == []


def test_two_events_of_one_league_and_kind_are_beyond_one_pass():
    pre = world()
    t = check.event(check.World(pre), 26, 35, 0, 76)
    t = check.event(t, 27, 36, 0, 77)
    assert check.solve(pre, materialize(t, 25))[0] == []


def test_the_replay_reproduces_the_post_state_and_logs_the_decisions():
    pre = world()
    t = check.event(check.World(pre), 26, 35, 0, 76, False, False)
    post = materialize(t, 18)
    sols, _, _ = check.solve(pre, post)
    before, end, log = check.replay(pre, sols[0])
    assert len(before) == 1 and before[0][0][:2] == (1, 0) and before[0][1].word(26, 0) == 26
    assert all(check.sig(end.entry(i)) == check.sig(post.entry(i)) for i in range(1, 400))
    assert [(c, do) for c, do, _, _ in log] == [(26, False), (35, False)]


# ---------------------------------------------------------------- the edges of the search

def solved(a, b, kind, draw, pre=None):
    pre = pre or world()
    t = check.event(check.World(pre), a, b, kind, draw)
    return check.solve(pre, materialize(t, 18))[0]


def test_the_eighth_draws_of_both_clubs_are_searched():
    sols = solved(32, 40, 0, 76)
    assert len(sols) == 1 and sols[0][0][2:6] == (8, 8, 32, 40)
    sols = solved(26, 33, 0, 76)                               # the first of B's draws
    assert len(sols) == 1 and sols[0][0][2:6] == (2, 1, 26, 33)


def test_clubs_outside_the_draws_are_not_searched():
    assert solved(24, 35, 0, 76) == []                         # the slot 24 is nobody's A
    assert solved(33, 40, 0, 76) == []                         # nor the slot 33 (the first of B's)
    assert solved(26, 32, 0, 76) == []                         # the slot 32 is not B's
    assert solved(26, 41, 0, 76) == []                         # nor the slot 41


def test_the_pool_draws_searched_are_one_to_the_width_of_the_window():
    sols = solved(26, 35, 0, 199)
    assert len(sols) == 1 and sols[0][0][6] == 199             # the last draw
    assert solved(26, 35, 0, 200) == []                        # a draw of 200 does not exist (the entry 200 is only reached by the scan)
    pre = world()
    pre.entries[1] = entry(0, 1, 0)                            # a free entry at the window's start: only the first draw reaches it
    sols = solved(26, 35, 0, 1, pre)
    assert len(sols) == 1 and sols[0][0][6] == 1


def test_the_changed_entries_are_the_entries_one_to_a_thousand():
    pre, post = world(), world()
    for i in (0, 1, 1000, 1001):
        post.entries[i] = entry(9, 1, 0)
    assert check.changed_entries(pre, post) == {1, 1000}
    post.entries[999] = entry(8, 1, 0)
    assert check.changed_entries(pre, post) == {1, 999, 1000}


def test_the_changed_clubs_are_the_clubs_one_to_176_whose_words_or_entries_changed():
    pre, post = world(), world()
    for c in (0, 1, 176, 177):
        post.words[c, 1] = 999
    assert check.changed_clubs(pre, post, set()) == {1, 176}
    post.words[2, 0] = 2
    assert check.changed_clubs(pre, post, set()) == {1, 176}
    assert check.changed_clubs(pre, post, {2, 3}) == {1, 2, 3, 176}        # the word is the same, the entry changed


def test_the_defaults_of_a_base():
    b = check.Base()
    assert b.humans == (0, 0) and b.excluded == (0, 0) and b.word(3, 1) == 0 and b.slot(5) == 0
    assert b.entry(9) == dict(team=0, prev=0, rating=0, kind=0, name=b'', d0=0, d4=0)
    b.entry(9)['team'] = 5
    assert b.entry(9)['team'] == 0                             # a copy
    assert not check.World(b).human(1) and not check.World(b).human(0) or check.World(b).human(0)
    assert check.pool(check.World(b), 0, 1) == 1               # nothing excluded by default
    assert check.SLOT_BASE == tuple(check.DS[0x2AD + i] for i in range(4))


def test_the_rule_of_the_order_is_none_unless_both_words_are_set_and_the_club_is_not_human():
    w = check.World(world())
    assert check.rule(w, 25) is False
    w.e[325] = entry(25, 90, 1)
    assert check.rule(w, 25) is True
    w.w[25, 1] = 0
    assert check.rule(w, 25) is None
    w.w[25, 1], w.w[25, 0] = 325, 0
    assert check.rule(w, 25) is None
    assert check.rule(check.World(world(humans=(0, 25))), 25) is None
    assert check.rule(check.World(world(humans=(25, 0))), 25) is None


def test_the_pool_scan_reaches_the_last_entry_of_the_window():
    b = world()
    for i in range(1, 200):
        b.entries[i] = entry(9, 1, 0)
    b.entries[5] = entry(0, 1, 0)
    assert check.pool(check.World(b), 0, 199) == 200           # 199 is taken, 200 is the last of the window (0xC7 + 1 entries from 1)
    b.entries[200] = entry(9, 1, 0)
    assert check.pool(check.World(b), 0, 199) == 5             # the scan then starts again at the window's start


def test_the_settled_clubs_are_those_of_the_draws_of_the_league():
    pre = check.World(world())
    q = check.World(world())
    assert check.settled(pre, q, 1)
    for club in (25, 32, 33, 40):                              # the first and last of each half
        for kind in (0, 1):
            q = check.World(world())
            q.w[club, kind] = 999
            assert not check.settled(pre, q, 1), (club, kind)
    for club in (24, 41, 57):                                  # nobody's draw of the league 1
        q = check.World(world())
        q.w[club, 0] = 999
        assert check.settled(pre, q, 1), club
    q = check.World(world())
    q.e[26] = entry(26, 36, 0, name=b'other')                  # the same word, another entry
    assert not check.settled(pre, q, 1)
    assert check.settled(pre, q, 2)                            # the league 2's draws are 41 ... 48 and 49 ... 56


# ---------------------------------------------------------------- the survey and the invariants

def states(*weeks_and_worlds):
    return [(f's{i}', materialize(w, wk), 'sha%d' % i) for i, (wk, w) in enumerate(weeks_and_worlds)]


def test_the_survey_counts_a_pass_and_a_quiet_pair():
    pre = check.World(world())
    t = check.event(pre, 26, 35, 0, 76)
    s = check.survey(states((17, pre), (18, t), (19, t)))
    assert s['pairs with one pass'] == 1 and s['pairs without a pass'] == 1
    assert s['solutions'] == 1 and s['events'] == 1 and s['attempts without an event'] == 5
    assert s['events of the kind 0'] == 1 and s['events of the league 1'] == 1
    assert s['events satisfying the rating condition'] == 1 and s['events with a human B'] == 0
    assert s['decisions of 23B9'] == 2 and s['decisions that follow the rating rule'] == 2
    assert s['entries changed in a pair without a pass'] == 0 and s['staff words changed in a pair without a pass'] == 0
    assert s['reversed pairs explained'] == 0 and 'spans of two passes' not in s
    assert s['entries changed in a pair with a pass'] == 4                    # A's manager, B's manager, the pool entry, B's assistant (exchanged with the pool entry)


def test_the_survey_sees_a_change_in_a_pair_without_a_pass():
    pre = check.World(world())
    t = check.event(pre, 26, 35, 0, 76)
    s = check.survey(states((19, pre), (20, t)))
    assert s['pairs without a pass'] == 1 and s['entries changed in a pair without a pass'] > 0
    assert s['staff words changed in a pair without a pass'] > 0
    assert check.invariants(s) != []


def test_the_survey_measures_a_disagreement_with_the_rule():
    pre = check.World(world())
    t = check.event(pre, 26, 35, 0, 76, True, True)              # A's decision is against the rating (the manager 45 against the assistant 31), B's follows it (1 against 40)
    s = check.survey(states((17, pre), (18, t)))
    assert s['decisions of 23B9'] == 2 and s['decisions that follow the rating rule'] == 1
    assert s['largest margin of a decision against the rule'] == 14
    assert s['decisions that exchange'] == 2


def test_the_survey_counts_the_spans_of_two_passes():
    pre = check.World(world())
    t1 = check.event(pre, 26, 35, 0, 76)
    t2 = check.event(t1, 27, 36, 0, 77)
    t3 = check.event(t2, 28, 37, 0, 78)
    s = check.survey(states((17, pre), (18, t1), (25, t2), (31, t3)))
    assert s['spans of two passes'] == 2 and s['pairs with one pass'] == 3 and s['solutions'] == 3
    assert 'spans of two passes explained by one pass' in s and s['spans of two passes explained by one pass'] == 0
    s = check.survey(states((17, pre), (18, t1), (19, t1)))
    assert 'spans of two passes' not in s


def test_the_survey_counts_the_kind_of_the_pool_entry(monkeypatch):
    pre = check.World(world())
    t = check.event(pre, 26, 35, 0, 76)
    assert check.survey(states((17, pre), (18, t)))['events with the pool entry of the attempt kind'] == 1
    sol = [None, (1, 1, 2, 3, 26, 35, 76, False, False), None, None, None, None]          # an assistant's event that hired a manager of the pool
    monkeypatch.setattr(check, 'solve', lambda a, b: ([sol], 1, []))
    s = check.survey(states((17, pre), (18, t)))
    assert s['events'] == 1 and s['events with the pool entry of the attempt kind'] == 0


def clean():
    return {'entries changed in a pair without a pass': 0, 'staff words changed in a pair without a pass': 0, 'solutions': 5, 'pairs with one pass': 5,
            'events satisfying the rating condition': 19, 'events': 19, 'decisions that follow the rating rule': 37, 'decisions of 23B9': 38,
            'reversed pairs explained': 0, 'spans of two passes explained by one pass': 0, 'events with a human B': 0}


def test_the_invariants_hold_for_the_clean_counts_and_each_is_refused_when_broken():
    assert check.invariants(clean()) == []
    for key, bad in (('entries changed in a pair without a pass', 1), ('staff words changed in a pair without a pass', 1), ('solutions', 6),
                     ('events satisfying the rating condition', 18), ('reversed pairs explained', 1), ('spans of two passes explained by one pass', 1),
                     ('events with a human B', 1), ('decisions that follow the rating rule', 35)):
        c = clean()
        c[key] = bad
        assert check.invariants(c) != [], key
    c = clean()
    c['decisions that follow the rating rule'] = 37                 # 19 of 20 is the limit: 36 of 38 is below it
    c['decisions of 23B9'] = 40
    assert check.invariants(c) != []
    c['decisions of 23B9'] = 38
    assert check.invariants(c) == []
    c['decisions of 23B9'], c['decisions that follow the rating rule'] = 20, 19         # 19 of 20 is the limit
    assert check.invariants(c) == []
    c['decisions that follow the rating rule'] = 18
    assert check.invariants(c) != []
    assert check.invariants({}) == []                                                   # nothing counted: nothing broken


# ---------------------------------------------------------------- a saved game as a base

def test_an_image_reads_the_blocks_of_the_save():
    import save
    img = bytearray(save.SIZE)
    check._offsets()
    o = check.BLOCKS
    s, n = o['[DS:DCC8]'] + 4 * 7, o['[DS:DCCC]'] + 11 * 7
    img[s:s + 4] = bytes([3, 4, 55, 1])
    img[n:n + 11] = bytes(range(1, 12))
    img[o['[DS:DCD0]'] + 7], img[o['[DS:DCD4]'] + 7] = 9, 10
    w = o['[DS:D7C2]'] + 62 * 4 + 0x28
    img[w:w + 4] = bytes([0x34, 0x12, 0x78, 0x56])
    img[o['DS:D7D6'] + 11] = 99
    img[o['DS:DCBA']], img[o['DS:DCBA'] + 1] = 5, 6
    g = o['[DS:D7D2]']
    img[g], img[g + 5:g + 9] = 18, bytes([1, 2, 3, 4])
    im = check.Image(bytes(img))
    assert im.entry(7) == dict(team=3, prev=4, rating=55, kind=1, name=bytes(range(1, 12)), d0=9, d4=10)
    assert im.word(5, 0) == 0x1234 and im.word(5, 1) == 0x5678 and im.word(4, 0) == 0
    assert im.slot(12) == 99 and im.slot(11) == 0
    assert im.humans == (5, 6) and im.excluded == (0x201, 0x403) and im.week == 18


@pytest.mark.skipif(not HAVE_SAVES, reason='no saves under .cache (rule 14)')
def test_one_pass_between_two_saves_is_explained_by_one_sequence():
    st = check.saves()
    names = [n for n, _, _ in st]
    i = names.index('league8')
    sols, n, clubs = check.solve(st[i][1], st[i + 1][1])
    assert len(sols) == 1 and n == 8 and len([e for e in sols[0] if e]) == 3


# ---------------------------------------------------------------- the record

def test_the_record_agrees_with_the_invariants():
    rec = json.loads(REC.read_text())
    c = rec['counts']
    assert check.invariants(c) == []
    assert c['events'] == c['events of the kind 0'] + c['events of the kind 1'] == sum(c[f'events of the league {k}'] for k in (1, 2, 3)) == 19
    assert c['events'] + c['attempts without an event'] == 6 * c['pairs with one pass']
    assert c['decisions of 23B9'] == 2 * c['events'] and c['decisions that follow the rating rule'] == 37
    assert c['pairs with one pass'] == 5 and c['pairs without a pass'] == 4 and c['spans of two passes'] == 4
    assert sorted(rec['games']) == sorted(check.SEQ)
