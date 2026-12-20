"""T324 (F319): the club browser `0006:07A1` (with `060F`, `0540`, `0685`, `075D`, `0645`, `0149`): the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t324_check", ROOT / "runs/T324/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


class MutantTimeout(BaseException):         # not an Exception: the checker's own `except Exception` must not swallow it
    pass


def _timeout(signum, frame):
    raise MutantTimeout('a mutant ran too long')


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng, name) for name in check.NAMES for _ in range(40)] + [n[1:4] for n in check.NAMED] + check.boundary_cases()


SMALL = small_cases()


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    mod.__file__ = str(check.HERE / 'model.py')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing and the tables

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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0006_01.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0006_01.asm']


@pytest.mark.parametrize('site', check.CITED[::7] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


def test_the_named_claims_set_the_state_they_name():
    """Each named call writes whole data-segment addresses (the lesson of T280)."""
    for claim, routine, args, spec in check.NAMED:
        for key in spec['ds']:
            assert 0 <= key < 0x10000, claim
    assert check.build_state(check.call('BROWSER', (0,), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('TEAMS, TABLE, CAL, KEYS = 0xD7C2, 0xD7D2, 0xD7CA, 0xD7B6', 'TEAMS, TABLE, CAL, KEYS = 0xD7C2, 0xD7D2, 0xD7B6, 0xD7CA'),
    ('MANAGER_CLUB = 0xDCB9', 'MANAGER_CLUB = 0xDCBA'),
    ('CLUB_IDS = 0xD7D5', 'CLUB_IDS = 0xD7D6'),
    ('KEY = 0xDE88', 'KEY = 0xDE89'),
    ('BP = 0xFFE8', 'BP = 0xFFE6'),
    ('pivot = key_of(place((lo + hi & 0xFFFF) >> 1))', 'pivot = key_of(place(lo))'),
    ('pivot = key_of(place((lo + hi & 0xFFFF) >> 1))', 'pivot = key_of(place(hi))'),
    ('while key_of(place(i)) < pivot:', 'while key_of(place(i)) <= pivot:'),
    ('while key_of(place(j)) > pivot:', 'while key_of(place(j)) >= pivot:'),
    ('            if i <= j:\n                work[', '            if i < j:\n                work['),
    ('    i = 0x50\n', '    i = 0x51\n'),
    ('    i = 0x50\n', '    i = 0x4F\n'),
    ('            sort(i, 0xB0)\n            break', '            sort(0x50, 0xB0)\n            break'),
    ('            sort(i, 0xB0)\n            break', '            sort(i, 0xAF)\n            break'),
    ('        if i == 0xB0:\n            break', '        if i == 0xAF:\n            break'),
    ("        stub('1B55:1B8E', place(i))\n        if answer('1B55:1B8E') & 0xFF == 0:", "        stub('1B55:1B8E', place(i))\n        if answer('1B55:1B8E') == 0:"),
    ("        if answer('1B55:1B8E') & 0xFF == 0:", "        if answer('1B55:1B8E') & 0xFF != 0:"),
    ('    manager = game(4)\n', '    manager = game(3)\n'),
    ("    if mode == 4:\n        club = reg['cal']", "    if mode == 5:\n        club = reg['cal']"),
    ('3 * (game(0) + 1) - 0xB0', '3 * game(0) - 0xB0'),
    ('3 * (game(0) + 1) - 0xB0', '3 * (game(0) + 1) - 0xAE'),
    ('(club_of_manager * 0xAE & 0xFFFF)', '(club_of_manager * 0xAF & 0xFFFF)'),
    ('    if club == 0:\n        page = 0x11', '    if club == 0:\n        page = 0x10'),
    ('        lasts = [k + 1 for k in range(0xB0) if place(k + 1) == club]\n        if lasts:\n            last = max(lasts)', '        lasts = [k + 1 for k in range(0xB0) if place(k + 1) == club]\n        if lasts:\n            last = min(lasts)'),
    ('        lasts = [k + 1 for k in range(0xB0) if place(k + 1) == club]', '        lasts = [k + 1 for k in range(0xAF) if place(k + 1) == club]'),
    ('            page = (last - 1 >> 4 << 4) + 1\n            cursor = (last - 1) % 16 + 1', '            page = (last - 1 >> 4 << 4) + 1\n            cursor = (last - 1) % 16'),
    ('            page = (last - 1 >> 4 << 4) + 1', '            page = (last >> 4 << 4) + 1'),
    ('    if mode == 2:                                                         # 075D', '    if mode == 3:                                                         # 075D'),
    ('ds[0xE2] = 1 if game(0) < 0x10 else 0x11 if game(0) < 0x20 else 0x21 if game(0) < 0x30 else 0x31', 'ds[0xE2] = 1 if game(0) <= 0x10 else 0x11 if game(0) < 0x20 else 0x21 if game(0) < 0x30 else 0x31'),
    ('else 0x11 if game(0) < 0x20 else', 'else 0x11 if game(0) < 0x21 else'),
    ('else 0x21 if game(0) < 0x30 else 0x31', 'else 0x21 if game(0) < 0x31 else 0x31'),
    ('else 0x21 if game(0) < 0x30 else 0x31', 'else 0x21 if game(0) < 0x30 else 0x41'),
    ('flag2 = mode <= 1 or 4 <= mode <= 5', 'flag2 = mode <= 1 or 4 <= mode <= 6'),
    ('flag2 = mode <= 1 or 4 <= mode <= 5', 'flag2 = mode <= 1 or 3 <= mode <= 5'),
    ('flag2 = mode <= 1 or 4 <= mode <= 5', 'flag2 = mode == 0 or 4 <= mode <= 5'),
    ('flag4 = mode in (1, 4, 5)', 'flag4 = mode in (4, 5)'),
    ('flag4 = mode in (1, 4, 5)', 'flag4 = mode in (0, 1, 4, 5)'),
    ('        if ds[0x8606] == 0 and mode == 5:', '        if ds[0x8606] == 0 and mode >= 4:'),
    ('        if ds[0x8606] == 0 and mode == 5:', '        if ds[0x8606] != 0 and mode == 5:'),
    ('            if index < 0x51:', '            if index <= 0x51:'),
    ('            if index < 0x51:', '            if index < 0x50:'),
    ('            ah = index >> 8\n', '            ah = 0\n'),
    ('                ah = ans >> 8\n', '                ah = 0\n'),
    ('                flag5 = ans & 0xFF == 0', '                flag5 = ans & 0xFF != 0'),
    ('                flag5 = ans & 0xFF == 0', '                flag5 = ans == 0'),
    ("        stub('01EF:49EE', page)", "        stub('01EF:49EE', cursor)"),
    ('        index = (cursor + page - 1) & 0xFFFF', '        index = (cursor + page) & 0xFFFF'),
    ("        if mode == 2:\n            stub('0006:02CA', club)", "        if mode == 1:\n            stub('0006:02CA', club)"),
    ("        elif mode == 3:\n            stub('06E8:1E98', club)", "        elif mode == 4:\n            stub('06E8:1E98', club)"),
    ('ah << 8 | (1 if mode == 0 else 0)', 'ah << 8 | (1 if mode != 0 else 0)'),
    ('ah << 8 | (1 if mode == 0 else 0)', '(1 if mode == 0 else 0)'),
    ('        if mode == 0:                                                     # 0645', '        if mode <= 1:                                                     # 0645'),
    ("stub('232A:052F', DS_SEG, 0x7148, DS_SEG, BUFFER_PTR)", "stub('232A:052F', DS_SEG, 0x7149, DS_SEG, BUFFER_PTR)"),
    ("stub('232A:07C9', 0, manager)", "stub('232A:07C9', 0, club_of_manager)"),
    ("stub('232A:041B', 0x4F, SS_SEG, BP - 0x1BE - 6 - 0x100, 0x19, 0x4E, DS_SEG, BUFFER_PTR)", "stub('232A:041B', 0x4F, SS_SEG, BP - 0x1BE - 6 - 0x100, 0x19, 0x4F, DS_SEG, BUFFER_PTR)"),
    ("        elif flag5:\n            stub('232A:052F', DS_SEG, 0x63A8, DS_SEG, BUFFER_PTR)", "        elif flag2:\n            stub('232A:052F', DS_SEG, 0x63A8, DS_SEG, BUFFER_PTR)"),
    ("stub('232A:052F', DS_SEG, 0x63A8, DS_SEG, BUFFER_PTR)", "stub('232A:052F', DS_SEG, 0x63A9, DS_SEG, BUFFER_PTR)"),
    ("stub('232A:0203', (cursor + 4) & 0xFFFF, 2, 0x11)", "stub('232A:0203', (cursor + 3) & 0xFFFF, 2, 0x11)"),
    ("stub('232A:0203', (cursor + 4) & 0xFFFF, 2, 0x11)", "stub('232A:0203', (cursor + 4) & 0xFF, 2, 0x10)"),
    ("stub('26C9:0A12', u16(ds, BUFFER_PTR + 2), u16(ds, BUFFER_PTR), u16(ds, BUFFER2_PTR + 2), u16(ds, BUFFER2_PTR), SCREEN)", "stub('26C9:0A12', u16(ds, BUFFER2_PTR + 2), u16(ds, BUFFER2_PTR), u16(ds, BUFFER_PTR + 2), u16(ds, BUFFER_PTR), SCREEN)"),
    ("stub('26C9:0A12', u16(ds, BUFFER_PTR + 2), u16(ds, BUFFER_PTR),", "stub('26C9:0A12', u16(ds, BUFFER_PTR), u16(ds, BUFFER_PTR + 2),"),
    ('SCREEN = 0xDD5C, 0xDD58, 0xFA0', 'SCREEN = 0xDD5C, 0xDD58, 0xFA1'),
    ('        done = ds[KEY] == 1', '        done = ds[KEY] == 0xD'),
    ("answer('232A:099B', 1)", "answer('232A:099B', 0)"),
    ('        if act == 0xB:\n            if mode != 2:\n                cursor = 1', '        if act == 0xB:\n            if mode != 2:\n                cursor = 0'),
    ('            elif ds[0xE2] != 1:\n                ds[0xE2] = (ds[0xE2] - 0x10) & 0xFF', '            elif ds[0xE2] != 1:\n                ds[0xE2] = (ds[0xE2] - 0x11) & 0xFF'),
    ('            elif ds[0xE2] != 1:', '            elif ds[0xE2] != 0x11:'),
    ('            if mode != 2:\n                cursor = 0x10', '            if mode != 2:\n                cursor = 0x0F'),
    ('            elif ds[0xE2] != 0x31:\n                ds[0xE2] = (ds[0xE2] + 0x10) & 0xFF', '            elif ds[0xE2] != 0x31:\n                ds[0xE2] = (ds[0xE2] + 0x11) & 0xFF'),
    ('            elif ds[0xE2] != 0x31:', '            elif ds[0xE2] != 0x21:'),
    ('        elif act in (5, 6):', '        elif act in (5,):'),
    ('        elif act in (5, 6):', '        elif act in (5, 6, 0xE):'),
    ("            stub('232A:0EC4', SS_SEG, BP - 0xD, 0x10)", "            stub('232A:0EC4', SS_SEG, BP - 0xC, 0x10)"),
    ("            stub('232A:0EC4', SS_SEG, BP - 0xD, 0x10)\n            cursor = answer('232A:0EC4') & 0xFF", "            stub('232A:0EC4', SS_SEG, BP - 0xD, 0x10)\n            cursor = answer('232A:0EC4') & 0x7F"),
    ('        elif act == 7:\n            page = (page - 0x10) & 0xFFFF if page != 1 else ds[(flag4 + 2) & 0xFFFF]', '        elif act == 7:\n            page = (page - 0x10) & 0xFFFF if page != 1 else ds[(flag2 + 2) & 0xFFFF]'),
    ('(page - 0x10) & 0xFFFF if page != 1', '(page - 0x10) & 0xFFFF if page > 1'),
    ('(page - 0x10) & 0xFFFF if page != 1', '(page - 0x11) & 0xFFFF if page != 1'),
    ('            page = (page + 0x10) & 0xFFFF if ds[(flag4 + 2) & 0xFFFF] != page else 1', '            page = (page + 0x10) & 0xFFFF if ds[(flag4 + 2) & 0xFFFF] > page else 1'),
    ('            page = (page + 0x10) & 0xFFFF if ds[(flag4 + 2) & 0xFFFF] != page else 1', '            page = (page + 0x10) & 0xFFFF if ds[(flag4 + 2) & 0xFFFF] != page else 0'),
    ('            page = (page + 0x10) & 0xFFFF if ds[(flag4 + 2) & 0xFFFF] != page else 1', '            page = (page + 0x10) & 0xFFFF if ds[(flag4 + 3) & 0xFFFF] != page else 1'),
    ('        elif act == 9:\n            page = 1', '        elif act == 9:\n            page = 0x11'),
    ('        elif act == 0xA:\n            page = ds[(flag4 + 2) & 0xFFFF]', '        elif act == 0xA:\n            page = ds[(flag4 + 3) & 0xFFFF]'),
    ('                said = 1 if manager == 2 and ds[0xDCBA] == club else 0', '                said = 1 if manager == 1 and ds[0xDCBA] == club else 0'),
    ('                said = 1 if manager == 2 and ds[0xDCBA] == club else 0', '                said = 1 if manager == 2 or ds[0xDCBA] == club else 0'),
    ('                said = 1 if manager == 2 and ds[0xDCBA] == club else 0', '                said = 1 if manager == 2 and ds[0xDCBB] == club else 0'),
    ("stub('232A:0098', said, 0x0006, 0x012A)", "stub('232A:0098', said, 0x0006, 0x012B)"),
    ("                done = answer('232A:0098') & 0xFF == 0", "                done = answer('232A:0098') & 0xFF != 0"),
    ('                ds[(MANAGER_CLUB + manager) & 0xFFFF] = club & 0xFF', '                ds[(MANAGER_CLUB + manager) & 0xFFFF] = club & 0x7F'),
    ('            elif mode == 3:\n                done = True', '            elif mode == 3:\n                done = False'),
    ("            elif mode == 2:\n                stub('1B55:4119', club)", "            elif mode == 4:\n                stub('1B55:4119', club)"),
    ("                if answer('0006:01D0') & 0xFF:\n                    done = True", "                if answer('0006:01D0') & 0xFF == 0:\n                    done = True"),
    ("            elif flag5:\n                stub('0006:01D0', club)", "            elif flag2:\n                stub('0006:01D0', club)"),
    ('        elif act == 0xD:\n            if flag2:', '        elif act == 0xD:\n            if flag4:'),
    ("        elif act == 4:\n            stub('0006:0112')", "        elif act == 3:\n            stub('0006:0112')"),
    ('        elif act == 0x20:\n            if mode == 0:', '        elif act == 0x20:\n            if mode <= 1:'),
    ("stub('0AB9:AD43', u16(ds, TEAMS + 2), (u16(ds, TEAMS) + (club * 0x3E & 0xFFFF) - 0x3E) & 0xFFFF, 0)", "stub('0AB9:AD43', u16(ds, TEAMS + 2), (u16(ds, TEAMS) + (club * 0x3E & 0xFFFF)) & 0xFFFF, 0)"),
    ("stub('0AB9:AD43', u16(ds, TEAMS + 2), (u16(ds, TEAMS) + (club * 0x3E & 0xFFFF) - 0x3E) & 0xFFFF, 0)", "stub('0AB9:AD43', u16(ds, TEAMS + 2), (u16(ds, TEAMS) + (club * 0x3D & 0xFFFF) - 0x3D) & 0xFFFF, 0)"),
    ('        if done:\n            break', '        if done and mode != 5:\n            break'),
    ('        assert hi - lo\n', '        assert hi - lo - 1\n'),
    ('        work[(CLUB_IDS + i) & 0xFFFF], work[(CLUB_IDS + j) & 0xFFFF] = place(j), place(i)', '        ds[(CLUB_IDS + i) & 0xFFFF], ds[(CLUB_IDS + j) & 0xFFFF] = place(j), place(i)'),
    ('        if lo < j:\n            again(lo, j)', '        if lo <= j:\n            again(lo, j)'),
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
    signal.alarm(40)                        # a wrong reading of the quicksort's scans may never end: that too is a rule found wrong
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
    assert out.returncode == 1 and 'never overwritten' in out.stdout
