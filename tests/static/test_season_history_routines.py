"""T532 (F527): nine routines of segment `06E8` (`0C23`, `0E75`, `2207`, `246E`, `24E9`, `25E7`, `26C3`, `2B01`, `32E3`) run as machine code: the listing, the rule against the routines' machine code, the named claims,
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
spec = importlib.util.spec_from_file_location("t532_check", ROOT / "runs/T532/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
lspec = importlib.util.spec_from_file_location("t532_listing", ROOT / "runtime" / "emul" / "listing.py")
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


@pytest.mark.parametrize('site', check.CITED[::37] + check.CITED[-1:], ids=lambda s: f'{s[0][4:-4]}-{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')], callees=[]) != []


def test_a_stub_that_pops_what_the_return_does_not_is_found():
    one = next(c for c in check.CALLEES if c[4] == 'retf 8')
    assert check.listing_problems(pins={}, cited=[], callees=[one]) == []
    for text in ('retf 6', 'ret 8', 'retf'):
        assert check.listing_problems(pins={}, cited=[], callees=[(*one[:4], text)]) != [], text


def test_every_callee_has_its_return_pinned_and_every_routine_returns_as_the_oracle_calls_it():
    assert {f'{c[1]}:{c[2]}' for c in check.CALLEES} == {v[0] for v in check.ORACLE.STUBS.values()} and len(check.CALLEES) == 17
    routines = listing.routines()
    for name, entry in check.ORACLE.ENTRIES.items():
        assert routines[(0x06E8, int(name, 16))]['returns'] == {entry[1]}, name
    for (seg, off), stub in check.ORACLE.STUBS.items():
        assert routines[(seg, off)]['returns'] == {'far' if stub[2] else 'near'}, stub[0]


def test_no_stub_overwrites_an_instruction_of_the_routine_it_is_a_stub_of():
    for name, entry in check.ORACLE.ENTRIES.items():
        for (seg, off), v in check.ORACLE.STUBS.items():
            if v[0] in entry[4] and seg == 0x06E8:
                assert not entry[0] - 2 <= off <= entry[3], (name, v[0])


def test_the_observed_callees_are_the_runtime_fill_and_move():
    assert check.ORACLE.OBSERVED == ['24BC:0222', '24BC:01C2']


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_cases_execute_every_instruction():
    assert {name: (done, listed, missed) for name, (done, listed, missed) in check.coverage(CASES).items()} == {
        '0C23': (23, 23, []), '0E75': (169, 169, []), '2207': (229, 229, []), '246E': (49, 49, []), '24E9': (54, 54, []), '25E7': (75, 75, []), '26C3': (85, 85, []), '2B01': (17, 17, []), '32E3': (56, 56, [])}


def test_the_cases_are_the_same_every_time():
    assert repr(check.boundary_cases()) == repr(check.boundary_cases()) and repr(check.random_cases()) == repr(check.random_cases())
    assert (len(check.NAMED), len(check.boundary_cases()), len(check.random_cases())) == (14, 51, 838)


# ---------------------------------------------------------------- the named claims

def test_0C23_enters_a_club_in_a_slot_of_the_cup_and_counts_it_and_its_country():
    name, args, spec = case_of('0C23: a club enters a cup')
    got = check.machine(name, args, spec)
    lo = check.ORACLE.WINDOWS['0C23'][0]
    window = got['window']
    parent = check.ORACLE.PARENT
    assert window[parent - 6 - lo] == 3 and window[parent - 0xB9 + 7 - lo] == 1 and window[parent - 0x139 + 4 - lo] == 2
    assert got['final']['ds'][0xD4FB + 3] == 7


def test_0E75_the_qualification_step_runs_only_after_the_first_season():
    first, later = run('0E75: the first season keeps the qualification'), run('0E75: a later season runs 74AF, then seeds the three cups')
    assert calls_of(first, '1B55:74AF') == [] and calls_of(later, '1B55:74AF') == [[]]
    assert [w[:2] for w in calls_of(later, '06E8:0DCC')] == [[6, 1], [7, 1], [8, 2]]
    assert [w[2] for w in calls_of(later, '24BC:0222')] == [0x1D0, 0x77A0, 0x27E0, 8, 0x60, 0x840, 0xB0]


def test_0E75_fills_the_calendar_with_the_default_kinds_of_each_week():
    name, args, spec = case_of('0E75: the first season keeps the qualification')
    got = check.machine(name, args, spec)
    ds = check.build_memory(args, spec)[check.SPACES['ds']:]
    calendar = got['final']['cal']
    for club in (1, 100, 176):
        assert [calendar[0x400 + 0xAE * club + 3 * w - 0xB1] for w in range(1, 59)] == [ds[0xA26A + w] for w in range(1, 59)]


def test_0E75_seeds_positions_1_to_4_and_17_then_5_to_8_then_9_to_16_and_18():
    got = run('0E75: a later season runs 74AF, then seeds the three cups')
    bp = check.BP
    index = lambda at: at - (bp - 0x138)          # the watched bytes are bp-0x138 ... bp-5 and then the 32 slots
    for number, (kind, clubs, count) in enumerate(((6, [1, 2, 3, 4, 17], 5), (7, [5, 6, 7, 8], 4), (8, [9, 10, 11, 12, 13, 14, 15, 16, 18], 9))):
        call = [c for c in got['calls'] if c[0] == '06E8:0DCC'][number]
        watched = call[2]
        assert call[1][0] == kind and watched[index(bp - 6)] == count
        assert [watched[0x134 + k] for k in range(len(clubs))] == clubs          # slot k is at DS:D4FB+k, the first watched slot byte is D4FC
    assert [w for w in calls_of(got, '24BC:01C2')] == [[check.DS, 0xD826, check.DS, 0xD54C, 0x60]]


def test_0E75_a_club_already_entered_is_not_a_seed_of_a_later_cup():
    got = run('0E75: a club already entered is not a seed')
    bp = check.BP
    seven = [c for c in got['calls'] if c[0] == '06E8:0DCC'][1]
    assert seven[2][bp - 6 - (bp - 0x138)] == 3 and [seven[2][0x134 + k] for k in range(3)] == [5, 7, 8]
    eight = [c for c in got['calls'] if c[0] == '06E8:0DCC'][2]
    assert eight[2][bp - 6 - (bp - 0x138)] == 8 and [eight[2][0x134 + k] for k in range(8)] == list(range(9, 17))          # the club at position 18 is left out


def test_2207_writes_the_winner_to_the_second_byte_of_each_pair():
    got = run('2207: the winner of each pair lands second')
    block = block_of(got, 'hist', 0x100, 24)
    # the finalists +9 ... +0x12 are 61 62 (kind 6), 71 72 (7), 81 82 (8), 31 32 (3), 41 42 (4); 1735/1ADA say whether that club won
    assert list(block[0:4]) == [31, 32, 41, 42] and list(block[6:12]) == [62, 61, 71, 72, 82, 81]
    assert calls_of(got, '1B55:1735') == [[31, 0x25], [32, 0x25], [41, 0x33], [42, 0x33], [61, 0x39], [62, 0x39], [71, 0x30], [72, 0x30]]
    assert calls_of(got, '1B55:1ADA') == [[81, 0x30, 0x35], [82, 0x30, 0x35]]


def test_2207_writes_the_level_codes_and_counts_the_titles_and_finals():
    name, args, spec = case_of('2207: the winner of each pair lands second')
    got = check.machine(name, args, spec)
    before = check.build_memory(args, spec)
    ds = before[check.SPACES['ds']:]
    block = block_of(got, 'hist', 0x100, 24)
    for kind in (3, 4, 6, 7, 8):
        for side in (0, 1):
            club = block[2 * kind + side - 6]
            assert block[2 * kind + side + 6] == ds[0xA23C + club % 7]
            off = 0x100 + 0x2E * (club - 1) + side + (5 if kind in (3, 4) else 7)
            assert got['final']['alt'][off] == (before[check.SPACES['alt'] + off] + 1) & 0xFF


def test_246E_copies_the_first_three_of_each_division_and_counts_the_champions():
    got = run('246E: the first three clubs of the five divisions')
    assert list(block_of(got, 'hist', 0x118, 15)) == [1, 2, 3, 17, 18, 19, 33, 34, 35, 49, 50, 51, 65, 66, 67]
    for division, club in enumerate((1, 17, 33, 49, 65)):
        rec = 0x100 + 0x2E * (club - 1)
        assert list(block_of(got, 'alt', rec, 5)) == [1 if k == division else 0 for k in range(5)]


def test_24E9_keeps_the_larger_points_and_goals():
    got = run('24E9: the best points and goals of each club')
    first, second = block_of(got, 'alt', 0x100 + 9, 3), block_of(got, 'alt', 0x100 + 0x2E + 9, 3)
    assert list(first) == [80, 0x2C, 1] and list(second) == [90, 0, 2]


def test_25E7_writes_the_entry_of_the_human_manager_only():
    got = run('25E7: one human manager, club 130')
    entry = block_of(got, 'hist', 0x100 + 0x29, 9)
    assert [entry[k] for k in (0, 1, 2, 3, 4, 6, 7, 8)] == [1, 2, 130, 6, 2, 0, 4, 0]
    assert [w[:2] for w in calls_of(got, '06E8:2593')] == [[130, k] for k in (3, 4, 6, 7, 8)] and calls_of(got, '06E8:2593')[0][2] == 0x4321
    assert calls_of(run('25E7: no manager'), '06E8:2593') == []


def test_26C3_moves_the_block_writes_the_year_and_runs_the_four_steps_in_order():
    got = run('26C3: the record moves on, the year is written, the four steps run')
    names = [c[0] for c in got['calls']]
    assert names[:6] == ['24BC:01C2', '24BC:0222', '06E8:24E9', '06E8:2207', '06E8:246E', '06E8:25E7'] and names.count('06E8:1D4F') == 176
    assert calls_of(got, '24BC:01C2') == [[check.HIST, 0x100, check.HIST, 0x13B, 0x6AF]] and calls_of(got, '24BC:0222') == [[check.HIST, 0x100, 0x3B, 0]]
    assert list(block_of(got, 'hist', 0x127, 2)) == list((1997).to_bytes(2, 'little'))


def test_26C3_the_second_squad_is_that_of_the_active_manager():
    got = run('26C3: the second squad is that of the active manager')
    extra = calls_of(got, '06E8:1D4F')[176:]
    assert extra == [[9, check.REC, 0x100 + 0x30 + 0x28 * 2]] * 2


def test_2B01_saves_the_list_between_the_first_step_and_the_others():
    got = run('2B01: the reorder in four steps')
    assert [c[0] for c in got['calls']] == ['06E8:1C86', '24BC:01C2', '06E8:2836', '06E8:2A76']
    assert calls_of(got, '24BC:01C2') == [[check.DS, 0xD7D6, check.DS, 0xD4FC, 0xB0]]


def test_32E3_ages_each_club_and_the_human_clubs_second_squad():
    got = run('32E3: a human club ages its second squad too')
    squads = calls_of(got, '06E8:3123')
    assert len(squads) == 178 and len(calls_of(got, '1B55:0E7A')) == 176
    second = [s for s in squads if s[0] == check.REC]
    assert second == [[check.REC, 0x100 + 0x30 + 0x28 * 2, check.BP], [check.REC, 0x100 + 0x30 + 0x28, check.BP]]
    quiet = run('32E3: computer clubs only')
    assert len(calls_of(quiet, '06E8:3123')) == 176 and quiet['final']['rec'] == bytes(check.build_memory((), case_of('32E3: computer clubs only')[2])[check.SPACES['rec']:check.SPACES['rec'] + 0x10000])


# ---------------------------------------------------------------- wrong rules

WRONG = [
    ('0C23', "w.set_local_byte(parent - 0xB9 + club, 1)", "w.set_local_byte(parent - 0xB8 + club, 1)"),
    ('0C23', "w.byte(w.far(0xD7B6), w.ds(0xD4FB + slot) - 1)", "w.byte(w.far(0xD7B6), w.ds(0xD4FB + slot))"),
    ('0E75', "if w.byte(w.far(0xD7D2), 1) != 1:", "if w.byte(w.far(0xD7D2), 1) == 1:"),
    ('0E75', "w.call('06E8:0DCC', 8, 2, bp)", "w.call('06E8:0DCC', 8, 1, bp)"),
    ('0E75', "enter(5, w.ds(0xD7E6))", "enter(5, w.ds(0xD7E7))"),
    ('0E75', "seed(0xD7E7)", "enter(w.local(bp - 6) + 1, w.ds(0xD7E7))"),
    ('0E75', "for week in range(1, 0x3B):", "for week in range(1, 0x3A):"),
    ('2207', "w.set_byte(block, base + signed(won), club)", "w.set_byte(block, base + 1 - signed(won), club)"),
    ('2207', "(0x11, 0x33, 2), (0x12, 0x33, 2)", "(0x11, 0x25, 2), (0x12, 0x25, 2)"),
    ('2207', "w.call('1B55:1ADA', club, 0x30, 0x35)", "w.call('1B55:1735', club, 0x35)"),
    ('2207', "level = signed(w.byte(w.far(0xD7C2), 0x3E * club - 7))", "level = w.byte(w.far(0xD7C2), 0x3E * club - 7)"),
    ('2207', "(5 if kind in (3, 4) else 7)", "(5 if kind in (3, 4, 6) else 7)"),
    ('246E', "offset = 0x2E * (club - 1) + division", "offset = 0x2E * (club - 1)"),
    ('246E', "start = w.ds(0x35A + division)", "start = 16 * division + 1"),
    ('24E9', "max(w.byte(records, record + 9), w.byte(rows, row + 1))", "w.byte(rows, row + 1)"),
    ('24E9', "w.word(rows, row + 8)))", "w.byte(rows, row + 8)))"),
    ('25E7', "for kind in (3, 4, 6, 7, 8):\n                weeks", "for kind in (3, 4, 7, 6, 8):\n                weeks"),
    ('25E7', "w.set_byte(block, entry + 1, w.byte(w.far(0xD7C2), 0x3E * w.ds(0xDCB9 + human) - 8))", "w.set_byte(block, entry + 1, w.byte(w.far(0xD7C2), 0x3E * w.ds(0xDCB9 + human) - 7))"),
    ('26C3', "year = w.byte(w.far(0xD7D2), 1) + w.ds_word(0xDCDA)", "year = w.byte(w.far(0xD7D2), 1) + w.ds(0xDCDA)"),
    ('26C3', "for name in ('06E8:24E9', '06E8:2207', '06E8:246E', '06E8:25E7'):", "for name in ('06E8:2207', '06E8:24E9', '06E8:246E', '06E8:25E7'):"),
    ('26C3', "w.call('06E8:1D4F', w.ds(0xDCB9 + manager),", "w.call('06E8:1D4F', w.ds(0xDCB9 + human),"),
    ('2B01', "w.call('06E8:2836', bp)\n    w.call('06E8:2A76', bp)", "w.call('06E8:2A76', bp)\n    w.call('06E8:2836', bp)"),
    ('32E3', "manager = 1 if w.ds(0xD7D5 + place) == w.ds(0xDCBA) else 2\n            w.set_byte", "manager = 2\n            w.set_byte"),
    ('32E3', "if w.local_byte(bp - 3) != 0:\n            manager = 1 if w.ds(0xD7D5 + place) == w.ds(0xDCBA) else 2\n            state", "if w.local_byte(bp - 3) == 1:\n            manager = 1 if w.ds(0xD7D5 + place) == w.ds(0xDCBA) else 2\n            state"),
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
