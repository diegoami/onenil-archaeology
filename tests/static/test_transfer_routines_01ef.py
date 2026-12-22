"""T552 (F547): six transfer routines of the segment `01EF` read as machine code: `07CC` (the club's answer to a bid), `0DB2` (the scout's result page), `1569` (the scout's conditions screen), `2DDA` (the sack),
`2E1C` (the hire) and `2E68` (the pool draw): the listing, the rules against the routines' machine code, the instructions executed, the record."""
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
spec = importlib.util.spec_from_file_location("t552_check", ROOT / "runs/T552/check.py")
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


def test_the_six_routines_are_pinned_whole():
    counts = {name: len(check.instructions(name)) for name in check.NAMES}
    assert counts == {'07CC': 282, '0DB2': 76, '1569': 408, '2DDA': 23, '2E1C': 26, '2E68': 54} and len(check.CITED) == 869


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


def changed(case):
    return got(case)['diff']


def test_a_refused_contract_still_sets_the_bid_screens_done_flag():
    """`0899`: the byte at the parent's bp - 9 is written whatever the contract screen answered."""
    case = check.case_07cc(random.Random(3), 2, bid=10, price=5, contract=0, same=False)
    g = got(case)
    assert g['value'][0] == 0 and dict(g['diff']['ss'])[check.FRAME - 9] == 1
    refused_by_the_club = check.case_07cc(random.Random(2), 1, bid=4, price=5, same=False)
    assert (check.FRAME - 9) not in dict(changed(refused_by_the_club).get('ss', []))


def test_a_human_seller_who_does_not_list_the_player_loses_a_word_of_the_buyers_list():
    rng = random.Random(8)
    case = check.case_07cc(rng, 1, ask=1, contract=1, mine=[1], theirs=[], where='second', same=True, other=2)
    name, args, spec = case
    offs = spec['offsets']
    own = (offs['game'] + 0x28 + 0x30) & 0xFFFF
    zeroed = [at for at, v in changed(case)['game'] if v == 0 and own <= at < own + 40]
    assert zeroed, changed(case)


def test_the_bid_equal_to_the_price_is_accepted_and_one_below_is_not():
    for bid, price, calls in ((370000, 370000, True), (369999, 370000, False), (-1, 0, False), (0, -1, True)):
        case = check.case_07cc(random.Random(5), 1, bid=bid, price=price, contract=1, same=False)
        assert any(c[0] == '0AB9:C0A3' for c in got(case)['calls']) == calls, (bid, price)


def test_a_purchase_that_leaves_the_list_empty_prints_no_message():
    case = check.case_1569(random.Random(25), keys=[2, 2, 2, 1, 1], moves=[], finds=[(1, None), (0, None)], bids=[5], club=5, scout=1, flags=0, human=1)
    calls = got(case)['calls']
    assert sum(c[0] == '01EF:13BD' for c in calls) == 2 and sum(c[0] == '01EF:0D49' for c in calls) == 1 and not any(c[0] == '24BC:0702' for c in calls)


MUTANTS = [     # (a piece of the model, a wrong reading of it)
    # 07CC
    ("    if m.byte(players_seg, player) == m.byte(DS, 0xDCB9 + other):\n", "    if m.byte(players_seg, player) != m.byte(DS, 0xDCB9 + other):\n"),
    ("    return a ^ 0x80000000 >= b ^ 0x80000000\n", "    return a >= b\n"),
    ("    return a ^ 0x80000000 >= b ^ 0x80000000\n", "    return a ^ 0x80000000 > b ^ 0x80000000\n"),
    ("        m.put(SS, frame - 9, 1)", "        m.put(SS, frame - 9, accepted)"),
    ("        other = 0\n    if accepted == 0:", "    if accepted == 0:"),
    ("        m.screen(0x171E)\n", "        pass\n"),
    ("        m.put(DS, 0xDE88, 0)\n", ""),
    ("m.call('1B55:6447', pid, club, 1, human, club)", "m.call('1B55:6447', pid, club, 0, human, club)"),
    ("    bought = fin_off + 0x5E * human - 0x2C\n", "    bought = fin_off + 0x5E * human - 0x34\n"),
    ("        sold = fin_off + 0x5E * other - 0x34\n", "        sold = fin_off + 0x5E * other - 0x2C\n"),
    ("    m.put_long(log_seg, log_off + 0x233A * human - 0x2321, bid)\n", ""),
    ("    if slot != 0:\n        arrive(", "    if slot == 0:\n        arrive("),
    ("        arrive(m, pid, mine, find_slot(m, game_seg, own, 0), game_seg, own)", "        pass"),
    ("    m.put(clubs_seg, count, m.byte(clubs_seg, count) + 1)", "    m.put(clubs_seg, count, m.byte(clubs_seg, count))"),
    ("    m.put_long(values_seg, values_off + 0xF * pid, 0)", "    m.put_word(values_seg, values_off + 0xF * pid, 0)"),
    ("    if other == 0:\n        m.call('06E8:2DC6', pid, club)", "    if other != 0:\n        m.call('06E8:2DC6', pid, club)"),
    ("        m.put_word(game_seg, own + 2 * find_slot(m, game_seg, own, pid) - 2, 0)", "        m.put_word(game_seg, own + 2 * find_slot(m, game_seg, own, pid), 0)"),
    ("    m.put(clubs_seg, theirs + 0x32, m.byte(clubs_seg, theirs + 0x32) - 1)", "    m.put(clubs_seg, theirs + 0x32, m.byte(clubs_seg, theirs + 0x32))"),
    # 0DB2
    ("    last = (top + row - 1) & 0xFFFF\n", "    last = (top + row) & 0xFFFF\n"),
    ("        m.call('0AB9:95B3', 0)\n", "        m.call('0AB9:95B3', 1)\n"),
    ("    if kind == 2:\n", "    if kind != 2:\n"),
    ("    m.put(done_seg, done_off, m.byte(DS, 0xDE88) == 1)", "    m.put(done_seg, done_off, m.byte(DS, 0xDE88) == 2)"),
    ("        m.put(DS, 0x9A2A, m.byte(DS, 0x9A2A) == 0)", "        m.put(DS, 0x9A2A, m.byte(DS, 0x9A2A) ^ 1)"),
    # 1569
    ("    if club == 0:\n        return\n", ""),
    ("m.word(clubs_seg, club_at(clubs_off, club) + 0x2E) == 0", "m.byte(clubs_seg, club_at(clubs_off, club) + 0x2E) == 0"),
    ("        m.put(game_seg, rec + 0x1C, 0)\n", ""),
    ("        m.put(DS, 0x1E3, 0x1D)\n", ""),
    ("            elif key == 1:\n                return\n", "            elif key == 1:\n                break\n"),
    ("    if 0x1E <= cursor <= 0x25:\n", "    if 0x1D <= cursor <= 0x25:\n"),
    ("        if m.byte(rec_seg, rec + cursor - cursor % 2 - 1) == 0:\n", "        if m.byte(rec_seg, rec + cursor - 1) == 0:\n"),
    ("m.byte(DS, 0xA338 + 1 - cursor % 2)", "m.byte(DS, 0xA338 + cursor % 2)"),
    ("    m.put(rec_seg, rec + cursor - 1, m.byte(rec_seg, rec + cursor - 1) == 0)", "    m.put(rec_seg, rec + cursor - 1, m.byte(rec_seg, rec + cursor - 1) ^ 1)"),
    ("    v = signed8(value)\n", "    v = value\n"),
    ("    for i in range(1, 7):\n", "    for i in range(1, 6):\n"),
    ("        walk(m, frame)\n        if m.message", "        if m.message"),
    ("    m.put_word(SS, frame - 6, 1)\n", ""),
    ("            if m.byte(players_seg, players_off + 8 * pid) == m.byte(DS, 0xDCB9 + m.byte(game_seg, game_off + 4)):", "            if club is not None:"),
    ("        elif count != 0:\n", "        else:\n"),
    ("        if m.byte(SS, frame - 0xB) != 0:\n            return\n", "        return\n"),
    # staff
    ("    if entry == 0:\n        return\n", ""),
    ("    m.put(seg, rec + 1, m.byte(seg, rec))\n    m.put(seg, rec, 0)", "    m.put(seg, rec, 0)"),
    ("    if m.byte(seg, rec) != 0:\n", "    if True:\n"),
    ("off + 0x3E * club - 0x16 + 2 * signed8(kind)", "off + 0x3E * (club & 0xFF) - 0x16 + 2 * signed8(kind)"),
    ("off + 0x3E * club - 0x16 + 2 * signed8(kind)", "off + 0x3E * club - 0x16 + 2 * kind"),
    ("    entry = (base + drawn - 1) & 0xFFFF\n", "    entry = (base + drawn) & 0xFFFF\n"),
    ("entry != m.word(game_seg, game_off + 5) and ", ""),
    ("        if (base + 0xC7) & 0xFFFF < entry:\n", "        if (base + 0xC8) & 0xFFFF < entry:\n"),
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
