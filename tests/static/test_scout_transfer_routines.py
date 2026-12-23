"""T564 (F559): twelve transfer routines read as machine code: the scout's result rows (`01EF:0626`), the club-minimum refusal (`06A2`), the scout's six tests and filter (`1043` to `1324`), the walk
(`13BD`) and the chairman's squad limit (`1B55:5D5D`, `5DC7`): the listing, the rules against the routines' machine code, the instructions executed, the record."""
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
spec = importlib.util.spec_from_file_location("t564_check", ROOT / "runs/T564/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


class MutantTimeout(BaseException):         # not an Exception: the checker's own `except Exception` must not swallow it
    pass


def _timeout(signum, frame):
    raise MutantTimeout('a mutant ran too long')


def small_cases():
    rng = random.Random(77)
    return [check.CASES[name](rng) for name in check.NAMES for _ in range(30)] + [n[1:4] for n in check.NAMED] + check.boundary_cases()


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


@pytest.mark.parametrize('site', check.CITED[::25] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')], callees=[]) != []


def test_the_twelve_routines_are_pinned_whole():
    counts = {name: len(check.instructions(name)) for name in check.NAMES}
    assert counts == {'0626': 46, '06A2': 39, '1043': 36, '10B1': 45, '113B': 32, '119D': 34, '1207': 36, '1278': 57, '1324': 60, '13BD': 123, '5D5D': 35, '5DC7': 59} and len(check.CITED) == 602


def test_the_stubs_pop_what_the_callees_pop():
    assert check.listing_problems(pins={}, cited=[], callees=check.CALLEES) == []
    wrong = [(n, seg, addr, at, 'retf 2') for n, seg, addr, at, _ in check.CALLEES[:1]]
    assert check.listing_problems(pins={}, cited=[], callees=wrong) != []


# ---------------------------------------------------------------- the rules against the machine code

def test_the_named_calls():
    assert check.named_problems() == []


def test_the_random_and_boundary_calls():
    assert check.comparison_problems() == []


def test_every_instruction_is_executed():
    check.comparison_problems()
    assert check.coverage_problems() == []


def walked(case):
    """The ids in the list the walk leaves, and the count."""
    ds = dict(got(case)['diff']['ds'])
    before = check.build_state(*case)['ds']
    word = lambda a: ds.get(a, before[a]) | ds.get(a + 1, before[a + 1]) << 8
    return [word(0xD1DA + 2 * n) for n in range(1, word(0xD686) + 1)]


def test_the_walk_lists_in_table_order_without_the_own_club_then_the_other_manager():
    case = next(n[1:4] for n in check.NAMED if n[0].startswith('13BD'))
    assert walked(case) == [1, 3, 4]


def test_the_list_stops_at_400():
    full = {c: [(s, 1) for s in range(1, 21)] for c in range(1, 7)}
    case = check.case_13bd(random.Random(31), table={i: 1 for i in range(1, 177)}, clubs=full, second=[], own=2, k=2, manned=1, ready=True)
    assert walked(case) == [1] * 400


def test_the_list_starts_at_the_second_word():
    case = check.case_13bd(random.Random(32), table={1: 1}, clubs={1: [(1, 1)]}, second=[], own=9, k=1, manned=0, ready=True)
    changed = dict(got(case)['diff']['ds'])
    assert changed[0xD1DC] == 1 and 0xD1DA not in changed


def test_the_rows_start_at_4_and_stop_at_the_count():
    g = got(check.case_0626(random.Random(1), 3, 9, 2))
    assert [c[2] for c in g['calls'] if c[0] == '1B55:1FF1'] == [4, 5, 6, 7, 8, 9, 10]
    assert [c[2] for c in got(check.case_0626(random.Random(2), 1, 60, 1))['calls'] if c[0] == '1B55:1FF1'] == list(range(4, 24))


def test_a_club_under_its_minimum_refuses_and_one_at_it_sells():
    answers = [got(check.case_06a2(random.Random(4), 3, (9, 8), 5, squad, 18))['value'][0] for squad in (17, 18, 19)]
    assert answers == [1, 0, 0]
    assert got(check.case_06a2(random.Random(4), 3, (3, 8), 5, 0, 18))['value'][0] == 0


def test_the_chairman_limit_divides_the_rating_toward_0():
    for rating, need in ((0, 22), (1, 22), (16, 22), (17, 23), (255, 37)):
        below = check.case_5dc7(random.Random(5), 20, need - 21, rating, 1, 5, 7)
        at = check.case_5dc7(random.Random(5), 20, need - 20, rating, 1, 5, 7)
        assert [got(below)['value'][0], got(at)['value'][0]] == [0, 1], rating


def test_the_price_band_takes_its_bound_and_not_the_next():
    def answer(price):
        case = check.case_test('1278', random.Random(2), {1: 1}, pid=3, price=price)
        check.put(case[2]['ds'], 0x1F0, 100, 4)
        check.put(case[2]['ds'], 0x1F4, 200, 4)
        return got(case)['value'][0]
    assert [answer(p) for p in (99, 100, 199, 200, -1)] == [0, 1, 1, 0, 0]


MUTANTS = [     # (a piece of the model, a wrong reading of it)
    ("    if top == 0 or top > 0xFFEC:", "    if top > 0xFFEC:"),
    ("        if n <= m.word(DS, 0xD686):", "        if n < m.word(DS, 0xD686):"),
    ("    row = 4\n", "    row = 1\n"),
    ("    if club == m.byte(DS, 0xDCBA) or club == m.byte(DS, 0xDCBB):", "    if club == m.byte(DS, 0xDCBA):"),
    ("    return 1 if m.byte(cseg, coff + 0x32) < m.byte(DS, 0xA262 + level) else 0", "    return 1 if m.byte(cseg, coff + 0x32) <= m.byte(DS, 0xA262 + level) else 0"),
    ("    level = signed8(m.byte(cseg, coff + 0x37))", "    level = m.byte(cseg, coff + 0x37)"),
    ("    if m.flag(0x23) != 0 and home:", "    if m.flag(0x23) != 0:"),
    ("<= years < m.byte(DS, 0x1E4 + i):", "<= years <= m.byte(DS, 0x1E4 + i):"),
    ("    for i in range(1, 8):", "    for i in range(1, 7):"),
    ("    if m.flag(0x1D) != 0 and rating(m, player) < 9:", "    if m.flag(0x1D) != 0 and rating(m, player) <= 9:"),
    ("    value = signed8(m.byte(seg, off + 6))", "    value = m.byte(seg, off + 6)"),
    ("(m.byte(seg, off + 8) == 0 or value < 9):", "value < 9:"),
    ("    for i in range(1, 10):", "    for i in range(1, 9):"),
    ("cost(m, player) < bound(m, i + 1):", "cost(m, player) <= bound(m, i + 1):"),
    ("    return v ^ 0x80000000", "    return v"),
    ("    if m.byte(seg, off) == own_club:\n        return 0\n", ""),
    ("    if m.flag(8 + m.byte(seg, off + 7)) == 0:", "    if m.flag(8) == 0:"),
    ("        m.put_word(DS, 0xD1DA + 2 * (count + 1), player)", "        m.put_word(DS, 0xD1DA + 2 * count, player)"),
    ("    if count < 400:\n", "    if count < 500:\n"),
    ("    m.put_word(SS, bp - 6, 1)\n", ""),
    ("    m.put(DS, 0x1E3, 1)\n", ""),
    ("        if number == own:\n            continue\n", ""),
    ("    if m.byte(DS, 0xDCB9 + other) == 0:\n        return\n", ""),
    ("    other = m.byte(DS, 0x20F + m.manager())", "    other = m.manager()"),
    ("        if m.byte(aseg, aoff + 1) > 0x11 and", "        if m.byte(aseg, aoff + 1) >= 0x11 and"),
    (" and m.byte(cseg, coff + 0xC) != 0:", ":"),
    ("count_list(m, cseg, coff) + count_list(m, seg, (off + 40 * manager + 0x30) & 0xFFFF)", "count_list(m, cseg, coff)"),
    ("int((rating_of_chairman - 1) / 16) + 22", "(rating_of_chairman - 1) // 16 + 22"),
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
