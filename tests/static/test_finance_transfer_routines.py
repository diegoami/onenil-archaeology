"""T536 (F531): five finance and transfer routines (`06E8:2DC6`, `3378`, `3576`, `01EF:01B2`, `1B55:7B63`) run as machine code: the listing, the rule against the routines' machine code, the named claims,
the instructions executed, the record."""
import importlib.util
import json
import resource
import signal
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t536_check", ROOT / "runs/T536/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
lspec = importlib.util.spec_from_file_location("t536_listing", ROOT / "runtime" / "emul" / "listing.py")
listing = importlib.util.module_from_spec(lspec)
lspec.loader.exec_module(listing)
RECORD = json.loads(check.RECORD.read_text())
CASES = check.all_cases()


class MutantTimeout(BaseException):         # not an Exception: the checker's own `except Exception` must not swallow it
    pass


def _timeout(signum, frame):
    raise MutantTimeout('a mutant ran too long')


def _mutant_cap(old_limit):
    """The address-space cap for one mutant: 6 GiB above what the process already maps (the tests before it in a CI chunk can leave it large), never above the limits already set."""
    size = 0
    with open('/proc/self/status') as status:
        for line in status:
            if line.startswith('VmSize:'):
                size = int(line.split()[1]) * 1024
    cap = size + (6 << 30)
    for limit in old_limit:
        if limit != resource.RLIM_INFINITY:
            cap = min(cap, limit)
    return cap


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    mod.__file__ = str(check.HERE / 'model.py')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


def case_of(label):
    return next(n for n in check.NAMED if n[0] == label)[1:4]


def run(label):
    return check.machine(*case_of(label))


def calls_of(got, name):
    return [c[1] for c in got['calls'] if c[0] == name]


def block_of(got, segment, offset, length):
    return got['final'][segment][offset:offset + length]


# ---------------------------------------------------------------- the listing

def test_the_listing_holds_every_pinned_routine_and_cited_instruction():
    assert check.listing_problems() == []


@pytest.mark.parametrize('key', sorted(check.PINS))
def test_a_changed_routine_is_found(key):
    name = check.PINS[key][0]
    lines = check.read_listing(name).splitlines()
    head = next(i for i, line in enumerate(lines) if line.startswith(f'; ---- routine {key[0]}:{key[1]}'))
    body = next(i for i in range(head + 1, len(lines)) if lines[i][:4].isalnum() and lines[i][4:6] == '  ')
    lines[body] = lines[body][:6] + ('00' if lines[body][6:8] != '00' else '01') + lines[body][8:]
    problems = check.listing_problems(read=lambda n: '\n'.join(lines) if n == name else check.read_listing(n))
    assert f'{key[0]}:{key[1]} in {name} changed' in problems


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('06E8', '9999'): ('seg_06E8_06.asm', '0', 1)}, cited=[], callees=[]) == ['06E8:9999 is not in seg_06E8_06.asm']


@pytest.mark.parametrize('site', check.CITED[::41] + check.CITED[-1:], ids=lambda s: f'{s[0][4:-4]}-{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')], callees=[]) != []


def test_a_stub_that_pops_what_the_return_does_not_is_found():
    one = next(c for c in check.CALLEES if c[4] == 'retf 6')
    assert check.listing_problems(pins={}, cited=[], callees=[one]) == []
    for text in ('retf 4', 'ret 6', 'retf'):
        assert check.listing_problems(pins={}, cited=[], callees=[(*one[:4], text)]) != [], text


def test_every_callee_has_its_return_pinned_and_every_routine_returns_as_the_oracle_calls_it():
    assert {f'{c[1]}:{c[2]}' for c in check.CALLEES} == {v[0] for v in check.ORACLE.STUBS.values()} and len(check.CALLEES) == 16
    routines = listing.routines()
    for name, (seg, off, kind, _, _) in check.ORACLE.ENTRIES.items():
        assert routines[(seg, off)]['returns'] == {kind}, name
    for (seg, off), stub in check.ORACLE.STUBS.items():
        assert routines[(seg, off)]['returns'] == {'far' if stub[2] else 'near'}, stub[0]


def test_no_stub_overwrites_an_instruction_of_a_routine_under_test():
    for name, (seg, off, _, _, hooked) in check.ORACLE.ENTRIES.items():
        for (s, o), v in check.ORACLE.STUBS.items():
            if v[0] in hooked and s == seg and v[0] not in check.ORACLE.OBSERVED:
                assert not off - 2 <= o <= check.ORACLE.RANGES[name][2], (name, v[0])


def test_the_observed_callees_run_their_own_code():
    assert check.ORACLE.OBSERVED == ['24BC:0222', '24BC:01C2', '24BC:0203', '1B55:453D', '1B55:7B63', '06E8:3378', '1B55:5C6E', '06E8:2D45', '06E8:2CEA']


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_cases_execute_every_instruction():
    assert {name: (done, listed, missed) for name, (done, listed, missed) in check.coverage(CASES).items()} == {
        '2DC6': (177, 177, []), '3378': (63, 63, []), '3576': (47, 47, []), '01B2': (175, 175, []), '7B63': (28, 28, []), '2D45': (45, 45, []), '2CEA': (30, 30, []), '5C6E': (21, 21, []), '453D': (11, 11, [])}


def test_the_cases_are_the_same_every_time():
    assert repr(check.boundary_cases()) == repr(check.boundary_cases()) and repr(check.random_cases()) == repr(check.random_cases())
    assert (len(check.NAMED), len(check.boundary_cases()), len(check.random_cases())) == (14, 187, 990)


# ---------------------------------------------------------------- the named claims

OFF = check.offsets()


def final_of(got, segment, offset, length):
    return list(got['final'][segment][offset:offset + length])


def club_of(got, club):
    return final_of(got, 'club', OFF['club'] + 62 * (club - 1), 62)


def words(record):
    return [record[2 * k] | record[2 * k + 1] << 8 for k in range(20)]


def test_2DC6_a_small_squad_is_refilled_in_the_leavers_slot_and_the_size_is_not_changed():
    got = run("2DC6: a squad of 13 is refilled in the leaver's slot")
    assert calls_of(got, '1B55:6170') == [[3, 5, 6]] and calls_of(got, '0AB9:9882') == []
    assert words(club_of(got, 3))[:6] == [1, 2, 3, 4, 0, 6] and club_of(got, 3)[0x32] == 13


def test_2DC6_a_starters_place_goes_to_the_picked_substitute_and_the_squad_closes():
    got = run('2DC6: a starter leaves a squad of 16 and the picker names slot 14')
    assert words(club_of(got, 3))[:16] == [1, 2, 3, 14, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 0] and club_of(got, 3)[0x32] == 15
    assert got['final']['p8'][OFF['p8'] + 8 * 14 + 6] == 6


def test_2DC6_a_reserve_is_removed_and_the_later_ids_move_down_without_the_picker():
    got = run('2DC6: a reserve leaves and the gap closes')
    assert calls_of(got, '0AB9:9882') == [] and words(club_of(got, 3))[:16] == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 16, 0]


def test_2DC6_a_goalkeeper_is_replaced_only_under_the_quota_of_the_level():
    above, under = run('2DC6: a goalkeeper above the quota is not replaced'), run('2DC6: a goalkeeper under the quota is replaced')
    assert calls_of(above, '06E8:2D45') == [[3]] and calls_of(above, '1B55:6170') == [] and club_of(above, 3)[0x32] == 15
    assert calls_of(under, '1B55:6170') == [[3, 2, 0]] and club_of(under, 3)[0x32] == 16


def test_3378_marks_the_last_teammate_of_the_same_position_and_no_other():
    got = run('3378: the last same-position teammate is marked')
    marks = {p: got['final']['p15'][OFF['p15'] + 15 * p + 0xD] for p in (7, 8, 9, 10)}
    before = check.build_memory((7,), case_of('3378: the last same-position teammate is marked')[2])
    assert marks[9] == 2 and all(marks[p] == before[check.SPACES['p15'] + OFF['p15'] + 15 * p + 0xD] for p in (7, 8, 10))


def test_3576_moves_the_player_to_the_buyer_and_zeroes_his_value_words():
    got = run('3576: a goalkeeper joins and a teammate is marked without a coin')
    assert words(club_of(got, 9))[:3] == [51, 52, 50] and club_of(got, 9)[0x32] == 3
    assert got['final']['p8'][OFF['p8'] + 8 * 50] == 9 and final_of(got, 'p15', OFF['p15'] + 15 * 50, 4) == [0, 0, 0, 0]
    assert got['window'][0x20 - 8] == 3          # the seller, in the caller's frame


def test_3576_asks_the_coin_only_for_an_outfield_player():
    keeper, no, yes = (run(f'3576: {k}') for k in ('a goalkeeper joins and a teammate is marked without a coin', 'an outfield player joins and the coin says no', 'an outfield player joins and the coin says yes'))
    assert calls_of(keeper, '24BC:0D3F') == [] and calls_of(keeper, '06E8:3378') == [[50]]
    assert calls_of(no, '06E8:3378') == [] and calls_of(yes, '06E8:3378') == [[50]]


def test_7B63_is_true_only_above_the_clubs_level():
    assert (run("7B63: exactly at the club's level")['al'], run('7B63: one above')['al']) == (0, 1)


def test_01B2_lists_renews_marks_and_counts_down():
    got = run('01B2: a listed player, a renewal, a mark, a countdown')
    assert calls_of(got, '1B55:453D') == [[1]] and calls_of(got, '24BC:0D1C') == [[4], [4]] and calls_of(got, '1B55:7B63') == [[2, 3], [3, 3]] and calls_of(got, '1B55:6557') == [[2]]
    p15 = lambda p, k: got['final']['p15'][OFF['p15'] + 15 * p + k]
    assert [p15(p, 0xD) for p in (1, 2, 3, 4)] == [2, 0, 2, 0] and [p15(p, 0xC) for p in (1, 2, 3, 4)] == [2, 0, 0, 4]
    assert got['final']['ds'][0xD686] == 1 and got['final']['ds'][0xD1DC] == 1


def test_01B2_a_draw_marks_without_asking_7B63():
    got = run('01B2: the draw marks without asking 7B63')
    assert calls_of(got, '1B55:7B63') == [] and got['final']['p15'][OFF['p15'] + 15 * 2 + 0xD] == 2


def test_01B2_the_human_club_is_skipped_and_its_squads_go_to_0000():
    got = run("01B2: a human manager's offered player, his squad and no computer contracts")
    assert calls_of(got, '1B55:453D') == [[44]] and calls_of(got, '24BC:0D1C') == []
    assert [c[:2] for c in calls_of(got, '01EF:0000')] == [[check.CLUB, OFF['club'] + 62 * 2], [check.GAME, OFF['game'] + 0x58]]
    assert got['final']['game'][OFF['game'] + 4] == 1 and got['final']['p15'][OFF['p15'] + 15 + 0xC] == 1


# ---------------------------------------------------------------- wrong rules

WRONG = [
    ('2DC6', 'refill = w.byte(rec, 0x32) < 0xE', 'refill = w.byte(rec, 0x32) <= 0xE'),
    ('2DC6', 'if not refill and w.byte(w.far(0xD7BA), 8 * pid + 6) == 0:', 'if not refill and w.byte(w.far(0xD7BA), 8 * pid + 7) == 0:'),
    ('2DC6', 'return w.ds(0x370 + level) > keepers', 'return w.ds(0x370 + level) >= keepers'),
    ('2DC6', 'w.set_word(rec, 2 * slot - 2, 0)\n    refill', 'refill'),
    ('2DC6', 'if slot <= 0xB:', 'if slot < 0xB:'),
    ('2DC6', 'w.set_byte(w.far(0xD7BA), 8 * w.word(rec, 2 * sub - 2) + 6, style)', 'w.set_byte(w.far(0xD7BA), 8 * w.word(rec, 2 * sub - 2) + 7, style)'),
    ('2DC6', '2 * (size - sub))', '2 * (size - sub) - 2)'),
    ('2DC6', 'w.set_byte(rec, 0x32, w.byte(rec, 0x32) - 1)', 'w.set_byte(rec, 0x32, w.byte(rec, 0x32))'),
    ('3378', 'for k in range(w.byte(rec, 0x32), 0, -1):', 'for k in range(1, w.byte(rec, 0x32) + 1):'),
    ('3378', 'word != 0 and word != pid and', 'word != 0 and'),
    ('3378', '0xF * word + 0xD, 2)\n            break', '0xF * word + 0xD, 2)'),
    ('3576', 'slot = w.byte(rec, 0x32) + 1', 'slot = w.byte(rec, 0x32)'),
    ('3576', 'w.set_word(w.far(0xD7BE), 0xF * pid + 2, 0)', 'w.set_word(w.far(0xD7BE), 0xF * pid + 4, 0)'),
    ('3576', "if w.byte(w.far(0xD7BA), 8 * pid + 7) == 0 or w.call('24BC:0D3F') & 0xFF != 0:", "if w.call('24BC:0D3F') & 0xFF != 0:"),
    ('7B63', '- 0x60 > 0xB1 -', '- 0x60 >= 0xB1 -'),
    ('7B63', '- 0x60 > 0xB1 -', '- 0x50 > 0xB1 -'),
    ('01B2', 'w.set_local_byte(flags + w.ds(0xDCBB), 0)', 'w.set_local_byte(flags + w.ds(0xDCBA), 0)'),
    ('01B2', '0 < w.byte(terms, 8) < 0x80', '0 < w.byte(terms, 8)'),
    ('01B2', 'w.byte(w.far(0xD7D2), 0) & 1 ==', 'w.byte(w.far(0xD7D2), 0) & 1 !='),
    ('01B2', 'if w.byte(terms, 0xC) == 0:', 'if w.byte(terms, 0xC) <= 1:'),
    ('01B2', 'if drawn == 0:\n', 'if drawn != 0:\n'),
    ('01B2', 'if count < 0x190:', 'if count < 0x1000:'),
    ('01B2', "if offered != 0:\n                w.call('1B55:453D', offered)\n                append(w, offered)\n", 'if offered != 0:\n                pass\n'),
    ('3576', 'w.set_local_word(frame - 8, w.byte(w.far(0xD7BA), 8 * pid))', 'w.set_local_word(frame - 8, w.byte(w.far(0xD7BA), 8 * pid + 1))'),
]


@pytest.mark.parametrize('routine,old,new', WRONG, ids=[f'{r}-{i}' for i, (r, _, _) in enumerate(WRONG)])
def test_a_wrong_rule_is_found(routine, old, new):
    cases = [c for c in CASES if c[0] == routine]
    signal.signal(signal.SIGALRM, _timeout)
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (_mutant_cap(old_limit), old_limit[1]))      # a looping mutant fails with MemoryError, not an OOM kill
    signal.alarm(60)                        # a wrong reading may loop for ever: found wrong by the alarm
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=cases) != []
    except (MutantTimeout, MemoryError):
        found = True
    finally:
        signal.alarm(0)
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    label = next(iter(record['cases']))
    record['cases'][label]['sha256'] = '0' * 64
    assert check.record_problems(record) == [f'{label}: the record differs']
    record['cases'].pop(label)
    assert check.record_problems(record) == ['the record and the named cases differ']


def test_the_check_script_refuses_to_overwrite_the_record():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
