"""T544 (F539): nine routines of the segment `1B55` read as machine code: `0F95` (the amount with its commas), `101E` (the big digit writer), `167D` (the match line), `18BB` (the second-leg line), `345A` (the middle
box's dispatcher), `34B1` (the cup prize posting), `3875` (the chairman's test), `5CA9` (the first free squad slot) and `6447` (the club's best-player records): the listing, the rules against the routines' machine
code, the instructions executed, the record."""
import importlib.util
import json
import random
import resource
import signal
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t544_check", ROOT / "runs/T544/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


class MutantTimeout(BaseException):         # not an Exception: the checker's own `except Exception` must not swallow it
    pass


def _timeout(signum, frame):
    raise MutantTimeout('a mutant ran too long')


def small_cases():
    rng = random.Random(77)
    return [check.CASES[name](rng) for name in check.NAMES for _ in range(30)] + [n[1:4] for n in check.NAMED] + check.boundary_cases()[::2]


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
    assert check.listing_problems(pins={('1B55', '9999'): ('seg_1B55_12.asm', '0', 1)}, cited=[], callees=[]) == ['1B55:9999 is not in seg_1B55_12.asm']


@pytest.mark.parametrize('site', check.CITED[::25] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')], callees=[]) != []


def test_the_nine_routines_are_pinned_whole():
    counts = {name: len(check.instructions(name)) for name in check.NAMES}
    assert counts == {'0F95': 56, '101E': 57, '167D': 74, '18BB': 107, '345A': 37, '34B1': 70, '3875': 38, '5CA9': 20, '6447': 67} and len(check.CITED) == 526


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


def test_the_amount_has_commas_every_third_digit_from_the_right():
    for value, text in ((0, '0'), (999, '999'), (1000, '1,000'), (1234567, '1,234,567'), (-100, '-100'), (-1000, '-1,000'), (-0x80000000, '-2,147,483,648')):
        diff = got(check.case_0f95(random.Random(1), value, 0x100))['diff']['buf']
        assert bytes(v for _, v in diff) == bytes([len(text)]) + text.encode(), value


def test_the_second_leg_line_increments_the_row_it_is_given():
    """Two rows a two-legged tie: `16EF` and `14E6` pass the row variable they use for the match line."""
    for flag_state in (0x10, 0x20):
        case = check.fixture_case(random.Random(5), '18BB', 5, 10, state=0x10, opp=7, flag=12, fstate=flag_state)
        buf = dict(got(case)['diff']['buf'])
        at = case[1][4]
        before = case[2]['buf'][at] | case[2]['buf'][at + 1] << 8
        assert (buf.get(at, before & 0xFF) | buf.get(at + 1, before >> 8) << 8) == (before + 1) & 0xFFFF


def test_the_aggregate_of_sixteen_goals_carries_into_the_other_side():
    case = check.fixture_case(random.Random(21), '18BB', 5, 10, state=0x20, opp=7, flag=10, fstate=0x20, score=0xFF)
    digits = [c[2] for c in got(case)['calls'] if c[0] in ('232A:0283', '232A:039D') and c[3] == ((case[2]['buf'][case[1][4]] | case[2]['buf'][case[1][4] + 1] << 8) & 0xFF)]
    numbers = [d for d in digits if d != b'\x01\xfb']
    assert numbers == [b'\x0214', b'\x0215']          # 15 + 15 = 30 each: the packed byte (30 << 4) + 30 = 510 is 0xFE modulo 256, shown as 14 and 15


def test_the_chairman_refuses_below_the_limit_only():
    for delta, al in ((-1, 1), (0, 0), (1, 0)):
        answer = got(check.case_3875(random.Random(2), cash=-30000 + delta, cost=10000, facility=20000, manager=1))
        assert answer['value'][0] == al, delta
        assert bool([c for c in answer['calls'] if c[0] == '24BC:0702']) == bool(al)


def test_the_goalkeeper_gets_the_first_record_only():
    case = check.case_6447(random.Random(39), delta=1, log=0, position=0)
    player, club = case[1][0], case[1][1]
    record = case[2]['offsets']['clubs'] + 0x2E * club - 0x2E
    changed = {at for at, _ in got(case)['diff']['clubs']}
    assert changed and changed <= set(range(record + 0x28, record + 0x2E))


MUTANTS = [     # (a piece of the model, a wrong reading of it)
    # 0F95
    ("return pascal_text(f'{signed32(value):,}')", "return pascal_text(f'{signed32(value)}')"),
    ("return pascal_text(f'{signed32(value):,}')", "return pascal_text(f'{value:,}')"),
    ("return pascal_text(f'{signed32(value):,}')", "return pascal_text(f'{abs(signed32(value)):,}')"),
    # 101E
    ("        m.put(DS, 0xF20, colour)\n", ""),
    ("for ch in reversed(amount(high << 16 | low)[1:]):", "for ch in amount(high << 16 | low)[1:]:"),
    ("m.byte(DS, 0xF20 + comma), bytes([1, ch])", "m.byte(DS, 0xF20), bytes([1, ch])"),
    ("row, column + comma)", "row, column)"),
    ("            if not comma:\n                column -= 2", "            column -= 2"),
    ("                column -= 2", "                column -= 1"),
    # 167D and the helpers
    ("m.name_right(club, row, column - 3)", "m.name_right(club, row, column)"),
    ("        m.name_left(other, row, column + 5)\n", "        m.name_left(other, row, column)\n"),
    ("other = m.entry(club, week, 1)", "other = m.entry(club, week, 0)"),
    ("m.paint('232A:041B', 5, b'\\x01v', row, column + 1)", "m.paint('232A:041B', 9, b'\\x01v', row, column + 1)"),
    ("        if m.entry(club, week, 2) >> 4 > 1:\n            m.goals(m.score(club, week), row, column)\n", "        if m.entry(club, week, 2) >> 4 > 0:\n            m.goals(m.score(club, week), row, column)\n"),
    ("            m.mark(club, week, row, column)\n", ""),
    ("        if club != 0:\n            self.club_colour(club)\n            self.write('232A:0283'", "        if True:\n            self.club_colour(club)\n            self.write('232A:0283'"),
    ("self.paint('232A:030C', 9, self.pascal(DS, 0xF10), row, column)", "self.paint('232A:030C', 5, self.pascal(DS, 0xF10), row, column)"),
    ("self.colour(self.ask('1B55:0EA2', club))", "self.ask('1B55:0EA2', club)"),
    ("self.put_word(DS, 0xDD64, value & 0xFF)", "self.put(DS, 0xDD64, value)"),
    ("            colour = self.byte(DS, 0xFE1)", "            colour = self.byte(DS, 0xFE0)"),
    ("        colour = 6\n", "        colour = 5\n"),
    ("low, high = packed & 0xF, packed >> 4", "high, low = packed & 0xF, packed >> 4"),
    ("pascal_text(str(high)), row, column + 2)", "pascal_text(str(high)), row, column + 3)"),
    ("        if self.entry(club, week, 2) >> 4 == 8:", "        if self.entry(club, week, 2) >> 4 >= 8:"),
    ("        elif self.entry(self.entry(club, week, 1), week, 2) >> 4 == 8:", "        elif self.entry(club, week, 2) >> 4 == 2:"),
    ("self.write('232A:039D', tick, row, column - 2)", "self.write('232A:039D', tick, row, column + 4)"),
    # 18BB
    ("        m.put_word(seg, off, m.word(seg, off) + 1)\n", ""),
    ("pascal_text('1st leg:  v'), row, column - 0x11)", "pascal_text('1st leg:  v'), row, column)"),
    ("            m.goals(m.score(club, week), row, column - 8)\n", "            m.goals(m.score(club, week), row, column - 6)\n"),
    ("            m.goals(m.score(m.entry(club, week, 1), flag), row, column + 9)\n", "            m.goals(m.score(club, flag), row, column + 9)\n"),
    ("        if m.entry(club, flag, 2) >> 4 > 1:\n", "        if m.entry(club, week, 2) >> 4 > 1:\n"),
    ("            high = (first >> 4) + (second >> 4)\n", "            high = (first >> 4) + (second & 0xF)\n"),
    ("            m.goals((high << 4) + low & 0xFF, row - 1, column)\n", "            m.goals((high << 4) | (low & 0xF), row - 1, column)\n"),
    ("            m.mark(club, flag, row - 1, column)\n", "            m.mark(club, week, row - 1, column)\n"),
    # 345A
    ("        m.call('232A:052F', DS, 0x6346, DS, 0xDD5C)\n", ""),
    ("            m.call('1B55:2EFA', club, word & 0xFF)\n", "            m.call('1B55:2EFA', club, word)\n"),
    ("        elif view == 3:\n", "        else:\n"),
    # 34B1
    ("        if club != 0 and m.entry(club, week, 1) != 0 and m.entry(club, week, 0) == kind & 0xFF:", "        if club != 0 and m.entry(club, week, 0) == kind & 0xFF:"),
    ("        if club != 0 and m.entry(club, week, 1) != 0 and m.entry(club, week, 0) == kind & 0xFF:", "        if club != 0 and m.entry(club, week, 1) != 0 and m.entry(club, week, 0) == kind:"),
    ("prize = m.word(DS, 0x108A + 2 * (byte - ((byte & 0x80) << 1)))", "prize = m.word(DS, 0x108A + 2 * byte)"),
    ("total = m.long(seg, at) + prize * 1000", "total = m.long(seg, at) + prize * 100"),
    ("at = off + 0x5E * manager - 0x3C", "at = off + 0x5E * manager - 0x30"),
    # 3875
    ("limit = signed32(-(facility + 20000))", "limit = signed32(-facility)"),
    ("short = signed32(cash - (high << 16 | low)) < limit", "short = signed32(cash - (high << 16 | low)) <= limit"),
    ("short = signed32(cash - (high << 16 | low)) < limit", "short = (cash - (high << 16 | low)) & 0xFFFFFFFF < limit & 0xFFFFFFFF"),
    ("- m.long(seg, record + 0x3A) + m.long(seg, record + 0x2A)", "- m.long(seg, record + 0x3A)"),
    ("        if short:\n            m.call(", "        if not short:\n            m.call("),
    # 5CA9
    ("ax = next((i for i in range(1, 21) if not m.word(seg, off + 2 * i - 2)), 0)", "ax = next((i for i in range(1, 20) if not m.word(seg, off + 2 * i - 2)), 0)"),
    ("ax = next((i for i in range(1, 21) if not m.word(seg, off + 2 * i - 2)), 0)", "ax = next((i for i in range(20, 0, -1) if not m.word(seg, off + 2 * i - 2)), 0)"),
    # 6447
    ("if value > m.word(record[0], record[1] + 0x2A):", "if value >= m.word(record[0], record[1] + 0x2A):"),
    ("        if m.byte(p8_seg, position):\n", "        if True:\n"),
    ("        if log & 0xFF:\n", "        if log:\n"),
    ("                keep(record[1] + 0x1C, skill)", "                keep(record[1] + 0x22, skill)"),
    ("            m.put_word(record[0], at + 2, value)", "            m.put_word(record[0], at + 2, player)"),
    ("            m.put(record[0], at + 5, m.byte(p8_seg, position))\n", ""),
    ("m.byte(class_seg, class_off + player)", "m.byte(class_seg, class_off + player - 1)"),
]


def _mutant_cap(old_limit):
    """The address-space cap for one mutant: 6 GiB above what the process already maps (the tests before it in a CI chunk
    can leave it large), never above the limits already set."""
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


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    signal.signal(signal.SIGALRM, _timeout)
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (_mutant_cap(old_limit), old_limit[1]))      # a looping mutant fails with MemoryError, not an OOM kill
    signal.alarm(30)                        # a wrong reading may loop for ever (and grow the list of calls): that too is a rule found wrong
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []
    except (MutantTimeout, MemoryError):    # a runaway mutant: the rule is found wrong (the real rule stays far below the cap)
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
