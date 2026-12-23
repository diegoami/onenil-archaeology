"""T560 (F555): six routines of the season screens read as machine code: `0006:0002` (the manager's name prompt), `14E2` (the viewer of a past season), `16B7`, `175A`, `17DC` (the history page) and `1B55:7A5D`
(the load of a game file by name): the listing, the rules against the routines' machine code, the instructions executed, the record."""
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
spec = importlib.util.spec_from_file_location("t560_check", ROOT / "runs/T560/check.py")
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
    assert check.listing_problems(pins={('0006', '9999'): ('seg_0006_01.asm', '0', 1)}, cited=[], callees=[]) == ['0006:9999 is not in seg_0006_01.asm']


@pytest.mark.parametrize('site', check.CITED[::25] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')], callees=[]) != []


def test_the_six_routines_are_pinned_whole():
    counts = {name: len(check.instructions(name)) for name in check.NAMES}
    assert counts == {'0002': 110, '14E2': 182, '16B7': 60, '175A': 45, '17DC': 241, '7A5D': 85} and len(check.CITED) == 723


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


def texts(calls, name):
    return [c[2][1:] for c in calls if c[0] == name]


def test_the_name_prompt_takes_the_initial_from_byte_1_and_drops_one_blank():
    case = check.case_0002(random.Random(1), 5, 0x17, 4, b'', b'\x0aC Anderson', 0, b'Dalglish', 0x4B)
    g = got(case)
    assert g['calls'][0][1:] == (bytes([10]) + b'K Dalglish', 12, 4, 16, 23)
    offs = case[2]['offsets']
    entry = dict(g['diff']['pool'])
    assert dict(g['diff']['ini']) == {(offs['ini'] + 5) & 0xFFFF: ord('C')}
    assert bytes(entry.get((offs['pool'] + 55 + 1 + i) & 0xFFFF, b) for i, b in enumerate(b'Dalglish')) == b'Anderson'


def test_the_row_0_asks_no_editor_and_a_row_of_0x100_does():
    assert got(check.case_0002(random.Random(4), 7, 0, source=b'A B'))['calls'] == []
    assert got(check.case_0002(random.Random(5), 7, 0x100))['calls'][0][0] == '232A:0C5C'


def test_a_missing_file_saves_and_loads_nothing():
    g = got(check.case_14e2(random.Random(6), b'SAVE1.95', 0, [], None, 1, 5))
    assert [c[0] for c in g['calls']] == ['232A:1250', '24BC:0702'] and g['diff'] == {}


def test_the_viewer_sets_its_flag_for_the_menu_and_loads_the_current_game_last():
    g = got(check.case_14e2(random.Random(7), b'SAVE1.95', 1, [], None, 1, 5, cursor=1))
    loads = [c for c in g['calls'] if c[0] == '1B55:7A5D']
    assert [c[2] for c in loads] == [c[2] for c in loads[:1]] + [1] and loads[0][1] == bytes([8]) + b'SAVE1.95'
    assert [c[-1] for c in g['calls'] if c[0] == '232A:0F8B'] == [1] and dict(g['diff']['ds'])[0x8606] == 0


def test_the_rows_of_the_viewers_menu():
    g = got(check.case_14e2(random.Random(8), b'SAVE1.95', 1, [(k, 2) for k in (1, 2, 3, 4, 5, 6)] + [(0, 0xD), (7, 2)], [1, 1], 1, 5, cursor=1))
    order = [(c[0], c[1:]) for c in g['calls'] if c[0] in ('01EF:4743', '01EF:48DB', '0006:07A1', '01EF:1D7A', '0006:0F7B', '1B55:3108')]
    assert order == [('01EF:4743', (1,)), ('01EF:48DB', ()), ('0006:07A1', (2,)), ('01EF:1D7A', ()), ('0006:0F7B', ()), ('0006:07A1', (5,)), ('1B55:3108', ())]
    assert sum(c[0] == '232A:0F8B' for c in g['calls']) == 8


def test_the_page_writes_the_years_the_cups_and_the_leagues():
    g = got(check.case_17dc(random.Random(18), 1, human=1, year=2000, own_club=0))
    assert g['calls'][0][2] == bytes([7]) + b'1997/98'
    assert sum(c[0] == '1B55:0EE3' for c in g['calls']) == 10 + 15
    assert [c[3] for c in g['calls'] if c[0] == '232A:041B'][1:] == [17, 18, 19, 20, 21]


def test_the_round_of_the_final_is_winners_for_the_winner_only():
    for seed, same, want in ((12, True, b'WINNERS'), (13, False, b'Runners-up')):
        case = check.case_16b7(random.Random(seed), 6, 3, 1, True, same=same, human=1, strings=False)
        ss = dict(got(case)['diff']['ss'])
        assert bytes(ss.get(check.RESULT_AT + 1 + i, 0) for i in range(len(want))) == want


def test_a_failed_load_is_tried_while_the_retry_answers_yes():
    g = got(check.case_7a5d(random.Random(20), b'SAVE1.95', b'C:\\', b'x', [(0, {}), (0, {}), (1, {})], [1, 1], False))
    assert [c[0] for c in g['calls']] == ['1B55:0C3A', '232A:1194', '1B55:0C3A', '232A:1194', '1B55:0C3A']
    assert g['calls'][0][3:] == (bytes([11]) + b'C:\\SAVE1.95', bytes([8]) + b'SAVE1.95')
    given_up = got(check.case_7a5d(random.Random(21), b'SAVE1.95', b'C:\\', b'x', [(0, {})], [0], False))
    assert [c[0] for c in given_up['calls']] == ['1B55:0C3A', '232A:1194']


def test_the_load_leaves_the_name_part_and_the_path_as_they_were():
    g = got(check.case_7a5d(random.Random(19), b'SAVE1.95', b'C:\\', b'C:\\SAVE1.1-0', [(1, {})], [], False))
    assert g['diff'] == {}


MUTANTS = [     # (a piece of the model, a wrong reading of it)
    # 0002
    ("    if row == 0:\n", "    if row & 0xFF == 0:\n"),
    ("    m.put(ini_seg, ini_off + manager, buf[1])", "    m.put(ini_seg, ini_off + manager, default[0])"),
    ("    rest = bytes(buf[1:1 + buf[0]])[1 + (buf[2] == 0x20):]", "    rest = bytes(buf[1:1 + buf[0]])[2:]"),
    ("    m.put(pool_seg, entry + 1, upcase(m.byte(pool_seg, entry + 1)))\n", ""),
    ("    m.assign(pool_seg, entry, rest, 10)", "    m.assign(pool_seg, entry, rest, 12)"),
    ("    if nation & 0xFF != 0:", "    if nation != 0:"),
    ("        t = t[:12]\n", "        t = t[:13]\n"),
    ("    return c - 0x20 if 0x61 <= c <= 0x7A else c", "    return c - 0x20 if 0x61 <= c < 0x7A else c"),
    # 14E2
    ("        return\n    m.call('1B55:0DE2')", "    m.call('1B55:0DE2')"),
    ("    m.call('1B55:0DE2')\n    human", "    human"),
    ("    m.put(*byte4(m), human)\n", ""),
    ("    m.put(DS, 0x8606, 1)\n", ""),
    ("        if club == 0:\n            m.call('0006:144B')", "        if club != 0:\n            m.call('0006:144B')"),
    ("        elif key == 0xD:\n            m.call('1B55:3108')", "        elif key == 0xE:\n            m.call('1B55:3108')"),
    ("                m.call('0006:07A1', 2)", "                m.call('0006:07A1', 5)"),
    ("            elif row == 7:\n                leave = True\n", ""),
    ("    m.put(DS, 0xDE8A, 0)\n", ""),
    ("    load_by_name(m, m.text(DS, 0xD731))\n", "    load_by_name(m, name)\n"),
    ("    m.put(DS, 0x8606, 0)", "    m.put(DS, 0x8606, 1)"),
    # 16B7
    ("    if 3 <= k <= 4:\n        index = value + 2", "    if 3 <= k <= 6:\n        index = value + 2"),
    ("    elif k == 6:\n        index = m.byte(DS, value + 0xC7)", "    elif k == 7:\n        index = m.byte(DS, value + 0xC7)"),
    ("        if m.byte(seg, rec + 2 * signed8(k) - 5) == m.byte(seg, rec + 9 * human + 0x22):", "        if m.byte(seg, rec + 2 * signed8(k) - 6) == m.byte(seg, rec + 9 * human + 0x22):"),
    ("            index = 10\n", "            index = 9\n"),
    ("    return m.text(DS, 0x24 + 14 * index)[:15]", "    return m.text(DS, 0x24 + 14 * index)[:13]"),
    # 175A
    ("    m.colour_word(0xF if m.byte(seg, rec + 9 * human + 0x22) == club else colour)", "    m.colour_word(colour)"),
    ("    m.write(m.text(names_seg, names_off + 16 * club - 16), row, column)", "    m.write(m.text(names_seg, names_off + 16 * club), row, column)"),
    # 17DC
    ("    year = str((last - 3) & 0xFFFF) + '/' + '%02d' % (((last - 2) & 0xFFFF) % 100)", "    year = str((last - 3) & 0xFFFF) + '/' + '%d' % (((last - 2) & 0xFFFF) % 100)"),
    ("    for kind in (3, 4, 6, 7, 8):\n", "    for kind in (3, 4, 5, 6, 7, 8):\n"),
    ("m.byte(seg, rec + 2 * kind + j - 6), m.byte(seg, rec + 2 * kind + j + 6)", "m.byte(seg, rec + 2 * kind + 1 - j - 6), m.byte(seg, rec + 2 * kind + 1 - j + 6)"),
    ("        for place in (1, 2, 3):", "        for place in (1, 2):"),
    ("    if m.byte(seg, own + 2) == 0:\n        return\n", ""),
    ("    level = signed8(m.byte(seg, own))", "    level = m.byte(seg, own)"),
    ("m.byte(seg, own) + 0x11, 0x4C)", "m.byte(seg, own) + 0x10, 0x4C)"),
    ("        if value != 0 and kind != 5:", "        if value != 0:"),
    # 7A5D
    ("    name = m.text(seg, off)[:12]\n    directory_and_name", "    name = m.text(seg, off)[:13]\n    directory_and_name"),
    ("    directory_and_name = m.text(DS, 0xD73E)[:0x50]", "    directory_and_name = m.text(DS, 0xD73E)"),
    ("    m.put_bytes(DS, 0xD6EC, paths)\n", ""),
    ("    m.assign(DS, 0xD73E, m.text(DS, 0xD6EC) + m.text(DS, 0xD731), 0x50)", "    m.assign(DS, 0xD73E, m.text(DS, 0xD6EC) + m.text(DS, 0xD731), 0x4F)"),
    ("            if ok == 0:\n", "            if ok != 1:\n"),
    ("                loading = m.answer('232A:1194', 0) != 0", "                loading = False"),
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
