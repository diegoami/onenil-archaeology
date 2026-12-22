"""T568 (F563): eleven staff and career routines read as machine code: the signing-on bonus, the staff panel, the hire and the sack, the next and previous role, the list frame, the staff exchange and
its event (`01EF:2D98` to `37A6`), the league results screen (`3DD9`) and the league table screen (`467A`): the listing, the rules against the routines' machine code, the instructions executed, the
record."""
import importlib.util
import json
import random
import resource
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t568_check", ROOT / "runs/T568/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


class MutantTimeout(BaseException):         # not an Exception: the checker's own `except Exception` must not swallow it
    pass


def _timeout(signum, frame):
    raise MutantTimeout('a mutant ran too long')


def small_cases():
    rng = random.Random(77)
    return [check.CASES[name](rng) for name in check.NAMES for _ in range(25)] + [n[1:4] for n in check.NAMED] + check.boundary_cases()


SMALL = small_cases()


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    mod.__file__ = str(check.HERE / 'model.py')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


def got(case):
    return check.machine(*case)


# ---------------------------------------------------------------- the listing

def test_the_listing_holds_every_pinned_routine_and_cited_instruction():
    assert check.listing_problems() == []


@pytest.mark.parametrize('key', sorted(check.PINS))
def test_a_changed_routine_is_found(key):
    name = check.PINS[key][0]
    lines = check.read_listing(name).splitlines()
    head = next(i for i, l in enumerate(lines) if l.startswith(f'; ---- routine {key[0]}:{key[1]}'))
    body = next(i for i in range(head + 1, len(lines)) if lines[i][:4].isalnum() and lines[i][4:6] == '  ')
    lines[body] = lines[body][:6] + ('00' if lines[body][6:8] != '00' else '01') + lines[body][8:]
    problems = check.listing_problems(read=lambda n: '\n'.join(lines) if n == name else check.read_listing(n))
    assert f'{key[0]}:{key[1]} in {name} changed' in problems


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('01EF', '9999'): ('seg_01EF_01.asm', '0', 1)}, cited=[], callees=[]) == ['01EF:9999 is not in seg_01EF_01.asm']


@pytest.mark.parametrize('site', check.CITED[::30] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')], callees=[]) != []


def test_the_eleven_routines_are_pinned_whole():
    counts = {name: len(check.instructions(name)) for name in check.NAMES}
    assert counts == {'2D98': 22, '2FF3': 91, '311D': 161, '32DE': 31, '3332': 11, '3352': 11, '3377': 171, '36E5': 64, '37A6': 103, '3DD9': 91, '467A': 78} and len(check.CITED) == 834


def test_the_stubs_pop_what_the_callees_pop():
    assert check.listing_problems(pins={}, cited=[], callees=check.CALLEES) == []
    wrong = [(n, seg, addr, at, 'retf 0x63') for n, seg, addr, at, _ in check.CALLEES[:1]]
    assert check.listing_problems(pins={}, cited=[], callees=wrong) != []


# ---------------------------------------------------------------- the rules against the machine code

def test_the_named_calls():
    assert check.named_problems() == []


def test_the_random_and_boundary_calls():
    assert check.comparison_problems() == []


def test_every_instruction_is_executed():
    check.comparison_problems()
    assert check.coverage_problems() == []


def calls_of(case, name):
    """The words of the calls to the stub `name`, without the colour word."""
    return [list(c[2:]) for c in got(case)['calls'] if c[0] == name]


def test_the_bonus_is_58_times_the_level_times_the_base():
    assert got(check.case_2d98(random.Random(1), 7, 5, 116, 1, 8))['value'][0] == 58 * 116 * 8
    assert got(check.case_2d98(random.Random(1), 7, 0, 116, 1, 8))['value'][0] == 0


def test_a_club_of_a_higher_level_refuses_and_one_of_the_same_does_not():
    def answers(ranks):
        return calls_of(check.case_311d(random.Random(7), 7, team=5, previous=0, own=2, ranks=ranks, yes=0, name=b'IVIC'), '232A:0098')[0][0]
    assert [answers(r) for r in ((1, 2), (2, 2), (2, 1), (0, 0xFFFF), (0xFFFF, 0))] == [1, 0, 0, 0, 1]


def test_a_previous_team_refuses_without_asking_the_level():
    case = check.case_311d(random.Random(5), 7, team=5, previous=2, own=2, name=b'IVIC')
    assert calls_of(case, '1B55:265B') == [] and calls_of(case, '232A:0098')[0][0] == 1


def test_a_hire_pays_the_bonus_into_the_contracts():
    case = check.case_311d(random.Random(6), 7, team=5, previous=0, own=2, role=1, level=100, ranks=(2, 2), flag=0, yes=1, money=1000, name=b'IVIC', manager=1)
    case[2]['ds'][0x2DD] = 8
    diff = got(case)['diff']['fin']
    state = check.build_state(*case)
    at = case[2]['offsets']['fin'] + 0x5E - 0x24
    after = {**{(at + k) & 0xFFFF: state['regions']['fin'][(at + k) & 0xFFFF] for k in range(4)}, **dict(diff)}
    assert sum(after[(at + k) & 0xFFFF] << 8 * k for k in range(4)) == 1000 + 58 * 100 * 8


def test_hiring_a_staff_member_without_a_team_costs_nothing():
    case = check.case_311d(random.Random(6), 7, team=0, previous=0, own=2, role=1, level=100, flag=0, yes=1, money=1000, name=b'IVIC', manager=1)
    assert 'fin' not in got(case)['diff'] and calls_of(case, '01EF:2E1C') == [[7, 2]]


def test_the_event_takes_a_replacement_only_for_a_computer_club():
    computer = check.case_36e5(random.Random(16), 5, 40, 0, (0, 0))
    human = check.case_36e5(random.Random(17), 5, 40, 1, (40, 0), (b'ARSENAL', b'CELTIC'))
    assert [c[0] for c in got(computer)['calls']] == ['01EF:2DDA', '01EF:2DDA', '01EF:2E1C', '01EF:2E68', '01EF:2E1C', '01EF:23B9', '01EF:23B9']
    assert [c[0] for c in got(human)['calls']] == ['24BC:0702', '01EF:2DDA', '01EF:2DDA', '01EF:2E1C', '01EF:23B9']
    assert calls_of(human, '24BC:0702')[0][0][1:] == b'CELTIC: your assistant has joined ARSENAL'


def test_the_pass_draws_twelve_times_and_a_tie_exchanges_nothing():
    case = check.case_37a6(random.Random(19), [1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6], (2, 2), (0, 0))
    assert [c[0] for c in got(case)['calls']] == ['232A:076D'] * 12


def test_a_window_that_wraps_the_word_lists_no_row():
    def rows(top):
        return len(calls_of(check.case_3377(random.Random(15), top, 1, 1, 0), '232A:039D'))
    assert [rows(t) for t in (1, 0xFFEC, 0xFFED, 0xFFFF)] == [21, 21, 1, 1]            # (the last `039D` is the previous role)


def test_the_results_screen_reads_the_list_of_the_week_not_the_clubs_table():
    """F219 says `DS:D7D5`; the listing reads `DS:D4FB`."""
    case = check.case_3dd9(random.Random(20), 28, 1, [(0, 1)] * 8, 0)
    ds = check.build_state(*case)['ds']
    assert [c[0] for c in calls_of(case, '1B55:167D')] == [ds[0xD4FB + 1 + i] for i in range(8)]
    assert [c[2] for c in calls_of(case, '1B55:167D')] == list(range(6, 22, 2))


def test_the_table_screen_shows_sixteen_rows_from_4():
    case = check.case_467a(random.Random(21), 17, 1)
    assert [c[3] for c in calls_of(case, '01EF:44D1')] == list(range(4, 20))


MUTANTS = [     # (a piece of the model, a wrong reading of it)
    ("return 0 if m.byte(seg, off) == 0 else 58 * m.cost(number)", "return 58 * m.cost(number)"),
    ("return self.byte(seg, off + 2) * self.byte(DS, 0x2DC + signed8(self.byte(seg, off + 3)))",
     "return self.byte(seg, off + 2) * self.byte(DS, 0x2DC + self.byte(seg, off + 3))"),
    ("        if self.human(team):\n            return 0xF\n", ""),
    ("    m.colour_word(0x70)\n", ""),
    ("    if m.byte(seg, off + 1) == 0:\n        m.call('232A:0283', pstr(NONE)", "    if m.byte(seg, off) == 0:\n        m.call('232A:0283', pstr(NONE)"),
    ("refused = 1 if m.byte(seg, off + 1) == own else 0", "refused = 0"),
    ("    if not refused and m.byte(seg, off) != 0:", "    if not refused:"),
    ("order(m.answer('1B55:265B')) > order(mine)", "m.answer('1B55:265B') > mine"),
    ("order(m.answer('1B55:265B')) > order(mine)", "order(m.answer('1B55:265B')) >= order(mine)"),
    ("    previous = m.byte(seg, off)\n", "    previous = m.byte(seg, off + 1)\n"),
    ("    if holder != 0:\n", "    if holder != 0 and previous != 0:\n"),
    ("return pstr((a + b)[:255])", "return pstr((a + b)[:254])"),
    ("    if 3 <= role < 0x80:", "    if 3 <= role:"),
    ("    if role <= 1 or role >= 0x80:", "    if role <= 1:"),
    ("    if top <= 0xFFEC:", "    if top < 0x10000:"),
    ("    if m.byte(seg, off) == own:\n", "    if m.byte(seg, off + 1) == own:\n"),
    ("    if not human:\n        m.call('01EF:2E68'", "    if True:\n        m.call('01EF:2E68'"),
    ("            if m.byte(sseg, soff + 2) >= m.byte(tseg, toff + 2):", "            if m.byte(sseg, soff + 2) > m.byte(tseg, toff + 2):"),
    ("            if m.human(a) or m.human(b) and kind != 1:", "            if m.human(a) or m.human(b):"),
    ("            a = draw(m, league, 8)\n", "            a = draw(m, league, 0)\n"),
    ("if m.byte(seg, at) == 0 and m.byte(seg, at + 2) & 0xF == 1:", "if m.byte(seg, at) == 0 and m.byte(seg, at + 2) == 1:"),
    ("        club = m.byte(DS, 0xD4FB + place)\n        seg, off = m.far(0xD7CA)", "        club = m.byte(DS, 0xD7D5 + place)\n        seg, off = m.far(0xD7CA)"),
    ("    league_title(m, m.byte(DS, 0xD7D5 + first), 2, 7)", "    league_title(m, m.byte(DS, 0xD7D5 + first), 5, 0x15)"),
    ("        for place in range(first, first + 16):", "        for place in range(first, first + 15):"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    signal.signal(signal.SIGALRM, _timeout)
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (mutant_cap(old_limit), old_limit[1]))      # a looping mutant fails with MemoryError, not an OOM kill
    signal.alarm(30)                        # a wrong reading may loop for ever: that too is a rule found wrong
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []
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
    record['cases'][0]['balanced'] = not record['cases'][0]['balanced']
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'records are never overwritten' in out.stdout
