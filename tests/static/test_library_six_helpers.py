"""T540 (F535): six helper routines of the library segment `24BC` read as machine code: `034B` (the attribute painter), `0568` and `0598` (save and restore the 25th screen row), `0702` (the message with a key wait),
`0C58` (the keypress test) and `1054` (close the current file): the listing, the rule against the routines' machine code, the instructions executed, the record."""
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
spec = importlib.util.spec_from_file_location("t540_check", ROOT / "runs/T540/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


class MutantTimeout(BaseException):         # not an Exception: the checker's own `except Exception` must not swallow it
    pass


def _timeout(signum, frame):
    raise MutantTimeout('a mutant ran too long')


def small_cases():
    rng = random.Random(77)
    return [check.CASES[name](rng) for name in check.NAMES for _ in range(30)] + [n[1:4] for n in check.NAMED] + check.boundary_cases()[::3]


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
    assert check.listing_problems(pins={('24BC', '9999'): ('seg_24BC_04.asm', '0', 1)}, cited=[], prefix=[], callees=[]) == ['24BC:9999 is not in seg_24BC_04.asm']


@pytest.mark.parametrize('site', check.CITED[::7] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')], prefix=[], callees=[]) != []


def test_the_six_routines_are_pinned_whole():
    counts = {name: len(check.instructions(name)) for name in check.NAMES}
    assert counts == {'034B': 16, '0568': 21, '0598': 21, '0702': 55, '0C58': 17, '1054': 13} and len(check.CITED) == 143


def test_the_stubs_pop_what_the_callees_pop():
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=check.CALLEES) == []
    wrong = [(n, seg, via, at, 'retf 2', own, extra) for n, seg, via, at, text, own, extra in check.CALLEES[:1]]
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=wrong) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_named_calls():
    assert check.named_problems() == []


def test_the_random_and_boundary_calls():
    assert check.comparison_problems() == []


def test_every_instruction_is_executed():
    check.comparison_problems()
    assert check.coverage_problems() == []


def test_the_painter_paints_every_second_byte_and_leaves_the_characters():
    got = check.machine(*check.call('034B', (0x5000, 0x10, 0x70, 2), buf={k: 0x11 for k in range(0x10, 0x16)}))
    assert got['diff']['buf'] == [(0x11, 0x70), (0x13, 0x70)]


def test_the_prompt_is_whole_up_to_66_characters_and_gone_from_77():
    """The strings handed to `0637` (which shows their first 0x50 characters)."""
    for n, shown in ((0, 11), (66, 11), (67, 10), (76, 1), (77, 0), (80, 0)):
        got = check.machine(*check.call('0702', (0x5000, 0x100), buf={0x100: n, **{0x101 + k: 0x61 for k in range(n)}},
                                        script={k: [0] for k in ('24BC:0568', '24BC:0637', '24BC:0C17', '24BC:0598')}))
        visible = next(c[1] for c in got['calls'] if c[0] == '24BC:0637')[1:][:0x50]
        start = n + 3 if n else 0
        assert visible[start:] == b'hit any key'[:shown], n


def test_the_row_save_leaves_the_direction_flag_set_when_the_screen_is_below_the_save_area():
    rng = random.Random(3)
    assert check.machine(*check.row_case(rng, '0568', 1, 0x19, 0x781, 0x0F00))['value'][-1] == 1
    assert check.machine(*check.row_case(rng, '0598', 1, 0x19, 0x781, 0x0F00))['value'][-1] == 0


MUTANTS = [     # (a piece of the model, a wrong reading of it)
    # 034B
    ("        if n != 0:\n", "        if n > 1:\n"),
    ("                target[(off + 1 + 2 * k) & 0xFFFF] = attribute & 0xFF", "                target[(off + 2 * k) & 0xFFFF] = attribute & 0xFF"),
    ("                target[(off + 1 + 2 * k) & 0xFFFF] = attribute & 0xFF", "                target[(off + 1 + k) & 0xFFFF] = attribute & 0xFF"),
    ("            reg['AX'] = reg['AX'] & 0xFF00 | attribute & 0xFF", "            reg['AX'] = attribute & 0xFF"),
    ("            reg['CX'] = 0\n            reg['ES'] = seg", "            reg['ES'] = seg"),
    ("            reg['DI'] = (off + 2 * n) & 0xFFFF", "            reg['DI'] = (off + 1 + 2 * n) & 0xFFFF"),
    ("            reg['DF'] = 0\n    elif", "    elif"),
    # 0568, 0598
    ("        if ds[0xA336] != 0 and word(ds, 0xF872) == 0x19:", "        if word(ds, 0xF872) == 0x19:"),
    ("        if ds[0xA336] != 0 and word(ds, 0xF872) == 0x19:", "        if ds[0xA336] != 0:"),
    ("        if ds[0xA336] != 0 and word(ds, 0xF872) == 0x19:", "        if ds[0xA336] == 1 and word(ds, 0xF872) == 0x19:"),
    ("        if ds[0xA336] != 0 and word(ds, 0xF872) == 0x19:", "        if ds[0xA336] != 0 and ds[0xF872] == 0x19:"),
    ("word(ds, 0xDE82) * 2 - 2) & 0xFFFF", "word(ds, 0xDE82) * 2) & 0xFFFF"),
    ("            screen_seg = word(ds, 0xDE20)", "            screen_seg = DS_SEG"),
    ("            if name == '0568':\n", "            if name == '0598':\n"),
    ("            forward = source_off > dest_off ", "            forward = True "),
    ("            forward = source_off > dest_off ", "            forward = source_off >= dest_off "),
    ("            step = ROW_BYTES if forward else -2", "            step = ROW_BYTES if forward else 0"),
    ("            reg.update(AX=ROW_BYTES, BX=2,", "            reg.update(AX=(word(ds, 0xDE82) * 2) & 0xFFFF, BX=2,"),
    ("ES=dest_seg, DF=0 if forward else 1)", "ES=dest_seg, DF=reg['DF'])"),
    ("ROW_BYTES = 0xA0", "ROW_BYTES = 0x50"),
    ("ROW_SAVE = 0xF878", "ROW_SAVE = 0xF87A"),
    # 0702
    ("        call('24BC:0568')\n", "        pass\n"),
    ("        if len(text) != 0:\n            text = (text + SEPARATOR)[:0x50]", "        if True:\n            text = (text + SEPARATOR)[:0x50]"),
    ("            text = (text + SEPARATOR)[:0x50]", "            text = text + SEPARATOR"),
    ("            text = (text + SEPARATOR)[:0x50]", "            text = (text[:0x50] + SEPARATOR)"),
    ("        text += PROMPT\n", "        text = (text + PROMPT)[:0x50]\n"),
    ('SEPARATOR, PROMPT = b\' : \', b\'hit any key\'', 'SEPARATOR, PROMPT = b\': \', b\'hit any key\''),
    ('SEPARATOR, PROMPT = b\' : \', b\'hit any key\'', 'SEPARATOR, PROMPT = b\' : \', b\'press any key\''),
    ("        call('24BC:0C17')\n        call('24BC:0598')", "        call('24BC:0598')\n        call('24BC:0C17')"),
    ("        call('24BC:0C17')\n        call('24BC:0598')", "        call('24BC:0598')"),
    ("DX=DS_SEG, SI=", "DX=reg['DX'], SI="),
    # 0C58
    ("        call('24BC:098F', DS_SEG, 0xF918)\n        waiting = word(ds, 0xDE8C) != 0 or word(ds, 0xDE8E) != 0\n",
     "        waiting = word(ds, 0xDE8C) != 0 or word(ds, 0xDE8E) != 0\n        call('24BC:098F', DS_SEG, 0xF918)\n"),
    ("        waiting = word(ds, 0xDE8C) != 0 or word(ds, 0xDE8E) != 0", "        waiting = word(ds, 0xDE8C) != 0"),
    ("        waiting = word(ds, 0xDE8C) != 0 or word(ds, 0xDE8E) != 0", "        waiting = word(ds, 0xDE8E) != 0"),
    ("        waiting = word(ds, 0xDE8C) != 0 or word(ds, 0xDE8E) != 0", "        waiting = ds[0xDE8C] != 0 or ds[0xDE8E] != 0"),
    ("        reg['AX'] = reg['AX'] & 0xFF00 | (1 if waiting else 0)", "        reg['AX'] = 1 if waiting else 0"),
    # 1054
    ("        if handle != 0:", "        if True:"),
    ("ss[record] | 0x3E << 8, handle,", "ss[record] | 0x3D << 8, handle,"),
    ("ss[record] | 0x3E << 8, handle,", "0x3E00, handle,"),
    ("            reg['DI'] = record\n", ""),
    ("            call('26B8:00A7', SS_SEG, record,", "            ds[0xDF04] = ds[0xDF05] = 0\n            call('26B8:00A7', SS_SEG, record,"),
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
    signal.alarm(30)                        # a wrong reading may loop for ever (and grow the list of calls): that too is a rule found wrong, found by the alarm well before the memory cap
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
