"""T548 (F543): six routines of the segment `0006` read as machine code: `02CA` (the club's fixture list), `0AA0` (the manager's nationality prompt), `0C1E` (the transfer log screen), `10BF` (the configuration box),
`1197` (the main screen's left panel) and `1A67` (the seasonal history loop): the listing, the rules against the routines' machine code, the instructions executed, the record."""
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
spec = importlib.util.spec_from_file_location("t548_check", ROOT / "runs/T548/check.py")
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
    assert check.listing_problems(pins={('0006', '9999'): ('seg_0006_03.asm', '0', 1)}, cited=[], callees=[]) == ['0006:9999 is not in seg_0006_03.asm']


@pytest.mark.parametrize('site', check.CITED[::25] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')], callees=[]) != []


def test_the_six_routines_are_pinned_whole():
    counts = {name: len(check.instructions(name)) for name in check.NAMES}
    assert counts == {'02CA': 236, '0AA0': 75, '0C1E': 346, '10BF': 82, '1197': 267, '1A67': 82} and len(check.CITED) == 1088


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


def test_the_footer_keys_are_four_cells_of_attribute_0x0e():
    case = check.case_02ca(random.Random(1), 17, 5)
    offset = case[2]['offsets']['scr']
    marked = {(at - offset) & 0xFFFF for at, value in got(case)['diff']['scr'] if value == 0xE}
    assert marked == {0xCB0 + 1 + 2 * i for i in range(4)} | {0xCBA + 1 + 2 * i for i in range(4)}


def test_the_configuration_box_toggles_any_value_to_zero_or_one():
    case = check.case_10bf(random.Random(3), [(1, 2), (2, 2)], 1, [0, 0x80, 1, 1, 1])
    offset = case[2]['offsets']['game']
    assert dict(got(case)['diff']['game']) == {offset + 0xF2: 1, offset + 0xF3: 0}


def test_the_message_of_the_history_screen_needs_an_empty_history():
    for records, message in (([], True), ([31], True), ([30], False), ([1], False)):
        calls = got(check.case_1a67(random.Random(4), records, keys=[]))['calls']
        assert any(c[0] == '24BC:0702' for c in calls) == message, records


MUTANTS = [     # (a piece of the model, a wrong reading of it)
    # 02CA
    ("    if first < 0x2F:\n", "    if first <= 0x2F:\n"),
    ("    if first > 1:\n", "    if first > 0:\n"),
    ("        m.attributes(0xCB0, 4, 0xE)", "        m.attributes(0xCB0, 0xE, 4)"),
    ("min(first + 15, 0x3A)", "first + 15"),
    ("entry = off + 0xAE * club + 3 * week - 0xB1\n        kind", "entry = off + 0xAE * club + 3 * week - 0xAE\n        kind"),
    (" and m.byte(clubs_seg, clubs_off + club_record(club) + 0x3A) != 0:", ":"),
    ("        for k in (1, 2):\n", "        for k in (1,):\n"),
    ("shade = m.byte(DS, 0xDA2 + (m.byte(DS, 0xA26A + week) == 0))", "shade = m.byte(DS, 0xDA2 + (m.byte(DS, 0xA26A + week) != 0))"),
    ("m.byte(att_seg, at) * 1000 + m.word(att_seg, at + 1)", "m.byte(att_seg, at) * 100 + m.word(att_seg, at + 1)"),
    ("        if not drawn:\n", "        if True:\n"),
    ("        if opponent != 0:\n", "        if True:\n"),
    ("0xA244 + 8 * (status & 0xF)), row, 0x30", "0xA244 + 8 * (status >> 4)), row, 0x30"),
    ("        if status >> 4 > 1:\n", "        if status >> 4 > 0:\n"),
    ("            m.leaves_colour('1B55:1542'", "            m.call('1B55:1542'"),
    # 0AA0
    ("    if chosen != 0:\n", "    if True:\n"),
    ("    m.put(seg, off + word, m.byte(DS, 0xDCD8))\n", ""),
    ("    m.screen(0x3138)\n", ""),
    ("    m.blit()\n    m.call('0006:0002'", "    m.call('0006:0002'"),
    # 0C1E
    ("        if total >= 0x8000 or index > total:\n", "        if index > total:\n"),
    ("        if m.byte(seg, at + 5) <= 14:\n", "        if m.byte(seg, at + 5) < 14:\n"),
    ("    for index in range(start, ((start + 6) & 0xFFFF) + 1):", "    for index in range(start, ((start + 5) & 0xFFFF) + 1):"),
    ("flag = signed8(m.byte(seg, at + 3))", "flag = m.byte(seg, at + 3)"),
    ("two_digits((year - 1) & 0xFFFF)}'\n        m.paint", "two_digits(year & 0xFFFF)}'\n        m.paint"),
    ("        if position == 0:\n", "        if position != 0:\n"),
    ("m.byte(DS, 0x1E + (position == 0))", "m.byte(DS, 0x1E)"),
    ("m.byte(DS, 0x8708 + position)", "7"),
    ("        row += 3\n        m.put_word", "        row += 2\n        m.put_word"),
    ("m.word(DS, 0x7C7E) + 0xF0", "m.word(DS, 0x7C7E) + 0xA0"),
    # 10BF
    ("    m.paint('232A:041B', 0xE, bytes([1, letter]), row, 0x4F)", "    m.paint('232A:041B', 0xE, bytes([1, letter]), row, 0x4E)"),
    ("m.byte(DS, 0xA2EA + signed8(value))", "m.byte(DS, 0xA2EA + value)"),
    ("        tick(m, 1, m.byte(DS, 0x27))\n", ""),
    ("            if m.byte(DS, 0x20) == 6:\n", "            if m.byte(DS, 0x20) >= 6:\n"),
    ("m.put(game_seg, at, m.byte(game_seg, at) == 0)", "m.put(game_seg, at, m.byte(game_seg, at) ^ 1)"),
    ("        if m.byte(DS, 0xDE88) == 1:\n            return\n\n\ndef left_panel", "        if m.byte(DS, 0xDE88) != 2:\n            return\n\n\ndef left_panel"),
    # 1197
    ("    if club == 0:\n        return\n", ""),
    ("fin_off + 0x5E * human - 0xC", "fin_off + 0x5E * human - 0x10"),
    ("club_record(club) + 0x36))), 8, 0x11)", "club_record(club) + 0x35))), 8, 0x11)"),
    ("    m.put(clubs_seg, other + 0x3A, 1)\n", ""),
    ("    if league < 5:\n", "    if m.byte(clubs_seg, other + 0x37) < 5:\n"),
    ("    venue = m.byte(cal_seg, entry + 2) & 0xF", "    venue = m.byte(cal_seg, entry + 2) >> 4"),
    ("    if m.answer('1B55:40DF', 0) != 0:\n", "    if m.answer('1B55:40DF', 0) == 1:\n"),
    # 1A67
    ("range(1, 31)", "range(1, 32)"),
    ("    cursor = 1\n", "    cursor = 0\n"),
    ("(m.word(seg, off + 0x3B * cursor - 0x14) - 2) & 0xFFFF", "(m.word(seg, off + 0x3B * cursor - 0x14) - 1) & 0xFFFF"),
    ("            cursor = m.answer('232A:0E60', cursor)", "            m.answer('232A:0E60', cursor)"),
    ("        if m.byte(DS, 0xDE88) == 1:\n            return\n\n\ndef rule", "        if m.byte(DS, 0xDE88) != 0:\n            return\n\n\ndef rule"),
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
