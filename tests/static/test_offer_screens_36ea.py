"""T556 (F551): the offer for a human club's player `06E8:36EA`, the season end's contract question `30CB`, the club's history screen `1E98`, the funds and debt test `1B55:3673` and `36B5` and the fixtures screen
`42D7` read as machine code: the listing, the rules against the routines' machine code, the instructions executed, the record."""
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
spec = importlib.util.spec_from_file_location("t556_check", ROOT / "runs/T556/check.py")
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
    assert check.listing_problems(pins={('06E8', '9999'): ('seg_06E8_06.asm', '0', 1)}, cited=[], callees=[]) == ['06E8:9999 is not in seg_06E8_06.asm']


@pytest.mark.parametrize('site', check.CITED[::40] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')], callees=[]) != []


def test_the_six_routines_are_pinned_whole():
    counts = {name: len(check.instructions(name)) for name in check.NAMES}
    assert counts == {'36EA': 296, '30CB': 35, '1E98': 372, '3673': 19, '36B5': 42, '42D7': 205} and len(check.CITED) == 969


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


def calls_of(case, stub):
    return [c for c in got(case)['calls'] if c[0] == stub]


def sold(case):
    """The offer was posted: the player's byte +6 := +7 and the log's fee written (the sale's only writes to the log besides the shift)."""
    return 'log' in got(case)['diff']


def offer_case(seed, **kw):
    return check.case_36ea(random.Random(seed), **kw)


def test_the_exits_of_the_offer():
    assert sold(offer_case(1, has=2, keys=[0x59]))
    assert sold(offer_case(1, has=2, keys=[0x79]))
    assert not sold(offer_case(1, has=2, keys=[0x4E], balance=0))
    assert sold(offer_case(1, has=2, keys=[0x4E], balance=-100000000))
    assert not sold(offer_case(1, has=2, keys=[1], balance=0))
    assert sold(offer_case(1, has=0, keys=[2]))
    assert sold(offer_case(1, has=0, keys=[0x4E]))
    assert sold(offer_case(1, has=0, keys=[1]))


def test_return_does_not_answer_a_contract_offer():
    case = offer_case(5, has=2, keys=[2, 2, 0x4E], balance=0)
    assert len(calls_of(case, '232A:099B')) == 3 and not sold(case)


def test_a_refused_offer_changes_no_player_club_or_account():
    diff = got(offer_case(5, has=2, keys=[0x4E], balance=0))['diff']
    assert not {'p8', 'p15', 'clubs', 'game', 'fin', 'log', 'rec'} & set(diff)


def test_the_message_of_the_overrule_needs_the_debt():
    assert len(calls_of(offer_case(5, has=2, keys=[0x4E], balance=-100000000), '24BC:0702')) == 1
    assert not calls_of(offer_case(5, has=2, keys=[0x4E], balance=0), '24BC:0702')


def test_the_goalkeeper_leaves_no_draw():
    assert not calls_of(offer_case(14, has=2, keys=[0x59], keeper=0), '24BC:0D3F')
    assert len(calls_of(offer_case(14, has=2, keys=[0x59], keeper=1), '24BC:0D3F')) == 1


def test_the_history_screen_restores_the_records():
    case = check.case_1e98(random.Random(2), club=5, human=1, lines=(1, 1, 1), squad=20)
    assert 'rec' not in got(case)['diff']


MUTANTS = [     # (a piece of the model, a wrong reading of it)
    # 3673, 36B5, 364E
    ("m.long(seg, base + 0x52) - m.long(seg, base + 0x32)", "m.long(seg, base + 0x52) + m.long(seg, base + 0x32)"),
    ("m.long(seg, base + 0x2A)) & MASK", "m.long(seg, base + 0x2E)) & MASK"),
    ("if signed32(balance) >= 0:", "if balance == 0:"),
    ("return 1 if signed32(-balance) > limit else 0", "return 1 if signed32(-balance) >= limit else 0"),
    ("limit = total // 2 * 10000 * 2", "limit = total // 2 * 10000"),
    ("    if total >= 0x8000:", "    if total > 0x8000:"),
    ("        return 0 if balance == 0x80000000 else 1\n", "        return 1\n"),
    ("    if club == 0:\n        return 0\n    balance", "    if club == 1:\n        return 0\n    balance"),
    # 36EA
    ("manager = 1 if m.byte(p8_seg, p8) == m.byte(DS, 0xDCBA) else 2", "manager = 1 if m.byte(p8_seg, p8) != m.byte(DS, 0xDCBA) else 2"),
    ("    sell = not has_contract\n", "    sell = False\n"),
    ("        if m.byte(p15_seg, p15_off + 15 * pid + 0xD) == 0:\n            value = quotient(signed32(value * 4), 3)", "        if m.byte(p15_seg, p15_off + 15 * pid + 0xD) == 1:\n            value = quotient(signed32(value * 4), 3)"),
    ("return quotient(signed32(value * m.byte(DS, 0x379 + drawn)), 10) & MASK", "return quotient(signed32(value * m.byte(DS, 0x378 + drawn)), 10) & MASK"),
    ("    m.put(p8_seg, p8 + 4, code)\n", ""),
    ("        toggle = key == 0x0D\n", "        toggle = key == 0x20\n"),
    ("        ends = not toggle and (not has_contract or", "        ends = not toggle and (not has_contract and"),
    ("            sell = True\n", "            sell = False\n"),
    ("elif key in (0x4E, 1) and has_contract:", "elif key == 0x4E and has_contract:"),
    ("            sell = overruled == 1\n", "            sell = True\n"),
    ("    return key - 0x20 if 0x61 <= key <= 0x7A else key", "    return key"),
    ("            m.paint('232A:041B', 0xB, pascal_text(' PAY '), 7, 0x42)\n", "            m.paint('232A:041B', 0xB, pascal_text(' PAY '), 6, 0x42)\n"),
    ("    m.copy(saved, screen, 0xFA0)\n", ""),
    # the sale
    ("    record_player(m, pid, m.byte(p8_seg, p8_off + 8 * pid), (manager, m.local(frame, 6)))\n", "    record_player(m, pid, m.byte(p8_seg, p8_off + 8 * pid), None)\n"),
    ("    seller = m.local(frame, 8)\n", "    seller = m.local(frame, 6)\n"),
    ("        second = game_off + 0x28 * manager + 0x30\n", "        second = game_off + 0x28 * manager + 0x32\n"),
    ("    m.put(clubs_seg, record + 0x32, m.byte(clubs_seg, record + 0x32) - 1)\n", ""),
    ("    account = fin_off + 0x5E * manager - 0x34\n", "    account = fin_off + 0x5E * manager - 0x30\n"),
    ("    m.put_long(log_seg, log_off + 0x233A * manager - 0x2321, amount)\n", ""),
    ("    m.put(p8_seg, p8_off + 8 * pid + 6, m.byte(p8_seg, p8_off + 8 * pid + 7))\n", ""),
    ("    m.copy((log_seg, block), (log_seg, block + 0x12), 0x2316)\n", "    m.copy((log_seg, block), (log_seg, block + 0x12), 0x2304)\n"),
    ("    m.put(log_seg, at + 3, m.byte(DS, 0xDCB9 + manager) == club)\n", "    m.put(log_seg, at + 3, 0)\n"),
    ("    m.put_word(log_seg, at + 0xF, m.byte(game_seg, game_off + 1))\n", "    m.put_word(log_seg, at + 0xF, m.byte(game_seg, game_off))\n"),
    ("    if m.byte(p8_seg, p8_off + 8 * pid + 7) == 0:\n        return\n", ""),
    ("    if m.byte(p15_seg, p15 + 5) > m.word(rec_seg, rec + 0x1E):", "    if m.byte(p15_seg, p15 + 5) >= m.word(rec_seg, rec + 0x1E):"),
    ("    if m.word(p15_seg, p15) > m.word(rec_seg, rec + 0x2A):", "    if m.word(p15_seg, p15) >= m.word(rec_seg, rec + 0x2A):"),
    ("    m.put_long(p15_seg, p15_off + 15 * pid, 0)\n", ""),
    ("    m.put(clubs_seg, record + 0x32, m.byte(clubs_seg, record + 0x32) + 1)\n", ""),
    ("    if count == 1:\n", "    if count != 0:\n"),
    ("    if m.local(frame, 2) >= 14:\n", "    if m.local(frame, 2) >= 15:\n"),
    ("        if m.answer('24BC:0D3F', 0) == 0:\n", "        if m.answer('24BC:0D3F', 0) != 0:\n"),
    ("    for i in range(m.byte(clubs_seg, record + 0x32), 0, -1):", "    for i in range(1, m.byte(clubs_seg, record + 0x32) + 1):"),
    ("            m.put(p15_seg, p15_off + 15 * other + 0xD, 2)\n", "            m.put(p15_seg, p15_off + 15 * other + 0xD, 1)\n"),
    # 30CB
    ("    if m.answer('06E8:3082', 0) == 0:\n", "    if m.answer('06E8:3082', 0) != 1:\n"),
    ("        m.put(clubs_seg, count, m.byte(clubs_seg, count) - 1)\n", ""),
    ("        m.put(p15_seg, p15_off + 15 * pid + 0xD, 2)\n", "        m.put(p15_seg, p15_off + 15 * pid + 0xD, 1)\n"),
    # 1E98
    ("    for i in range(5):\n", "    for i in range(4):\n"),
    ("    if m.byte(seg, off) == 0:\n        return\n    m.badge", "    m.badge"),
    ("    venue = signed8(m.byte(seg, off + 1))", "    venue = m.byte(seg, off + 1)"),
    ("    if m.word(seg, off + 2) == 0:\n", "    if m.byte(seg, off + 2) == 0:\n"),
    ("    if club in (m.byte(DS, 0xDCBA), m.byte(DS, 0xDCBB)):", "    if club == m.byte(DS, 0xDCBA):"),
    ("        manager = 1 if m.byte(DS, 0xDCBA) == club else 2\n", "        manager = 1\n"),
    ("    for at, b in zip(saved, kept):\n        m.put(rec_seg, at, b)\n", ""),
    # 42D7
    ("    if ((week + 1) & 0xFFFF) > 0x3A:\n", "    if week >= 0x3A:\n"),
    ("    if m.word(DS, 0xD686) == 0:\n        return\n", ""),
    ("        for index in range(top, top + 0x10):", "        for index in range(top, top + 0xF):"),
    ("            if m.byte(clubs_seg, clubs_off + 0x3E * club - 4) != 0:", "            if m.byte(clubs_seg, clubs_off + 0x3E * club - 3) != 0:"),
    ("        if m.byte(DS, 0xDE88) == 2:\n", "        if m.byte(DS, 0xDE88) == 5:\n"),
    ("        if m.byte(DS, 0xDE88) == 1:\n            return\n\n\ndef rule", "        if m.byte(DS, 0xDE88) != 2:\n            return\n\n\ndef rule"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    signal.signal(signal.SIGALRM, _timeout)
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (mutant_cap(old_limit), old_limit[1]))      # a looping mutant fails with MemoryError, not an OOM kill
    signal.alarm(60)                        # a wrong reading may loop for ever (and grow the list of calls): that too is a rule found wrong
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
