"""T528 (F523): eight routines of segment `01EF` (`2142`, `22CE`, `232F`, `3524`, `3B5C`, `3CB1`, `4A8F`, `4D08`) run as machine code: the listing, the rule against the routines' machine code, the named claims, the
instructions executed, the record."""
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
spec = importlib.util.spec_from_file_location("t528_check", ROOT / "runs/T528/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
lspec = importlib.util.spec_from_file_location("t528_listing", ROOT / "runtime" / "emul" / "listing.py")
listing = importlib.util.module_from_spec(lspec)
lspec.loader.exec_module(listing)
RECORD = json.loads(check.RECORD.read_text())
CASES = [n[1:4] for n in check.NAMED] + check.boundary_cases() + check.random_cases()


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


def run(label):
    return check.machine(*next(n for n in check.NAMED if n[0] == label)[1:4])


def calls_of(got, name):
    return [c[1] for c in got['calls'] if c[0] == name]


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
    assert check.listing_problems(pins={('01EF', '9999'): ('seg_01EF_07.asm', '0', 1)}, cited=[], callees=[]) == ['01EF:9999 is not in seg_01EF_07.asm']


@pytest.mark.parametrize('site', check.CITED[::29] + check.CITED[-1:], ids=lambda s: f'{s[0][4:-4]}-{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')], callees=[]) != []


def test_the_eight_routines_are_pinned_whole():
    for name, listed in (('2142', 82), ('22CE', 37), ('232F', 49), ('3524', 102), ('3B5C', 122), ('3CB1', 14), ('4A8F', 22), ('4D08', 228)):
        file = check.PINS[('01EF', name)][0]
        body = check.routine_lines(check.read_listing(file), name)
        ours = [line for line in body if line[4:6] == '  ' and line[:4].isalnum() and line[6:8] != 'db' and not line[6:].strip().startswith(('db ', 'pstr '))]
        assert len(ours) == listed, name


def test_a_stub_that_pops_what_the_return_does_not_is_found():
    one = next(c for c in check.CALLEES if c[4] == 'retf 8')
    assert check.listing_problems(pins={}, cited=[], callees=[one]) == []
    for text in ('retf 6', 'ret 8', 'retf'):
        assert check.listing_problems(pins={}, cited=[], callees=[(*one[:4], text)]) != [], text


def test_every_stub_has_its_return_pinned_and_every_routine_returns_as_the_oracle_calls_it():
    assert {f'{c[1]}:{c[2]}' for c in check.CALLEES} == {v[0] for v in check.ORACLE.STUBS.values()} and len(check.CALLEES) == 43
    routines = listing.routines()
    for name, entry in check.ORACLE.ENTRIES.items():
        info = routines[(0x01EF, int(name, 16))]
        assert info['returns'] == {entry[1]} and info['frame'] is True, name
    for (seg, off), stub in check.ORACLE.STUBS.items():
        assert routines[(seg, off)]['returns'] == {'far' if stub[2] else 'near'}, stub[0]


def test_no_stub_overwrites_an_instruction_of_the_routine_it_is_a_stub_of():
    for name, entry in check.ORACLE.ENTRIES.items():
        for (seg, off), v in check.ORACLE.STUBS.items():
            if v[0] in entry[4] and seg == 0x01EF:
                assert not entry[0] - 2 <= off <= entry[3], (name, v[0])


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_cases_execute_every_instruction():
    assert {name: (done, listed, missed) for name, (done, listed, missed) in check.coverage(CASES).items()} == {
        '2142': (82, 82, []), '22CE': (37, 37, []), '232F': (49, 49, []), '3524': (102, 102, []), '3B5C': (122, 122, []), '3CB1': (14, 14, []), '4A8F': (22, 22, []), '4D08': (228, 228, [])}


def test_the_cases_are_the_same_every_time():
    assert repr(check.boundary_cases()) == repr(check.boundary_cases()) and repr(check.random_cases()) == repr(check.random_cases())
    assert (len(check.NAMED), len(check.boundary_cases()), len(check.random_cases())) == (32, 448, 710)


# ---------------------------------------------------------------- the named claims

def test_2142_shows_the_movement_lists_after_the_first_season_only():
    later = run('2142: a later season shows the two movement lists')
    first = run('2142: the first season (counter 1) does not')
    assert [w[:3] for w in calls_of(later, '01EF:1EAA')] == [[1, 16, 0], [17, 32, 1], [33, 48, 2], [49, 64, 3], [65, 80, 4], [81, 96, 5], [97, 176, 6]]
    assert [w[2:4] for w in calls_of(later, '01EF:1FF2')] == [[check.DS, 0x5E10], [check.DS, 0x5A8A]]
    assert calls_of(first, '01EF:1FF2') == [] and len(first['calls']) == 11 and calls_of(run('2142: the counter is read after the seven calls'), '01EF:1FF2') == []
    assert [w[2:] for w in calls_of(first, '24BC:0222')] == [[0x2A, 0], [0x2A, 0], [7, 0], [7, 0]]


def test_22CE_writes_the_places_of_the_list_and_restores_it():
    got = run('22CE: the rank of each place of the list')
    assert calls_of(got, '24BC:01C2') == [[check.DS, 0xD7D6, check.DS, 0xD4FC, 0xB0]] and calls_of(got, '24BC:0203') == [[check.DS, 0xD4FC, check.DS, 0xD7D6, 0xB0]]
    assert calls_of(got, '01EF:21F0')[0][:2] == [1, 0xB0]
    after = got['final']['club']
    ds = check.build_memory((), next(n for n in check.NAMED if n[0].startswith('22CE: the rank'))[3])[check.SPACES['ds']:]
    assert [after[check.CLUB_AT + 0x3E * ds[0xD7D5 + k] - 0x3E + 0x33] for k in range(1, 177)] == list(range(1, 177))


def test_232F_leaves_the_first_season_alone():
    got = run('232F: the first season changes nothing')
    before = check.build_memory((), next(n for n in check.NAMED if n[0] == '232F: the first season changes nothing')[3])
    assert got['final']['ds'] == bytes(before[check.SPACES['ds']:check.SPACES['ds'] + 0x10000]) and got['calls'] == []


def test_3524_sacks_the_own_clubs_staff_and_hires_the_others():
    own, other = run('3524: Return on a staff of the own club: sacked'), run('3524: Return on a staff of another club: hired')
    assert [w[0] for w in calls_of(own, '01EF:32DE')] == [5] and calls_of(own, '01EF:311D') == []
    assert [w[0] for w in calls_of(other, '01EF:311D')] == [5] and calls_of(other, '01EF:32DE') == []
    escape = run('3524: Escape at once draws, reads, moves the cursor and leaves')
    assert [c[0] for c in escape['calls']] == ['01EF:2EFA', '01EF:3377', '01EF:2FF3', '232A:052F', '26C9:0A12', '232A:099B', '232A:0FD7']
    assert calls_of(escape, '232A:0FD7') == [[check.DS, 0x27E, check.DS, 0x27C, 20, 200]]


def test_3524_the_role_keys_change_the_key_to_5_or_6_and_redraw():
    got = run('3524: the two role keys and a cursor key')
    assert [c[2] for c in got['calls'] if c[0] == '232A:0EC4'] == [[6], [6], [5], [5], [5]]
    assert len(calls_of(got, '232A:0FD7')) == 2 and len(calls_of(got, '01EF:2EFA')) == 6          # the key 5 itself is a cursor key; the Escape too


def test_3B5C_draws_the_rating_from_the_rank_and_two_draws():
    assistants = run('3B5C: a group of assistants (kind 0)')
    physios = run('3B5C: a group of physios (kind 1): 32 lower')
    assert len(calls_of(assistants, '232A:076D')) == 176 * 2 + 24 == len(calls_of(physios, '232A:076D'))
    assert [c for c in calls_of(assistants, '232A:076D')[-24:]] == [[0x2C]] * 24 and calls_of(physios, '232A:076D')[:2] == [[0x20], [0x20]]
    memory = check.build_memory((1, 0, 0), next(n for n in check.NAMED if n[0].startswith('3B5C: a group of assistants'))[3])
    rank = memory[check.SEGMENTS['club'] * 16 + check.CLUB_AT + 0x33]
    value = (0xB1 - rank + 30 - 3) & 0xFFFF
    assert calls_of(assistants, '24BC:04C0')[0] == [0, 1, 0xFFFF if value & 0x8000 else 0, value]


def test_3CB1_builds_the_five_groups():
    got = run('3CB1: five groups of 200')
    assert [(w[0], w[1] & 0xFF) for w in calls_of(got, '01EF:3B5C')] == [(1, 0), (201, 1), (401, 2), (601, 3), (801, 4)]


def test_4A8F_draws_the_european_cup_only_with_the_flag_and_shows_the_news_in_weeks_10_to_22():
    week20, week27 = run('4A8F: the European Cup round of week 20'), run('4A8F: week 27: no European Cup draw, no news screen')
    assert week20['calls'] == [['06E8:1384', [20, 6], []], ['06E8:1384', [20, 7], []], ['06E8:1384', [20, 8], []], ['1B55:3D6D', [20], []]]
    assert week27['calls'] == [['06E8:1384', [27, 7], []], ['06E8:1384', [27, 8], []]]


def test_4D08_the_draws_of_the_week():
    for week, args in ((12, [0x14, 1]), (22, [0x1B, 1]), (33, [0x27, 0]), (43, [0x30, 0])):
        got = run(f'4D08: week {week}: the ties of {args[0]}')
        assert [w[:2] for w in calls_of(got, '01EF:4A8F')] == [args] and calls_of(got, '06E8:0AD1') == []
    final = run('4D08: week 53: the final')
    assert calls_of(final, '06E8:1384') == [[0x39, 6]]
    cup = run('4D08: a cup week of kind 3 (group/replay)')
    assert len(calls_of(cup, '06E8:106A')) == 1 and calls_of(cup, '06E8:0AD1')[0][1] == 3
    for label in ('4D08: week 37 with kind 3', '4D08: week 51 with kind 4'):
        assert calls_of(run(label), '06E8:0AD1') == []


def test_4D08_the_season_end_runs_the_rollover_and_the_new_head():
    got = run('4D08: week 58: the season ends')
    names = [c[0] for c in got['calls']]
    start = names.index('232A:06E5')
    assert names[start:] == ['232A:06E5', '1B55:7991', '01EF:29CE', '01EF:29CE', '01EF:25FD', '01EF:2CD1', '01EF:3A66']
    assert calls_of(got, '232A:06E5') == [[0x01EF, 0x4CB6]]
    quiet = run('4D08: the season ends and the new season starts at week 0')
    assert '1B55:7991' not in [c[0] for c in quiet['calls']] and quiet['final']['rec'][check.REC_AT + 4] == 1


def test_4D08_keeps_the_record_pointer_from_its_entry():
    got = run('4D08: the record pointer is kept from the entry')
    assert got['final']['rec'][check.REC_AT] == 12 and got['final']['rec'][check.REC_AT + 4] == 1


def test_4D08_reads_the_calendar_kind_after_the_matchday():
    got = run('4D08: the calendar kind is read after the matchday')
    assert calls_of(got, '06E8:0AD1') == [[0x4321, 3]]


# ---------------------------------------------------------------- wrong rules

WRONG = [
    ('2142', "(97, 176, 6))", "(97, 175, 6))"),
    ('2142', "if w.byte(state, 1) != 1:\n        w.call('01EF:1FF2'", "if w.byte(state, 1) == 1:\n        w.call('01EF:1FF2'"),
    ('22CE', "w.set_byte(clubs, 0x3E * club - 0x3E + 0x33, place)", "w.set_byte(clubs, 0x3E * club - 0x3E + 0x34, place)"),
    ('22CE', "'24BC:0203', w.DS, 0xD4FC, w.DS, 0xD7D6", "'24BC:0203', w.DS, 0xD7D6, w.DS, 0xD4FC"),
    ('232F', ") >> 2)", ") >> 1)"),
    ('232F', "level -= 0x100", "level += 0"),
    ('232F', "((3 * fans + 3 + goal - rank) & 0xFFFF) >> 2", "max(0, 3 * fans + 3 + goal - rank) >> 2"),
    ('3524', "leave = key == 1", "leave = key == 27"),
    ('3524', "w.call('01EF:32DE', member, bp)", "w.call('01EF:311D', member, bp)"),
    ('3524', "if w.byte(staff, 4 * member) == club:", "if w.byte(staff, 4 * member) != club:"),
    ('3524', "club = w.ds(0xDCB9 + manager)", "club = w.ds(0xDCBA + manager)"),
    ('3524', "w.set_ds(0xDE88, 6)", "w.set_ds(0xDE88, 5)"),
    ('3524', "'232A:0FD7', w.DS, 0x27E, w.DS, 0x27C", "'232A:0FD7', w.DS, 0x27C, w.DS, 0x27E"),
    ('3B5C', "handicap = 0x20", "handicap = 0"),
    ('3B5C', "value = (0xB1 - rank - handicap + second - first)", "value = (0xB1 - rank - handicap + first - second)"),
    ('3B5C', "min(rating & 0xFF, 0xB0)", "rating & 0xFF"),
    ('3B5C', "if number <= 0xB0:", "if number < 0xB0:"),
    ('3B5C', "if w.byte(staff, entry + 3) == 1:", "if w.byte(staff, entry + 3) == 0:"),
    ('3CB1', "1 + 0xC8 * kind", "1 + 0xC0 * kind"),
    ('3CB1', "(register & 0xFF00) | kind", "kind"),
    ('4A8F', "if number >= 10 and number <= 22:", "if number >= 10:"),
    ('4A8F', "if flag & 0xFF != 0:", "if flag != 0:"),
    ('4D08', "week != 0x25 and week != 0x33", "week != 0x25"),
    ('4D08', "w.call('06E8:1384', 0x39, 6)", "w.call('06E8:1384', 0x39, 7)"),
    ('4D08', "if w.byte(state, 0) % 6 == 0:", "if w.byte(state, 0) % 7 == 0:"),
    ('4D08', "(9, 18, 25, 31, 37, 43, 48, 53, 57)", "(9, 18, 25, 31, 37, 43, 48, 53)"),
    ('4D08', "or fixture == 6:", "or fixture == 5:"),
    ('4D08', "in (0x25, 0x33, 0x39):", "in (0x25, 0x33):"),
    ('4D08', "state = w.far(0xD7D2)\n    w.call('232A:0085')", "w.call('232A:0085')\n    state = w.far(0xD7D2)"),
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
