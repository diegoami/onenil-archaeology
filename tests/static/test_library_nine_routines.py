"""T500 (F495): nine routines of the library segment `24BC` read as machine code: `092B` and `098F` (the mouse), `0D5F` (the BIOS cursor), `126D` (the printer test), `12CD`, `1304` and `1389` (file create and open by
name), `13FA` (the current-drive test) and `1485` (the allocator): the listing, the rule against the routines' machine code, the instructions executed, the record."""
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
spec = importlib.util.spec_from_file_location("t500_check", ROOT / "runs/T500/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
lspec = importlib.util.spec_from_file_location("t500_listing", ROOT / "runtime" / "emul" / "listing.py")
listing = importlib.util.module_from_spec(lspec)
lspec.loader.exec_module(listing)
RECORD = json.loads(check.RECORD.read_text())


class MutantTimeout(BaseException):         # not an Exception: the checker's own `except Exception` must not swallow it
    pass


def _timeout(signum, frame):
    raise MutantTimeout('a mutant ran too long')


def small_cases():
    rng = random.Random(77)
    boundary = check.boundary_cases()
    return [check.random_case(rng, name) for name in check.NAMES for _ in range(40)] + [n[1:4] for n in check.NAMED] + boundary[::3] + [c for c in boundary if c[0] in ('098F', '1485')][::2]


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
    assert check.listing_problems(pins={('24BC', '9999'): ('seg_24BC_02.asm', '0', 1)}, cited=[], prefix=[]) == ['24BC:9999 is not in seg_24BC_02.asm']


@pytest.mark.parametrize('site', check.CITED[::17] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')], prefix=[]) != []


def test_a_changed_prefix_instruction_is_found():
    assert check.PREFIX[4] == ('seg_26B8_01.asm', '00AB', 'mov al, 0x21')
    assert check.listing_problems(pins={}, cited=[], callees=[], prefix=check.PREFIX) == []
    assert check.listing_problems(pins={}, cited=[], callees=[], prefix=[('seg_26B8_01.asm', '00AB', 'mov al, 0x22')]) != []


def test_the_nine_routines_are_pinned_whole():
    counts = {name: sum(1 for _, a, _ in check.CITED if check.ORACLE.ENTRIES[name][1] <= int(a, 16) <= check.ORACLE.ENTRIES[name][5]) for name in check.NAMES}
    assert counts == {'092B': 37, '098F': 112, '0D5F': 14, '126D': 42, '12CD': 25, '1304': 29, '1389': 51, '13FA': 14, '1485': 39} and len(check.CITED) == 363
    assert {k[1]: v[2] for k, v in check.PINS.items()} == {'092B': 39, '098F': 131, '0D5F': 30, '126D': 47, '12CD': 28, '1304': 32, '1389': 55, '13FA': 18, '1485': 47}      # (the lines of the routine's listing: the instructions and its data lines)


def test_a_stub_that_pops_what_the_return_does_not_is_found():
    by = {c[5]: c for c in check.CALLEES}
    assert by['00B2'][4] == 'retf 6' and check.listing_problems(pins={}, cited=[], prefix=[], callees=[by['00B2']]) == []
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[(*by['00B2'][:4], 'retf 4', *by['00B2'][5:])]) != []
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[(*by['00B2'][:4], 'ret 6', *by['00B2'][5:])]) != []
    assert by['00A7'][2:] == ('00B2', '010C', 'retf 6', '00A7', 2) and check.listing_problems(pins={}, cited=[], prefix=[], callees=[by['00A7']]) == []          # the stub falls into 00B2: it pops 6 less the 2 bytes it pushes
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[(*by['00A7'][:6], 0)]) != []
    near = by['08E5']
    assert near[4] == 'ret 8' and check.listing_problems(pins={}, cited=[], prefix=[], callees=[near]) == []
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[(*near[:4], 'retf 8', *near[5:])]) != []
    none = by['1054']                          # no word: a bare `retf`
    assert none[4] == 'retf' and check.listing_problems(pins={}, cited=[], prefix=[], callees=[none]) == []
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[(*none[:4], 'retf 2', *none[5:])]) != []
    other = [c for c in check.CALLEES if c[1] == '26C9' and c[5] == '028A'][0]
    assert other[4] == 'retf 2' and check.listing_problems(pins={}, cited=[], prefix=[], callees=[other]) == []


def test_every_stub_of_the_oracle_has_its_return_pinned_and_the_model_pops_the_same():
    stubs = {(int(c[1], 16), int(c[5], 16)) for c in check.CALLEES}
    assert stubs == set(check.ORACLE.STUBS) and len(stubs) == 19
    assert {name: v[2] for name, v in ((v[0], v) for v in check.ORACLE.STUBS.values())} == check.MODEL.POPS
    assert {n: sorted(e[4]) for n, e in check.ORACLE.ENTRIES.items()} == {
        '092B': ['24BC:08C0', '24BC:08E5', '26B8:00B2'], '098F': ['24BC:0259', '24BC:08C0', '26B8:00B2'], '0D5F': ['26B8:00B2'], '126D': ['24BC:066F', '26B8:00B2'], '12CD': ['24BC:10A4'], '1304': ['24BC:12CD'],
        '1389': ['24BC:0637', '24BC:1054', '24BC:11E1', '24BC:1341', '26C9:0B53', '26C9:0BD2'], '13FA': ['26B8:00A7'], '1485': ['24BC:0222', '24BC:039D', '26C9:0116', '26C9:028A', '26C9:0303']}
    assert check.ORACLE.EFFECTS == check.MODEL.EFFECTS and check.MODEL.SNAP == {v[0]: v[4] for v in check.ORACLE.STUBS.values() if v[4]}


def test_the_routines_and_the_stubs_are_routines_of_the_listings_with_the_returns_the_oracle_gives():
    routines = listing.routines()
    for name, entry in check.ORACLE.ENTRIES.items():
        info = routines[(entry[0], entry[1])]
        assert info['returns'] == {'far'} and info['frame'] is True, name
    for (seg, off), stub in check.ORACLE.STUBS.items():
        assert routines[(seg, off)]['returns'] == (set() if (seg, off) == (0x26B8, 0xA7) else {'far' if stub[3] else 'near'}), stub[0]


def test_no_stub_overwrites_an_instruction_of_the_routines_it_runs():
    """A stub writes `ret n` at its entry (three bytes at most): that must not be a byte of the routine it is a stub of."""
    image = check.ORACLE.image()
    for name in check.NAMES:
        entry = check.ORACLE.ENTRIES[name]
        cited = {entry[0] * 16 + int(a, 16) + k for _, a, _ in check.CITED for k in range(8) if entry[1] <= int(a, 16) <= entry[5] and entry[0] * 16 + int(a, 16) in image}
        for (seg, off), v in check.ORACLE.STUBS.items():
            if v[0] in entry[4]:
                assert not any(seg * 16 + off + i in cited for i in range(3)), (name, v[0])


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


def test_the_named_claims_set_the_state_they_name():
    """Each named call writes whole data-segment addresses (the lesson of T280) and the stack bytes it names."""
    for claim, routine, args, spec in check.NAMED:
        for key in spec['ds']:
            assert 0 <= key < 0x10000, claim
        for key in spec['ss']:
            assert 0 <= key < 0x10000, claim
    state = check.build_state('13FA', (), check.call('13FA', (), ds={0xDE88: 9}, ss={0x8006: 7}, ax=0x1234)[2])
    assert state['ds'][0xDE88] == 9 and state['ss'][0x8006] == 7 and state['regs'] == {'AX': 0x1234, 'BX': 0xB0B1, 'CX': 0xBABE, 'DX': 0xDEAD, 'SI': 0x5151, 'DI': 0xD1D1, 'ES': 0xE5E5} and state['regions'] == {}
    assert state['ds'][0xDE26:0xDE2A] == (0x40).to_bytes(2, 'little') + (0x5000).to_bytes(2, 'little')
    state = check.build_state('098F', (0x4000, 0x80), check.call('098F', (0x4000, 0x80), offsets={'tick': 0x1234}, rec={0x81: 7}, tick={0x1235: 8})[2])
    assert state['ds'][0xDE26:0xDE2A] == (0x1234).to_bytes(2, 'little') + (0x5000).to_bytes(2, 'little') and state['regions']['rec'][0x81] == 7 and state['regions']['tick'][0x1235] == 8 and sorted(state['regions']) == ['rec', 'tick']
    assert state['ss'][0xFFEC:0xFFF0] == b''.join(w.to_bytes(2, 'little') for w in (0x80, 0x4000))          # the last word pushed is the lowest
    state = check.build_state('1485', (1, 2, 3), check.call('1485', (1, 2, 3), blank=True, ds={0xA3F1: 4})[2])
    assert state['ds'][0xA3F1] == 4 and state['ds'][0x1000] == 0 and state['regions'] == {'rec': bytes(0x10000)}


def test_the_cases_are_the_same_every_time():
    a = check.boundary_cases()
    b = check.boundary_cases()
    assert repr(a) == repr(b) and len(a) > 1000
    assert repr(check.random_cases()) == repr(check.random_cases())


def case(prefix):
    return check.machine(*next(n for n in check.NAMED if n[0].startswith(prefix))[1:4])


def test_every_routine_returns_balanced():
    """The routines pop what their `retf n` pops: `092B`, `098F`, `0D5F`, `12CD` and `1304` 4 bytes (a far pointer or two words), `126D` and `13FA` nothing, `1389` 10 and `1485` 6."""
    for name in check.NAMES:
        got = check.machine(*next(n for n in check.NAMED if n[1] == name and 'never' not in n[0] and 'ends' not in n[0] and 'retry' not in n[0])[1:4])
        assert got['balanced'] is True, name
    assert [check.ORACLE.ENTRIES[n][3] for n in check.NAMES] == [2, 2, 2, 0, 2, 2, 5, 0, 3]
    for address, text in (('098C', 'retf 4'), ('0ACD', 'retf 4'), ('0D84', 'retf 4'), ('12CC', 'retf'), ('1301', 'retf 4'), ('133E', 'retf 4'), ('13F7', 'retf 0xa'), ('141C', 'retf'), ('14DC', 'retf 6')):
        assert any(a == address and t == text for _, a, t in check.CITED), address


def rec_changes(got):
    return dict(got['diff'].get('rec', []))


def ds_changes(got):
    return dict(got['diff'].get('ds', []))


def words(got, name):
    return [c for c in got['calls'] if c[0] == name]


def test_the_named_answers_of_the_mouse_routines():
    got = case('092B: the reset answers AX = 0xFFFF')
    assert got['value'] == [0x0002, 0xB0B1, 0xBABE, 0x0003, 0x5151, 0x80, 0x4000] and [c[0] for c in got['calls']] == ['26B8:00B2', '24BC:08E5', '24BC:08C0']
    assert got['calls'][0][:5] == ('26B8:00B2', 0x33, 0x9000, 0xFFD2, 0) and got['calls'][1] == ('24BC:08E5', 0, 0x1DF, 0, 0x27F) and got['calls'][2] == ('24BC:08C0', 0x64, 0x64, 0x4000, 0x80)
    assert rec_changes(got) == {0x80: 2, 0x81: 0, 0x82: 3, 0x83: 0, 0x84: 2, 0x85: 0, 0x87: 1}          # the clock 0x00030002, BX low 2, byte 5 cleared, byte 7 set
    got = case('092B: ... AX = 0: no driver')
    assert rec_changes(got)[0x87] == 0 and rec_changes(got)[0x84] == 2 and len(got['calls']) == 3
    got = case('092B: ... AX = 0xFFFE is not 0xFFFF')
    assert rec_changes(got)[0x87] == 0
    got = case('092B: ... BX = 0x1FF')
    assert rec_changes(got)[0x84] == 0xFF and rec_changes(got)[0x87] == 1
    got = case('092B: ... the record at the end of the segment')
    assert rec_changes(got)[0x0003] == 1 and rec_changes(got)[0xFFFC] == 0xFF and got['value'][5] == 0xFFFC
    got = case('092B: ... the clock pointer at offset 0xFFFE')
    assert got['value'][0] == 0xCDEF and got['value'][3] == 0x89AB
    got = case('098F: byte 7 = 0')
    assert got['value'] == [0xBEEF, 0xB0B1, 0xBABE, 0xDEAD, 0x5151, 0x80, 0x4000] and got['calls'] == [] and got['diff'] == {}
    got = case('098F: a new button state')
    assert ds_changes(got) == {0xDE8C: 2, 0xDE8D: 0} and rec_changes(got) == {0x85: 1, 0x86: 5} and got['calls'][1] == ('24BC:0259', 1, 1) and got['calls'][2] == ('24BC:08C0', 0x64, 0x64, 0x4000, 0x80)
    assert got['value'] == [0x64, 0xB0B1, 0xBABE, 0, 0x5151, 0x80, 0x4000] and got['calls'][0][:5] == ('26B8:00B2', 0x33, 0x9000, 0xFFD2, 3)
    got = case('098F: ... the answer 0 of button 1 and 1')
    assert ds_changes(got)[0xDE8C] == 1 and words(got, '24BC:0259') == [('24BC:0259', 1, 2), ('24BC:0259', 2, 2)] and rec_changes(got)[0x85] == 2
    got = case('098F: ... button 3 alone')
    assert ds_changes(got)[0xDE8C] == 0x20 and len(words(got, '24BC:0259')) == 3
    got = case('098F: ... the answer 0x100 has the low byte 0')
    assert ds_changes(got) == {} and len(words(got, '24BC:0259')) == 3 and words(got, '24BC:08C0') == [] and got['value'][0] == 0x100
    got = case('098F: the same buttons (BX = byte 5 = 1) and the clock more than')
    assert rec_changes(got) == {0x80: 111, 0x86: 1} and ds_changes(got)[0xDE8C] == 2 and got['value'] == [111, 0, 10, 0, 0x5151, 0x80, 0x4000]          # BX = the sign extension (0), CX = the product 10
    got = case('098F: ... diff 10 is not more than 10')
    assert rec_changes(got) == {} and ds_changes(got) == {} and len(words(got, '24BC:0259')) == 3 and words(got, '24BC:08C0') == []
    got = case('098F: ... no repeat but the pointer is left of 0x46')
    assert ds_changes(got)[0xDE8C] == 7 and rec_changes(got) == {0x80: 105} and got['value'][0] == 105
    got = case('098F: ... x = 0x46 is not left')
    assert ds_changes(got)[0xDE8C] == 5
    got = case('098F: ... x = 0x83 is right of 0x82')
    assert ds_changes(got)[0xDE8C] == 8
    got = case('098F: ... x = 0x82 is inside, y = 0x79')
    assert ds_changes(got)[0xDE8C] == 6
    got = case('098F: ... y = 0x78 and x = 0x46 are inside')
    assert ds_changes(got) == {} and [c[0] for c in got['calls']] == ['26B8:00B2', '24BC:0259', '24BC:0259', '24BC:0259'] and got['value'][0] == 0
    got = case('098F: the delay product 0x80 * 0x80')
    assert got['value'] == [0x4001, 0, 0x4000, 0, 0x5151, 0x80, 0x4000] and ds_changes(got)[0xDE8C] == 2 and rec_changes(got)[0x86] == 1
    got = case('098F: ... the product 0xFF * 0xFF')
    assert got['value'][1:4] == [0xFFFF, 0xFE01, 0] and ds_changes(got)[0xDE8C] == 2 and rec_changes(got) == {0x86: 1}
    got = case('098F: ... the same with the clock before the stamp by 0x200')
    assert got['value'][1:4] == [0xFFFF, 0xFE01, 0xFFFF] and ds_changes(got) == {} and rec_changes(got) == {}
    got = case('098F: ... the borrow of the 32-bit difference')
    assert got['value'][:4] == [0, 0, 0, 1] and ds_changes(got)[0xDE8C] == 2
    got = case('098F: ... a high word of the difference of 1')
    assert ds_changes(got)[0xDE8C] == 2 and got['value'][3] == 0
    got = case('098F: ... BX = 0x101')
    assert rec_changes(got) == {0x86: 5} and words(got, '24BC:0259') == [('24BC:0259', 1, 0x101)] and ds_changes(got)[0xDE8C] == 2
    got = case('098F: the record at the end of the segment')
    assert got['value'][5] == 0xFFF8 and rec_changes(got)[0xFFFD] == 1 and rec_changes(got)[0xFFFE] == 5 and rec_changes(got)[0xFFF8] == 0x78 and rec_changes(got)[0xFFF9] == 0x56 and got['value'][0] == 0x5678 and got['value'][3] == 0x1234


def test_the_named_answers_of_the_other_routines():
    got = case('0D5F: INT 10h with AH = 2')
    assert got['calls'][0][:4] == ('26B8:00B2', 0x10, 0x9000, 0xFFD2) and got['calls'][0][7] == 0x1A01 and got['value'] == [0xF202, 0xB0B1, 0xBABE, 0xDEAD, 0x5151, 0xFFD2, 0xE5E5]
    got = case('0D5F: ... the high bytes of the words are dropped')
    assert got['calls'][0][7] == 0x34CD
    got = case('126D: status 0x90')
    assert got['value'][0] == 0xF101 and [c[0] for c in got['calls']] == ['26B8:00B2'] and got['calls'][0][:4] == ('26B8:00B2', 0x17, 0x9000, 0xFFD4) and got['calls'][0][7] == 0 and got['value'][5] == 0xFFD4
    got = case('126D: ... bit 7 clear')
    assert got['value'][0] == 0x1300 and got['calls'][1] == ('24BC:066F', 0x24BC, 0x124A) and got['value'][5] == 0x124A
    got = case('126D: ... bit 6 set')
    assert got['calls'][1] == ('24BC:066F', 0x24BC, 0x124A)
    got = case('126D: ... bit 5 set')
    assert got['calls'][1] == ('24BC:066F', 0x24BC, 0x124A)
    got = case('126D: ... bit 3 set')
    assert got['value'][0] == 0x1300 and got['calls'][1] == ('24BC:066F', 0x24BC, 0x125C) and got['value'][5] == 0x125C
    got = case('126D: ... bit 6 wins')
    assert got['calls'][1] == ('24BC:066F', 0x24BC, 0x124A)
    got = case('126D: ... bit 0 (time out) alone')
    assert got['value'][0] == 0xF101 and len(got['calls']) == 1
    got = case('126D: ... bit 2 alone')
    assert got['value'][0] & 0xFF == 1 and len(got['calls']) == 1
    got = case('126D: ... status 0:')
    assert got['value'][0] == 0x1300 and got['calls'][1] == ('24BC:066F', 0x24BC, 0x124A)
    got = case('126D: ... INT 17h writes nothing')
    assert got['calls'][0][4] >> 8 == 2 and got['calls'][1] == ('24BC:066F', 0x24BC, 0x124A)
    got = case('13FA: DOS function 0x19 returns the drive in AL: 1')
    assert got['value'] == [0xAA01, 0xB0B1, 0xBABE, 0xDEAD, 0x5151, 0xFFD4, 0xE5E5] and got['calls'][0][:3] == ('26B8:00A7', 0x9000, 0xFFD4) and got['calls'][0][3] >> 8 == 0x19
    got = case('13FA: ... drive 0 (A:)')
    assert got['value'][0] == 1
    got = case('13FA: ... drive 2 (C:)')
    assert got['value'][0] == 0
    got = case('13FA: ... drive 0xFF')
    assert got['value'][0] == 0
    got = case('12CD: the name is cut to 0x50')
    assert got['value'] == [0x1234, 0x2864, 0, 0xDEAD, 0x109, 0xFF94, 0x9000] and got['calls'] == [('24BC:10A4', 0x9000, 0xFF94, 0x3C00)]
    got = case('12CD: ... DF02 = 0x98 repeats')
    assert got['calls'] == [('24BC:10A4', 0x9000, 0xFF94, 0x3C00)] * 3 and got['value'][0] == 3
    got = case('12CD: ... a name of 0x51 bytes')
    assert got['value'][4] == 0x151 and dict(got['diff']['ss'])[0xFF94] == 0x50
    got = case('12CD: ... a name of 0x4F bytes')
    assert got['value'][4] == 0x150 and dict(got['diff']['ss'])[0xFF94] == 0x4F
    got = case('12CD: ... the empty name')
    assert got['value'][4] == 0x101 and dict(got['diff']['ss'])[0xFF94] == 0
    got = case('12CD: ... a name across the end')
    assert got['value'][4] == 0x21
    got = case('12CD: ... DF02 = 0x0198')
    assert len(got['calls']) == 1
    got = case('1304: DF02 = 0 after')
    assert got['value'] == [0x7701, 0x2864, 0, 0xDEAD, 0x106, 0xFF94, 0x9000] and got['calls'] == [('24BC:12CD', 0x9000, 0xFF94)] and dict(got['diff']['ss'])[0xFFE5] == 1
    got = case('1304: ... DF02 = 5')
    assert got['value'][0] == 0x7700 and ds_changes(got) == {0xDF02: 5}
    got = case('1304: ... DF02 = 0x100')
    assert got['value'][0] == 0x7700
    got = case('1389: the open fails')
    assert got['value'] == [0x7700, 0x2864, 0, 0xDEAD, 0x106, 0xFF8E, 0x9000] and got['calls'] == [('24BC:1341', 0x9000, 0xFF8E)]
    got = case('1389: ... the open succeeds with the note off')
    assert got['value'] == [1, 0x2864, 0, 0xDEAD, 0x106, 0x8765, 0x4321] and got['calls'][1:] == [('24BC:11E1', 0x4321, 0x8765, 0x1111), ('24BC:1054',)]
    got = case('1389: ... with the note on')
    assert [c[0] for c in got['calls']] == ['24BC:1341', '26C9:0B53', '26C9:0BD2', '24BC:0637', '24BC:11E1', '24BC:1054']
    assert got['calls'][1] == ('26C9:0B53', 0x24BC, 0x1380) and got['calls'][2] == ('26C9:0BD2', 0x9000, 0xFF8E) and got['calls'][3] == ('24BC:0637', 0x9000, 0xFE8E)
    got = case('1389: ... the answer of `1341` with AL = 0')
    assert got['value'][0] == 0x0100 and len(got['calls']) == 1
    got = case('1389: ... a name of 0x52 bytes')
    assert got['value'][4] == 0x151 and dict(got['diff']['ss'])[0xFF8E] == 0x50
    got = case('1485: the size 0x100 fits')
    assert got['calls'] == [('26C9:0303',), ('24BC:039D', 0x0100, 0x24BC, 0x1477), ('26C9:028A', 0x100), ('24BC:0222', 0x5678, 0x1234, 0x100, 0)] and got['value'] == [0x6262, 0, 0x1000, 0x5678, 0x5151, 0x1234, 0x5678]
    assert rec_changes(got) == {0x40: 0x34, 0x41: 0x12, 0x42: 0x78, 0x43: 0x56}
    got = case('1485: ... the size equal to the free block')
    assert got['calls'][1][1] == 0x0100
    got = case('1485: ... one more than the free block')
    assert got['calls'][1][1] == 0x0101 and len(got['calls']) == 4
    got = case('1485: ... `039D` answers 1')
    assert got['calls'][2] == ('26C9:0116', 0) and got['calls'][1][1] == 0x0101 and len(got['calls']) == 5
    got = case('1485: ... the answer 0x0100 has the low byte 0')
    assert words(got, '26C9:0116') == []
    got = case('1485: ... the free block above 64 KiB')
    assert got['calls'][1][1] == 0xFF00 and got['value'][1:3] == [1, 0]
    got = case('1485: ... the high word 0x8000')
    assert got['calls'][1][1] == 0x0001 and got['value'][1:3] == [0x8000, 0xFFFF]
    got = case('1485: ... the high word 0x7FFF')
    assert got['calls'][1][1] == 0xFF00
    got = case('1485: ... the variable at the end of the segment')
    assert rec_changes(got) == {0xFFFC: 0x34, 0xFFFD: 0x12, 0xFFFE: 0x78, 0xFFFF: 0x56}


def test_the_loops_that_the_answers_do_not_end_are_not_returns():
    """A create whose answers end while `DS:DF02` is 0x98 does not return in the instructions it may take, and the model says so."""
    never = [n for n in check.NAMED if check.machine(*n[1:4])['value'] is None]
    assert [n[0][:4] for n in never] == ['12CD', '12CD'] and all('never ends' in n[0] for n in never)
    for claim, name, args, spec in never:
        assert check.machine(name, args, spec)['value'] is None and check.compare(name, args, spec) is None, claim
    claim, name, args, spec = next(n for n in check.NAMED if n[0].startswith('12CD: ... DF02 = 0x98 repeats'))
    assert check.machine(name, args, spec)['value'] is not None          # the same loop returns when the answers go on to a 0


def test_the_cases_execute_every_instruction():
    """The named, random and boundary calls together execute every instruction of the nine routines (none is dead code)."""
    assert check.comparison_problems() == []          # (the runs are cached: this runs them all once)
    assert check.coverage_problems() == [] and check.DEAD == {}
    cov = {name: check.coverage(name) for name in check.NAMES}
    assert {n: (v['instructions'], v['executed']) for n, v in cov.items()} == {'092B': (37, 37), '098F': (112, 112), '0D5F': (14, 14), '126D': (42, 42), '12CD': (25, 25), '1304': (29, 29), '1389': (51, 51), '13FA': (14, 14), '1485': (39, 39)}


def test_a_missing_instruction_or_an_extra_one_is_found():
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['098F'] = {**cov['098F'], 'missing': ['0A9A']}
    assert check.coverage_problems(cov) != []
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['1485'] = {**cov['1485'], 'missing': ['9000']}
    assert check.coverage_problems(cov) != []
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['12CD'] = {**cov['12CD'], 'instructions': 24}
    assert check.coverage_problems(cov) != []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    # the frame, the stack and the tables
    ('START = 0xFFF0', 'START = 0xFFF2'),
    ('DS_SEG = 0x2864 ', 'DS_SEG = 0x2865 '),
    ('SS_SEG = 0x9000 ', 'SS_SEG = 0x9001 '),
    ('CS_SEG = 0x24BC ', 'CS_SEG = 0x24BD '),
    ('TICK_AT = 0xDE26 ', 'TICK_AT = 0xDE2A '),
    ('KEY_AT = 0xDE8C ', 'KEY_AT = 0xDE8E '),
    ('DELAY_AT = 0xE0DA ', 'DELAY_AT = 0xE0DB '),
    ('IOERR_AT = 0xDF02 ', 'IOERR_AT = 0xDF04 '),
    ('VERBOSE_AT = 0xA3F1 ', 'VERBOSE_AT = 0xA3F2 '),
    ("SEGMENTS = {0x4000: 'rec', 0x5000: 'tick', 0x6000: 'src'}", "SEGMENTS = {0x4000: 'tick', 0x5000: 'rec', 0x6000: 'src'}"),
    ("reg['AX'] = reg['AX'] >> 8 << 8 | value", "reg['AX'] = value"),
    ("reg['AX'] = answer & 0xFFFF", "reg['AX'] = answer & 0xFF"),
    # the copy of a name
    ('n = min(src[off & 0xFFFF], 0x50)', 'n = min(src[off & 0xFFFF], 0x4F)'),
    ('n = min(src[off & 0xFFFF], 0x50)', 'n = src[off & 0xFFFF]'),
    ("reg['BX'], reg['CX'], reg['ES'] = DS_SEG, 0, SS_SEG", "reg['BX'], reg['CX'], reg['ES'] = 0, 0, SS_SEG"),
    ("reg['SI'] = off + 1 + n & 0xFFFF", "reg['SI'] = off + n & 0xFFFF"),
    # 092B
    ('table[at + 7 & 0xFFFF] = 1 if word(ss, local) == 0xFFFF else 0', 'table[at + 7 & 0xFFFF] = 1 if word(ss, local) >= 0x8000 else 0'),
    ("table[at + 4 & 0xFFFF] = ss[local + 2]", "table[at + 4 & 0xFFFF] = ss[local + 4]"),
    ('push(0, 0x1DF, 0, 0x27F)', 'push(0, 0x27F, 0, 0x1DF)'),
    ("        table[at + 5 & 0xFFFF] = 0\n", ""),
    # 098F
    ("        if table[at + 7 & 0xFFFF] == 0:\n            return done()", "        if not table[at + 7 & 0xFFFF] & 1:\n            return done()"),
    ("reg['DX'] = 0xFFFF if reg['AX'] & 0x8000 else 0", "reg['DX'] = 0"),
    ("fresh = 1 if above(reg['DX'], reg['AX'], reg['BX'], reg['CX']) else 0", "fresh = 1 if reg['AX'] > reg['CX'] else 0"),
    ("            if fresh:\n                table[at + 6 & 0xFFFF] = 1", "            if fresh:\n                table[at + 6 & 0xFFFF] = 0"),
    ("            table[at + 6 & 0xFFFF] = 5", "            table[at + 6 & 0xFFFF] = 4"),
    ("for button, key in ((1, 2), (2, 1), (3, 0x20)):", "for button, key in ((1, 1), (2, 2), (3, 0x20)):"),
    ("if call(BIT) & 0xFF and fresh:", "if call(BIT) and fresh:"),
    ("if call(BIT) & 0xFF and fresh:", "if call(BIT) & 0xFF:"),
    ("            if x < 0x46:", "            if x <= 0x46:"),
    ("            elif x > 0x82:", "            elif x >= 0x82:"),
    ("            elif y < 0x50:", "            elif y <= 0x50:"),
    ("            elif y > 0x78:", "            elif y >= 0x78:"),
    ("        setw(ds, KEY_AT, code)\n        push(0x64, 0x64, arg(1), arg(0))", "        ds[KEY_AT] = code\n        push(0x64, 0x64, arg(1), arg(0))"),
    ("        setw(ds, KEY_AT, code)\n        push(0x64, 0x64, arg(1), arg(0))", "        setw(ds, KEY_AT, code)\n        push(0x64, 0x65, arg(1), arg(0))"),
    ("        tick()\n        setw(table, at, reg['AX'])\n        setw(table, at + 2, reg['DX'])\n        return done()\n\n    def cursor", "        tick()\n        setw(table, at, reg['AX'])\n        return done()\n\n    def cursor"),
    # 0D5F, 126D and 13FA
    ("ss[bp - 0xD] = arg(1) & 0xFF", "ss[bp - 0xD] = arg(1) & 0x7F"),
    ("ss[bp - 0x11] = 0", "ss[bp - 0x11] = 1"),
    ("push(0x10, SS_SEG, local)", "push(0x11, SS_SEG, local)"),
    ("if not status & 0x80 or status & 0x40 or status & 0x20:", "if not status & 0x80 or status & 0x40:"),
    ("elif status & 8:", "elif status & 4:"),
    ("setw(ss, bp - 0x10, 0)", "ss[bp - 0x10] = 0"),
    ("ss[bp - 1] = 1 if ss[bp - 0x16] < 2 else 0", "ss[bp - 1] = 1 if ss[bp - 0x16] <= 2 else 0"),
    ("ss[bp - 0x15] = 0x19", "ss[bp - 0x15] = 0x1A"),
    # 12CD, 1304 and 1389
    ("if word(ds, IOERR_AT) != 0x98:", "if ds[IOERR_AT] != 0x98:"),
    ("push(SS_SEG, buf, 0x3C00)", "push(SS_SEG, buf, 0x3D00)"),
    ("ss[bp - 1] = 1 if word(ds, IOERR_AT) == 0 else 0", "ss[bp - 1] = 1 if ds[IOERR_AT] == 0 else 0"),
    ("if call(OPEN) & 0xFF:", "if call(OPEN):"),
    ("if ds[VERBOSE_AT]:", "if ds[VERBOSE_AT] == 1:"),
    ("push(arg(2), arg(1), arg(0))", "push(arg(1), arg(2), arg(0))"),
    ("                call(SHOW)\n", ""),
    ("            call(FLUSH)\n", ""),
    # 1485
    ("        call(AVAIL)\n        reg['CX'], reg['BX'] = reg['AX'], reg['DX']", "        call(AVAIL)\n        reg['BX'], reg['CX'] = reg['AX'], reg['DX']"),
    ("set_al(1 if above(reg['DX'], reg['AX'], reg['BX'], reg['CX']) else 0)", "set_al(1 if reg['AX'] > reg['CX'] else 0)"),
    ("if call(ASK) & 0xFF:", "if call(ASK):"),
    ("            reg['AX'] = 0\n            call(HALT)", "            call(HALT)"),
    ("reg['ES'], reg['DI'] = reg['DX'], reg['AX']", "reg['ES'], reg['DI'] = reg['AX'], reg['DX']"),
    ("push(reg['ES'], reg['DI'], size, 0)", "push(reg['ES'], reg['DI'], size, 1)"),
    ("        setw(table, at + 2, reg['DX'])\n        reg['ES'], reg['DI']", "        setw(table, at + 2, reg['AX'])\n        reg['ES'], reg['DI']"),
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
