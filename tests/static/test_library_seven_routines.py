"""T508 (F503): seven routines of the library segment `24BC` read as machine code: `1C96` and `1CEC` (the string draws), `1D87` (the video refresh switch), `1DDA` (the processor and video test), `1E4F` (the shut-down screen), `1E8A`
(the exit procedure) and `1EEE` (the library's initialisation and the random generator's seed rule): the listing, the rule against the routines' machine code, the instructions executed, the record."""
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
spec = importlib.util.spec_from_file_location("t508_check", ROOT / "runs/T508/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
lspec = importlib.util.spec_from_file_location("t508_listing", ROOT / "runtime" / "emul" / "listing.py")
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
    return [check.random_case(rng, name) for name in check.NAMES for _ in range(40)] + [n[1:4] for n in check.NAMED] + boundary[::4] + [c for c in boundary if c[0] in ('1C96', '1CEC', '1DDA', '1EEE')][::3]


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
    assert check.listing_problems(pins={('24BC', '9999'): ('seg_24BC_04.asm', '0', 1)}, cited=[], prefix=[], callees=[], reads=[]) == ['24BC:9999 is not in seg_24BC_04.asm']


@pytest.mark.parametrize('site', check.CITED[::11] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')], prefix=[], callees=[], reads=[]) != []


def test_the_data_lines_the_routines_hold_are_in_the_digests():
    """The strings the model's constants point at (`1DAF`, `1DCD`, `1E85`, `1ED5`, `1ED9`) are data lines of the pinned routines: a changed string changes a digest."""
    text = check.read_listing('seg_24BC_04.asm')
    for address, string in (('1DAF', "'386 chip (or better) required'"), ('1DCD', "'VGA required'"), ('1E85', "'BAMI'"), ('1ED5', "'*.*'"), ('1ED9', "'(c) new era software'")):
        assert any(line.startswith(address) and string in line for line in text.splitlines()), address
        changed = text.replace(string, string[:1] + 'Z' + string[2:])
        assert check.listing_problems(cited=[], prefix=[], callees=[], reads=[], read=lambda n: changed if n == 'seg_24BC_04.asm' else check.read_listing(n)) != [], address


def test_the_seven_routines_are_pinned_whole():
    counts = {name: sum(1 for _, a, _ in check.CITED if check.ORACLE.ENTRIES[name][1] <= int(a, 16) <= check.ORACLE.ENTRIES[name][5]) for name in check.NAMES}
    assert counts == {'1C96': 39, '1CEC': 70, '1D87': 15, '1DDA': 51, '1E4F': 25, '1E8A': 27, '1EEE': 81} and len(check.CITED) == 308
    assert {k[1]: v[2] for k, v in check.PINS.items()} == {'1C96': 42, '1CEC': 74, '1D87': 20, '1DDA': 55, '1E4F': 29, '1E8A': 33, '1EEE': 84}      # (the lines of the routine's listing: the instructions and its data lines)


def test_a_stub_that_pops_what_the_return_does_not_is_found():
    by = {(c[1], c[5]): c for c in check.CALLEES}
    cmp_ = by[('26C9', '0C44')]
    assert cmp_[4] == 'retf 8' and check.listing_problems(pins={}, cited=[], prefix=[], callees=[cmp_], reads=[]) == []
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[(*cmp_[:4], 'retf 6', *cmp_[5:])], reads=[]) != []
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[(*cmp_[:4], 'ret 8', *cmp_[5:])], reads=[]) != []
    none = by[('24BC', '141F')]                          # no word: a bare `retf`
    assert none[4] == 'retf' and check.listing_problems(pins={}, cited=[], prefix=[], callees=[none], reads=[]) == []
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[(*none[:4], 'retf 2', *none[5:])], reads=[]) != []
    near = by[('24BC', '1BE8')]                          # a near routine: `ret 0x12`
    assert near[4] == 'ret 0x12' and check.listing_problems(pins={}, cited=[], prefix=[], callees=[near], reads=[]) == []
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[(*near[:4], 'retf 0x12', *near[5:])], reads=[]) != []
    bare = by[('24BC', '0CA0')]
    assert bare[4] == 'ret' and check.listing_problems(pins={}, cited=[], prefix=[], callees=[bare], reads=[]) == []
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[(*cmp_[:6], 2)], reads=[]) != []


def test_a_changed_instruction_of_a_callee_whose_effect_a_stub_reproduces_is_found():
    reads = check.READ
    assert [r[3] for r in reads if r[2] in ('181E', '1822')] == ['mov word ptr [0xa51c], cx', 'mov word ptr [0xa51e], dx'] and len(reads) == 25
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[]) == []
    for i in (2, 3, 4, 9, 20):
        name, seg, address, text = reads[i]
        assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[], reads=[(name, seg, address, text + ' ')]) != [], address
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[], reads=[('seg_26C9_03.asm', '26C9', '181E', 'mov word ptr [0xa51e], cx')]) != []


def test_every_stub_of_the_oracle_has_its_return_pinned_and_the_model_pops_the_same():
    stubs = {(int(c[1], 16), int(c[5], 16)) for c in check.CALLEES}
    assert stubs == set(check.ORACLE.STUBS) and len(stubs) == 27
    assert {name: v[2] for name, v in ((v[0], v) for v in check.ORACLE.STUBS.values())} == check.MODEL.POPS
    assert {n: sorted(e[4]) for n, e in check.ORACLE.ENTRIES.items()} == {
        '1C96': ['24BC:1BE8'], '1CEC': ['24BC:1B83', '24BC:1B97', '24BC:1C96'], '1D87': ['26B8:00B2'], '1DDA': ['24BC:06BE', '24BC:19ED', '24BC:1D87', '26B8:00B2'],
        '1E4F': ['24BC:036D', '24BC:0D5F', '24BC:19ED', '24BC:1AB7', '26C9:07E5', '26C9:0878'], '1E8A': ['24BC:1991', '24BC:1E4F', '26B8:0094', '26C9:08A4', '26C9:0C44'],
        '1EEE': ['24BC:092B', '24BC:0CA0', '24BC:141F', '24BC:1485', '24BC:1A45', '24BC:1DDA', '26C9:0A12', '26C9:0B6D', '26C9:181A']}
    assert check.ORACLE.EFFECTS == check.MODEL.EFFECTS and check.MODEL.SNAP == {v[0]: v[4] for v in check.ORACLE.STUBS.values() if v[4]}


def test_the_routines_and_the_stubs_are_routines_of_the_listings_with_the_returns_the_oracle_gives():
    routines = listing.routines()
    for name, entry in check.ORACLE.ENTRIES.items():
        info = routines[(entry[0], int(name, 16))]
        assert info['returns'] == {'near': {'near'}, 'far': {'far'}}[entry[2]] and info['frame'] is True, name
    for (seg, off), stub in check.ORACLE.STUBS.items():
        assert routines[(seg, off)]['returns'] == {'far' if stub[3] else 'near'}, stub[0]


def test_no_stub_overwrites_an_instruction_of_the_routines_it_runs():
    """A stub writes `ret n` at its entry (three bytes at most): that must not be a byte of the routine it is a stub of."""
    image = check.ORACLE.image()
    for name in check.NAMES:
        entry = check.ORACLE.ENTRIES[name]
        cited = {entry[0] * 16 + int(a, 16) + k for _, a, _ in check.CITED for k in range(8) if entry[1] <= int(a, 16) <= entry[5] and entry[0] * 16 + int(a, 16) in image}
        for (seg, off), v in check.ORACLE.STUBS.items():
            if v[0] in entry[4]:
                assert not any(seg * 16 + off + i in cited for i in range(3)), (name, v[0])


def test_the_oracle_hooks_are_at_the_instructions_they_say():
    """The processor and video inputs of `1DDA` act at the `cmp ax, sp`, the `test ax, 0x3000` and the `cmp byte ptr es:[di - 0x100], 0x7a`."""
    texts = {a: t for n, a, t in check.CITED}
    assert {k: texts[f'{v[1]:04X}'] for k, v in check.ORACLE.HOOKS.items()} == {'cpu8086': 'cmp ax, sp', 'cpu286': 'test ax, 0x3000', 'novga': 'cmp byte ptr es:[di - 0x100], 0x7a'}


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
    state = check.build_state('1D87', (0,), check.call('1D87', (0,), ds={0xDE88: 9}, ss={0xFFD7: 7}, ax=0x1234, cx=0x0101)[2])
    assert state['ds'][0xDE88] == 9 and state['ss'][0xFFD7] == 7 and state['regs'] == {'AX': 0x1234, 'BX': 0xB0B1, 'CX': 0x0101, 'DX': 0xDEAD, 'SI': 0x5151, 'DI': 0xD1D1, 'ES': 0xE5E5, 'BP': 0x1357, 'DS': 0x2864} and state['regions'] == {}
    assert state['ds'][0xE0E0:0xE0E4] == check.ORACLE.initial_data()[0xE0E0:0xE0E4] and state['cpu'] == '386' and state['vga'] is True          # the screen pointer is set only for the routine that uses the region
    state = check.build_state('1DDA', (), check.call('1DDA', (), offsets={'screen': 0x1234}, screen={0x1235: 8}, cpu='8086', vga=False)[2])
    assert state['ds'][0xE0E0:0xE0E4] == (0x1234).to_bytes(2, 'little') + (0xA000).to_bytes(2, 'little') and state['regions']['screen'][0x1235] == 8 and sorted(state['regions']) == ['screen']
    assert state['cpu'] == '8086' and state['vga'] is False
    state = check.build_state('1C96', (0x5000, 4, 1, 2, 3, 4, 5), check.call('1C96', (0x5000, 4, 1, 2, 3, 4, 5), str={4: 3, 5: 0x41}, blank=True, ds={0xE0EE: 4})[2])
    assert state['ds'][0xE0EE] == 4 and state['ds'][0x1000] == 0 and state['regions']['str'][4] == 3 and sorted(state['regions']) == ['str']
    assert state['ss'][0xFFE2:0xFFF0] == b''.join(w.to_bytes(2, 'little') for w in (5, 4, 3, 2, 1, 4, 0x5000))          # the last word pushed is the lowest


def test_the_cases_are_the_same_every_time():
    a = check.boundary_cases()
    b = check.boundary_cases()
    assert repr(a) == repr(b) and len(a) > 1000
    assert repr(check.random_cases()) == repr(check.random_cases())


def case(prefix):
    return check.machine(*next(n for n in check.NAMED if n[0].startswith(prefix))[1:4])


def test_every_routine_returns_balanced():
    """The routines pop what their `ret n` pops: `1C96` 14 bytes (7 words), `1CEC` 12, `1D87` 2, the others nothing."""
    for name in check.NAMES:
        got = check.machine(*next(n for n in check.NAMED if n[1] == name)[1:4])
        assert got['balanced'] is True, name
    assert [check.ORACLE.ENTRIES[n][3] for n in check.NAMES] == [7, 6, 1, 0, 0, 0, 0]
    for address, text in (('1CE9', 'retf 0xe'), ('1D84', 'retf 0xc'), ('1DAC', 'retf 2'), ('1E4E', 'ret'), ('1E84', 'retf'), ('1ED4', 'retf'), ('1FBD', 'retf')):
        assert any(a == address and t == text for _, a, t in check.CITED), address


def changes(got, key):
    return dict(got['diff'].get(key, []))


def words(got, name):
    return [c for c in got['calls'] if c[0] == name]


def frame(got, low, high):
    return {a: v for a, v in changes(got, 'ss').items() if low <= a < high}


def test_the_named_answers_of_1c96():
    got = case('1C96: the string "HI"')
    assert got['value'] == [0x4321, 0x2864, 0, 0xDEAD, 0x13, 0x298, 0xA000, 0x2864, 0x1357] and got['balanced'] is True and got['diff'].get('ds') is None
    assert got['calls'] == [('24BC:1BE8', 0x0B00, 0x0340, 0x9000, 0xFF8A, 0x0B0F, 0x0B01, 0x10, 0xA000, 0x298)]          # y * 320 + x = 2 * 320 + 8 = 0x288, plus the offset 0x10
    assert changes(got, 'ss') == {0xFF8A: 2, 0xFF8B: 0x48, 0xFF8C: 0x49}          # the length 2 and "HI" in the frame (bp - 0x52)
    got = case('1C96: ... both words of the pointer 0')
    assert got['calls'] == [] and got['value'] == [0, 0x2864, 0, 0xDEAD, 0x13, 0xFF8D, 0x9000, 0x2864, 0x1357] and changes(got, 'ss') == {0xFF8A: 2, 0xFF8B: 0x48, 0xFF8C: 0x49}
    assert case('1C96: ... only the first word 0')['calls'][0][1:3] == (0x0B00, 0)
    got = case('1C96: ... only the second word 0')
    assert got['calls'][0][1:3] == (0, 0x0340) and got['calls'][0][5:7] == (0x030F, 0x0301)          # the high byte of AX is 0x03
    got = case('1C96: ... the empty string')
    assert changes(got, 'ss') == {0xFF8A: 0} and got['value'][4] == 0x11 and got['value'][5] == 0xFF8B and got['calls'] == []
    got = case('1C96: ... a string of 0x50')
    assert changes(got, 'ss')[0xFF8A] == 0x50 and len(changes(got, 'ss')) == 81 and got['value'][4] == 0x61 and got['value'][5] == 0x298
    got = case('1C96: ... a string of length 0x51')
    assert changes(got, 'ss')[0xFF8A] == 0x50 and len(changes(got, 'ss')) == 81 and 0xFFDB not in changes(got, 'ss') and got['value'][4] == 0x61          # the 0x50 characters only (the frame ends at 0xFFDB)
    got = case('1C96: ... the length 0x4F')
    assert changes(got, 'ss')[0xFF8A] == 0x4F and len(changes(got, 'ss')) == 80 and got['value'][4] == 0x60
    got = case('1C96: ... the length byte 0xFF')
    assert changes(got, 'ss')[0xFF8A] == 0x50 and got['value'][0] == 0 and got['value'][4] == 0x61 and got['value'][5] == 0xFFDB
    got = case('1C96: ... the string at the end of the segment')
    assert got['value'][4] == 2 and [changes(got, 'ss')[a] for a in range(0xFF8A, 0xFF90)] == [5, 0x57, 0x52, 0x41, 0x50, 0x21]          # the last offsets 0xFFFD, 0xFFFE, 0xFFFF and then 0, 1
    assert case('1C96: ... the string in the data segment')['value'][4] == 0x3005 and case('1C96: ... the string in the stack segment')['value'][4] == 0x3006
    got = case('1C96: ... the position y * 320 + x is cut')
    assert got['calls'][0][8:] == (0xB800, 0x8000) and got['value'][5] == 0x8000 and got['value'][6] == 0xB800
    assert case('1C96: ... a negative y')['calls'][0][9] == 0xFEF0
    assert case('1C96: ... the bytes a and b')['calls'][0][5:7] == (0x0B34, 0x0BCD)
    got = case('1C96: ... the entry\'s CX')
    assert got['value'][0] == 0 and got['value'][2] == 0 and got['calls'] == []


def test_the_named_answers_of_1cec():
    got = case('1CEC: a linear screen')
    assert got['calls'] == [('24BC:1C96', 0x9000, 0xFF8C, 0xBA0F, 0xBA01, 0x18, 0x28, 0x18)] and got['value'] == [0x4321, 0x2864, 0, 0xDEAD, 0x24, 0xFF8C, 0x9000, 0x2864, 0x1357]
    assert changes(got, 'ss') == {0xFF8C: 3, 0xFF8D: 0x41, 0xFF8E: 0x42, 0xFF8F: 0x43} and got['balanced'] is True
    assert case('1CEC: ... the mode byte 2')['calls'] == got['calls']
    assert case('1CEC: ... the mode byte 0x80')['calls'][0][6] == 0xFFF8          # 0xFFFF << 3 as a word
    got = case('1CEC: ... the empty string')
    assert got['calls'] == [] and got['value'][0] == 0x0102 and got['value'][5] == 0xFF8D and changes(got, 'ss') == {0xFF8C: 0}
    assert case('1CEC: ... a string longer than 0x50')['calls'][0][7] == 0x280
    assert case('1CEC: ... the column is multiplied by 8 as a word')['calls'][0][6] == 0
    got = case('1CEC: ... a planar screen (`DS:E0DE` = 0) with the font pointer')
    assert got['calls'] == [] and got['value'][0] == 0 and got['value'][5] == 0xFF90
    got = case('1CEC: ... planar, the font pointer 0B00:0340')
    assert got['calls'] == [('24BC:1B83', 2), ('24BC:1B97', 0x9000, 0xFF8C, 0x0B00, 0x0340, 0xA000, 0x0795, 0x50, 0x0708, 0x070F, 0x0701), ('24BC:1B83', 0)]          # 0x10 + 0x50 * 24 + 5 = 0x795
    assert got['value'] == [0x2222, 0x2864, 0, 0, 0x24, 0x0795, 0xA000, 0x2864, 0x1357]
    assert case('1CEC: ... planar, only the first word')['calls'][1][3:5] == (0x0B00, 0) and case('1CEC: ... planar, only the second word')['calls'][1][3:5] == (0, 0x0340)
    got = case('1CEC: ... planar, width 0x8000')
    assert got['value'][3] == 1 and got['value'][5] == 0 and got['calls'][1][6:] == (0, 0x8000, 0x8008, 0x800F, 0x8001)          # 0x7FF0 + 0x8010 wraps to 0
    got = case('1CEC: ... planar, the sum width * row + column is cut')
    assert got['value'][3] == 1 and got['value'][5] == 0x400F and got['calls'][1][8:] == (0x3F08, 0x3F0F, 0x3F01)
    got = case('1CEC: ... planar, the character height 0xFF')
    assert got['calls'][1][8:] == (0x01FF, 0x01CD, 0x0134)          # the high byte 0x01 of the sum 0x0161
    assert case('1CEC: ... the string in the data segment')['value'][4] == 0x3003 and case('1CEC: ... planar and the empty string')['value'][0] == 0xFFFF


def test_the_named_answers_of_1d87():
    got = case('1D87: the flag 0')
    assert got['calls'][0][:6] == ('26B8:00B2', 0x10, 0x9000, 0xFFD4, 0x1201, 0x6636) and got['value'] == [0x0246, 0xB0B1, 0xBABE, 0xDEAD, 0x5151, 0xFFD4, 0xE5E5, 0x2864, 0x1357] and got['balanced'] is True
    assert changes(got, 'ss') == {0xFFD4: 0x11, 0xFFD5: 0x11, 0xFFD6: 0x22, 0xFFD7: 0x22, 0xFFD8: 0x33, 0xFFD9: 0x33, 0xFFDA: 0x44, 0xFFDB: 0x44, 0xFFE6: 0x46, 0xFFE7: 2}          # the stub's record
    assert case('1D87: ... the flag 1')['calls'][0][4] == 0x1200 and case('1D87: ... the flag 0x100')['calls'][0][4] == 0x1201
    assert case('1D87: ... the flag 0x0101')['calls'][0][4] == 0x1200 and case('1D87: ... the flag 0xFF')['calls'][0][4] == 0x1200
    got = case('1D87: ... the stub answers a plain AX')
    assert got['value'][0] == 0x7777 and changes(got, 'ss') == {0xFFD4: 1, 0xFFD5: 0x12, 0xFFD6: 0x36}
    got = case('1D87: ... the interrupt\'s record is written back')
    assert got['value'][0] == 0x0A46 and changes(got, 'ss')[0xFFD4] == 1 and changes(got, 'ss')[0xFFE7] == 0x0A


def test_the_named_answers_of_1dda():
    got = case('1DDA: a 386 with VGA')
    assert [c[0] for c in got['calls']] == ['24BC:1D87', '26B8:00B2', '24BC:1D87', '24BC:19ED'] and got['calls'][0] == ('24BC:1D87', 0) and got['calls'][2] == ('24BC:1D87', 1)
    assert got['calls'][1][:5] == ('26B8:00B2', 0x10, 0x9000, 0xFFD8, 0x13) and got['value'] == [0x0801, 0xB0B1, 0xBABE, 0xDEAD, 0x5151, 0x1234, 0xA000, 0x2864, 0x1357] and got['balanced'] is True
    assert changes(got, 'screen') == {0x1134: 0x7A} and changes(got, 'ss')[0xFFD7] == 1 and changes(got, 'ss')[0xFFD8] == 0x13          # the flag byte and the AX of the record
    for prefix in ('1DDA: ... a 286', '1DDA: ... an 8086 ('):
        got = case(prefix)
        assert got['calls'][0] == ('24BC:06BE', 0x24BC, 0x1DAF) and len(got['calls']) == 5 and changes(got, 'ss')[0xFFD7] == 0 and changes(got, 'screen') == {0x1134: 0x7A}
    got = case('1DDA: ... without video memory')
    assert [c[0] for c in got['calls']] == ['24BC:1D87', '26B8:00B2', '24BC:19ED', '24BC:06BE', '24BC:1D87', '24BC:19ED'] and got['calls'][3] == ('24BC:06BE', 0x24BC, 0x1DCD)
    assert got['value'][0] == 0x0802 and got['value'][5] == 0x1DCD and changes(got, 'screen') == {0x1134: 0x85}
    got = case('1DDA: ... an 8086 without video memory')
    assert [c[0] for c in got['calls']].count('24BC:06BE') == 2 and got['calls'][0] == ('24BC:06BE', 0x24BC, 0x1DAF) and got['value'][0] == 0x0802
    assert changes(case('1DDA: ... the offset `DS:E0E0` 0x0010'), 'screen') == {0xFF10: 0x7A} and changes(case('1DDA: ... the offset 0x0100'), 'screen') == {0: 0x7A}
    assert 'screen' not in case('1DDA: ... the byte at that place was already 0x7A')['diff'] and changes(case('1DDA: ... the byte was 0x85'), 'screen') == {0x1134: 0x7A}
    assert case('1DDA: ... AX at the return')['value'][0] == 0x0801


def test_the_named_answers_of_1e4f_and_1e8a():
    got = case('1E4F: the string at `DS:DE30` is not empty')
    assert got['calls'] == [('24BC:1AB7',), ('24BC:19ED',), ('24BC:036D',), ('24BC:0D5F', 1, 1), ('26C9:0878', 0x2864, 0xDE30, 0), ('26C9:07E5', 0x2864, 0xFA26)]
    assert got['value'] == [0x1006, 0xB0B1, 0xBABE, 0xDEAD, 0x5151, 0xDE30, 0xE5E5, 0x2864, 0x1357] and got['diff'] == {} and got['balanced'] is True
    got = case('1E4F: ... the length byte 0')
    assert len(got['calls']) == 4 and got['value'][0] == 0x1004 and got['value'][5] == 0xD1D1
    assert len(case('1E4F: ... the length 1 is not empty')['calls']) == 6 and len(case('1E4F: ... the length 0xFF')['calls']) == 6
    got = case('1E8A: the timer flag `DS:A44A` is 1')
    assert got['calls'] == [('24BC:1991',), ('26B8:0094', 9, 0x5678, 0x1234), ('26C9:08A4', 1), ('26C9:0C44', 0x9000, 0xFEEA, 0x24BC, 0x1E85), ('24BC:1E4F',)]
    assert got['value'] == [0x9ABC, 0xB0B1, 0xBABE, 0xDEF0, 0x5151, 0x1E85, 0xE5E5, 0x2864, 0x1357] and changes(got, 'ds') == {0xA50C: 0xBC, 0xA50D: 0x9A, 0xA50E: 0xF0, 0xA50F: 0xDE} and got['balanced'] is True
    assert [c[0] for c in case('1E8A: ... the parameter is "BAMI"')['calls']] == ['24BC:1991', '26B8:0094', '26C9:08A4', '26C9:0C44']
    assert [c[0] for c in case('1E8A: ... the timer flag 0:')['calls']] == ['26B8:0094', '26C9:08A4', '26C9:0C44', '24BC:1E4F']
    assert case('1E8A: ... the timer flag 0x80')['calls'][0] == ('24BC:1991',)
    assert [c[0] for c in case('1E8A: ... the byte after the flag')['calls']] == ['26B8:0094', '26C9:08A4', '26C9:0C44']
    got = case('1E8A: ... the saved procedure nil')
    assert changes(got, 'ds') == {0xA50C: 0, 0xA50D: 0, 0xA50E: 0, 0xA50F: 0} and got['value'][0] == 0 and got['value'][3] == 0
    got = case('1E8A: ... the pair `DS:A50C:A50E` before')
    assert changes(got, 'ds') == {0xA50C: 0x11, 0xA50D: 0x11, 0xA50E: 0x22, 0xA50F: 0x22}


def dword(table, at):
    return table[at] | table[at + 1] << 8 | table[at + 2] << 16 | table[at + 3] << 24


def test_the_named_answers_of_1eee_and_the_seed_rule():
    got = case('1EEE: the initialisation')
    assert got['value'] == [0, 0xB0B1, 0xBABE, 0x24BC, 0x5151, 0xF918, 0xE5E5, 0x2864, 0x1357] and got['balanced'] is True and got['diff'].get('ss') is None
    assert got['calls'] == [('24BC:1485', 0x2864, 0xDE22, 0xFA0), ('26C9:181A',), ('24BC:141F',), ('26C9:0B6D', 0x9000, 0xFEEA, 0x2864, 0xE080, 0x44), ('26C9:0B6D', 0x24BC, 0x1ED5, 0x2864, 0xE0C5, 0xC),
                            ('26C9:0A12', 0x2864, 0xE080, 0x2864, 0xDFDC, 0x52), ('26C9:0B6D', 0x24BC, 0x1ED9, 0x2864, 0xDE30, 0x50), ('24BC:1DDA',), ('24BC:092B', 0x2864, 0xF918), ('24BC:0CA0',), ('24BC:1A45',)]
    ds = changes(got, 'ds')
    word = lambda at: ds[at] | ds[at + 1] << 8
    assert word(0xDE84) == 0xA51C and word(0xDE86) == 0x2864          # the seed pointer: DS:A51C
    assert word(0xA51C) == 0x0A1E and word(0xA51E) == 0x1D32          # the clock call's CX and DX: the seed word is hour * 256 + minute
    assert word(0xE0E0) == 0 and word(0xE0E2) == 0xA000 and word(0xDE26) == 0x6C and word(0xDE28) == 0x40 and word(0xE0DC) == 0x50 and ds[0xE0DA] == 1
    assert word(0xF920) == 0x5555 and word(0xF922) == 0x6666 and word(0xA50C) == 0x1E8A and word(0xA50E) == 0x24BC          # the old exit procedure saved, the new one installed
    assert all(word(at) == 0 for at in (0xE0EA, 0xE0EC, 0xE0EE, 0xE0F0))
    own = {a for a in ds if not 0xA51C <= a <= 0xA51F}
    assert len(own) == 31 and own == {*range(0xA50C, 0xA510), *range(0xDE26, 0xDE2A), *range(0xDE84, 0xDE88), 0xE0DA, 0xE0DC, 0xE0DD, *range(0xE0E0, 0xE0E4), *range(0xE0EA, 0xE0F2), *range(0xF920, 0xF924)}
    got = case('1EEE: ... another graphics segment')
    assert changes(got, 'ds')[0xE0E3] == 0xB8 and changes(got, 'ds')[0xDE28] == 0x23 and changes(got, 'ds')[0xDE29] == 1
    got = case('1EEE: ... the clock call answers a plain AX')
    assert not any(0xA51C <= a <= 0xA51F for a in changes(got, 'ds'))
    got = case('1EEE: ... the clock words 0xFFFF, 0')
    assert [changes(got, 'ds')[a] for a in range(0xA51C, 0xA520)] == [0xFF, 0xFF, 0, 0]
    got = case('1EEE: ... the old exit procedure nil')
    assert [changes(got, 'ds')[a] for a in range(0xF920, 0xF924)] == [0, 0, 0, 0]
    got = case('1EEE: ... `DS:E0DA` was 0')
    assert changes(got, 'ds')[0xE0DA] == 1 and 0xE0DB not in changes(got, 'ds')
    assert case('1EEE: ... AX and the stubs')['value'][0] == 0


def test_the_seed_pointer_is_the_one_the_generator_reads():
    """The listings: `1EEE` stores `DS:DE84` and `DE86` (the only absolute stores to them), the clock call `181A` stores `DS:A51C` and `A51E`, and `0CDC` steps the word the pointer points at."""
    import re
    stores = []
    for path in sorted(check.CODE.glob('seg_*.asm')):
        for line in path.read_text().splitlines():
            m = re.match(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*mov word ptr \[(0x(?:de84|de86|a51c|a51e))\], \w+', line)
            if m:
                stores.append((path.name, m.group(1), m.group(2)))
    assert stores == [('seg_24BC_04.asm', '1F24', '0xde84'), ('seg_24BC_04.asm', '1F27', '0xde86'), ('seg_26C9_03.asm', '181E', '0xa51c'), ('seg_26C9_03.asm', '1822', '0xa51e')]
    cited = {a: t for n, a, t in check.CITED}
    assert cited['1F1F'] == 'mov ax, 0xa51c' and cited['1F22'] == 'mov dx, ds' and cited['1F2B'] == 'call far 26C9:181A' and cited['1F87'] == 'mov ax, 0x1e8a'
    cmp_ = {a: t for n, s, a, t in check.READ}
    assert cmp_['181A'] == 'mov ah, 0x2c' and cmp_['181C'].startswith('int 0x21')
    mul = check.read_listing('seg_24BC_02.asm')
    assert '0CE7  BB BD 7A        mov bx, 0x7abd' in mul and '0CEC  05 0F 1B        add ax, 0x1b0f' in mul and '0CF6  42              inc dx' in mul and '0D05  C4 3E 84 DE     les di, ptr [0xde84]' in mul


# ---------------------------------------------------------------- the instructions the cases execute

def test_the_cases_execute_every_instruction():
    """The named, random and boundary calls together execute every instruction of the seven routines (none is dead code)."""
    assert check.comparison_problems() == []          # (the runs are cached: this runs them all once)
    assert check.coverage_problems() == [] and check.DEAD == {}
    cov = {name: check.coverage(name) for name in check.NAMES}
    assert {n: (v['instructions'], v['executed']) for n, v in cov.items()} == {'1C96': (39, 39), '1CEC': (70, 70), '1D87': (15, 15), '1DDA': (51, 51), '1E4F': (25, 25), '1E8A': (27, 27), '1EEE': (81, 81)}


def test_a_missing_instruction_or_an_extra_one_is_found():
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['1DDA'] = {**cov['1DDA'], 'missing': ['1DF6']}
    assert check.coverage_problems(cov) != []
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['1CEC'] = {**cov['1CEC'], 'missing': ['9000']}
    assert check.coverage_problems(cov) != []
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['1EEE'] = {**cov['1EEE'], 'instructions': 80}
    assert check.coverage_problems(cov) != []


def test_the_cases_reach_the_paths_the_oracle_inputs_make():
    """The three processors and both video outcomes are in the cases (the 8086 and 286 branches of `1DDA` are reached only through the oracle's inputs)."""
    cases = [c for c in check.random_cases() + check.boundary_cases() if c[0] == '1DDA']
    assert {(c[2]['cpu'], c[2]['vga']) for c in cases} == {(cpu, vga) for cpu in ('386', '286', '8086') for vga in (True, False)}
    assert {c[0] for c in check.random_cases() if c[0] in check.NAMES} == set(check.NAMES)


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    # the frame, the stack and the tables
    ('START = 0xFFF0', 'START = 0xFFF2'),
    ('DS_SEG = 0x2864 ', 'DS_SEG = 0x2865 '),
    ('SS_SEG = 0x9000 ', 'SS_SEG = 0x9001 '),
    ('CS_SEG = 0x24BC ', 'CS_SEG = 0x24BD '),
    ("SEGMENTS = {0x5000: 'str', 0xA000: 'screen'}", "SEGMENTS = {0x6000: 'str', 0xA000: 'screen'}"),
    ("'24BC:1BE8': 9,", "'24BC:1BE8': 8,"),
    ("'24BC:1B97': 10,", "'24BC:1B97': 9,"),
    ("'24BC:1C96': 7,", "'24BC:1C96': 6,"),
    ("'26C9:0B6D': 5,", "'26C9:0B6D': 4,"),
    ("'26C9:0878': 3,", "'26C9:0878': 2,"),
    ("'26C9:0C44': 4,", "'26C9:0C44': 3,"),
    ("'26C9:181A': ('TC', 'TD')", "'26C9:181A': ('TD', 'TC')"),
    ("KINDS = {'1DDA': 'near'}", "KINDS = {}"),
    ("            base = words[-1]\n", "            base = words[-2]\n"),
    ("                    zero[:] = [bool(value)]", "                    zero[:] = [not value]"),
    ("                    setw(ds, 0xA51C, value)", "                    setw(ds, 0xA51E, value)"),
    ("                    setw(ss, base + 0x12, value)", "                    setw(ss, base + 0x10, value)"),
    ("        reg['AX'] = answer & 0xFFFF\n\n    def done", "        reg['AX'] = answer & 0xFF\n\n    def done"),
    # the string copy
    ("        n = min(source[off], 0x50)", "        n = min(source[off], 0x51)"),
    ("        n = min(source[off], 0x50)", "        n = min(source[off], 0x4F)"),
    ("            ss[bp - 0x51 + k] = source[off + 1 + k & 0xFFFF]", "            ss[bp - 0x51 + k] = source[off + k & 0xFFFF]"),
    ("            ss[bp - 0x51 + k] = source[off + 1 + k & 0xFFFF]", "            ss[bp - 0x51 + k] = source[off + 1 + k]"),
    ("        reg['SI'] = off + 1 + n & 0xFFFF", "        reg['SI'] = off + n & 0xFFFF"),
    ("        reg['SI'] = off + 1 + n & 0xFFFF", "        reg['SI'] = off + 1 + n"),
    ("        reg['DI'] = bp - 0x52 + 1 + n", "        reg['DI'] = bp - 0x52 + n"),
    ("        reg['ES'] = SS_SEG\n        reg['BX'] = reg['DS']", "        reg['ES'] = reg['DS']\n        reg['BX'] = reg['DS']"),
    ("        reg['BX'] = reg['DS']\n", "        reg['BX'] = SS_SEG\n"),
    ("        reg['AX'] = reg['CX']\n        reg['CX'] = 0", "        reg['AX'] = reg['AX']\n        reg['CX'] = 0"),
    ("        reg['CX'] = 0\n        return n", "        reg['CX'] = n\n        return n"),
    # 1C96
    ("        reg['AX'] = word(ds, 0xE0EE) | word(ds, 0xE0F0)\n        if reg['AX'] == 0:\n            return done()\n        high", "        reg['AX'] = word(ds, 0xE0EE)\n        if reg['AX'] == 0:\n            return done()\n        high"),
    ("        reg['AX'] = word(ds, 0xE0EE) | word(ds, 0xE0F0)\n        if reg['AX'] == 0:\n            return done()\n        high", "        reg['AX'] = word(ds, 0xE0F0)\n        if reg['AX'] == 0:\n            return done()\n        high"),
    ("        reg['AX'] = word(ds, 0xE0EE) | word(ds, 0xE0F0)\n        if reg['AX'] == 0:\n            return done()\n        high", "        reg['AX'] = word(ds, 0xE0EE) & word(ds, 0xE0F0)\n        if reg['AX'] == 0:\n            return done()\n        high"),
    ("        high = reg['AX'] & 0xFF00\n        reg['ES'], reg['DI'] = word(ds, 0xE0F0), word(ds, 0xE0EE)", "        high = 0\n        reg['ES'], reg['DI'] = word(ds, 0xE0F0), word(ds, 0xE0EE)"),
    ("        reg['ES'], reg['DI'] = word(ds, 0xE0F0), word(ds, 0xE0EE)\n        push(reg['ES'], reg['DI'])\n        reg['DI'] = bp - 0x52", "        reg['ES'], reg['DI'] = word(ds, 0xE0EE), word(ds, 0xE0F0)\n        push(reg['ES'], reg['DI'])\n        reg['DI'] = bp - 0x52"),
    ("        reg['AX'] = high | a & 0xFF\n        push(reg['AX'])\n        reg['AX'] = high | b & 0xFF\n        push(reg['AX'], w)", "        reg['AX'] = high | b & 0xFF\n        push(reg['AX'])\n        reg['AX'] = high | a & 0xFF\n        push(reg['AX'], w)"),
    ("        reg['AX'] = high | a & 0xFF\n        push(reg['AX'])\n        reg['AX'] = high | b & 0xFF\n        push(reg['AX'], w)", "        reg['AX'] = high | a\n        push(reg['AX'])\n        reg['AX'] = high | b & 0xFF\n        push(reg['AX'], w)"),
    ("        reg['AX'] = high | a & 0xFF\n        push(reg['AX'])\n        reg['AX'] = high | b & 0xFF\n        push(reg['AX'], w)", "        reg['AX'] = high | a & 0xFF\n        push(reg['AX'])\n        reg['AX'] = high | b & 0xFF\n        push(reg['AX'], x)"),
    ("        reg['AX'] = y * 0x140 + x & 0xFFFF", "        reg['AX'] = x * 0x140 + y & 0xFFFF"),
    ("        reg['AX'] = y * 0x140 + x & 0xFFFF", "        reg['AX'] = y * 0x140 & 0xFFFF"),
    ("        reg['AX'] = y * 0x140 + x & 0xFFFF", "        reg['AX'] = y * 0x80 + x & 0xFFFF"),
    ("        reg['ES'], reg['DI'] = word(ds, 0xE0E2), word(ds, 0xE0E0) + reg['AX'] & 0xFFFF\n        push(reg['ES'], reg['DI'])\n        call(DRAW)", "        reg['ES'], reg['DI'] = word(ds, 0xE0E2), word(ds, 0xE0E0) + reg['AX']\n        push(reg['ES'], reg['DI'])\n        call(DRAW)"),
    ("        reg['ES'], reg['DI'] = word(ds, 0xE0E2), word(ds, 0xE0E0) + reg['AX'] & 0xFFFF\n        push(reg['ES'], reg['DI'])\n        call(DRAW)", "        reg['ES'], reg['DI'] = word(ds, 0xE0E0), word(ds, 0xE0E2) + reg['AX'] & 0xFFFF\n        push(reg['ES'], reg['DI'])\n        call(DRAW)"),
    # 1CEC
    ("        if n == 0:\n            return done()\n        if ds[0xE0DE]:", "        if n == 1:\n            return done()\n        if ds[0xE0DE]:"),
    ("        if ds[0xE0DE]:", "        if not ds[0xE0DE]:"),
    ("        if ds[0xE0DE]:", "        if ds[0xE0DF]:"),
    ("            push(reg['AX'], row)\n", "            push(reg['AX'], col)\n"),
    ("            reg['AX'] = col << 3 & 0xFFFF", "            reg['AX'] = col << 2 & 0xFFFF"),
    ("            reg['AX'] = n << 3\n", "            reg['AX'] = n << 2\n"),
    ("            high = reg['AX'] & 0xFF00\n            reg['AX'] = high | a & 0xFF\n            push(reg['AX'])\n            reg['AX'] = high | b & 0xFF\n            push(reg['AX'], row)", "            high = 0\n            reg['AX'] = high | a & 0xFF\n            push(reg['AX'])\n            reg['AX'] = high | b & 0xFF\n            push(reg['AX'], row)"),
    ("        reg['AX'] = word(ds, 0xE0EA) | word(ds, 0xE0EC)", "        reg['AX'] = word(ds, 0xE0EA)"),
    ("        reg['AX'] = word(ds, 0xE0EA) | word(ds, 0xE0EC)", "        reg['AX'] = word(ds, 0xE0EC)"),
    ("        push(2)\n        call(MODE)", "        push(1)\n        call(MODE)"),
    ("        reg['ES'], reg['DI'] = word(ds, 0xE0EC), word(ds, 0xE0EA)", "        reg['ES'], reg['DI'] = word(ds, 0xE0EA), word(ds, 0xE0EC)"),
    ("        product = word(ds, 0xE0DC) * row", "        product = word(ds, 0xE0DC) * col"),
    ("        reg['AX'], reg['DX'] = product & 0xFFFF, product >> 16", "        reg['AX'], reg['DX'] = product & 0xFFFF, 0"),
    ("        reg['AX'] = reg['AX'] + col & 0xFFFF", "        reg['AX'] = reg['AX'] + row & 0xFFFF"),
    ("        push(reg['ES'], reg['DI'], word(ds, 0xE0DC))", "        push(reg['ES'], reg['DI'], row)"),
    ("        reg['AX'] = high | ds[0xE0E8]", "        reg['AX'] = ds[0xE0E8]"),
    ("        reg['AX'] = high | ds[0xE0E8]", "        reg['AX'] = high | ds[0xE0E9]"),
    ("        push(reg['AX'])\n        call(BLIT)\n        push(0)", "        push(reg['AX'])\n        call(BLIT)\n        push(1)"),
    # 1D87
    ("(1 if ss[bp + 6] == 0 else 0)", "(1 if ss[bp + 6] != 0 else 0)"),
    ("(1 if ss[bp + 6] == 0 else 0)", "(1 if word(ss, bp + 6) == 0 else 0)"),
    ("        ss[bp - 0x12] = 0x36", "        ss[bp - 0x12] = 0x37"),
    ("        ss[bp - 0x13] = 0x12\n", "        ss[bp - 0x13] = 0x13\n"),
    ("        push(0x10, SS_SEG, bp - 0x14)\n        reg['DI'] = bp - 0x14", "        push(0x10, SS_SEG, bp - 0x13)\n        reg['DI'] = bp - 0x14"),
    # 1DDA
    ("        ss[bp - 0x15] = 1 if st['cpu'] == '386' else 0", "        ss[bp - 0x15] = 1 if st['cpu'] != '8086' else 0"),
    ("        ss[bp - 0x15] = 1 if st['cpu'] == '386' else 0", "        ss[bp - 0x15] = 1 if st['cpu'] != '286' else 0"),
    ("        if ss[bp - 0x15] == 0:", "        if ss[bp - 0x15] != 0:"),
    ("            push(CS_SEG, reg['DI'])\n            call(HALT)\n        push(0)", "            push(reg['DI'], CS_SEG)\n            call(HALT)\n        push(0)"),
    ("            reg['DI'] = 0x1DAF", "            reg['DI'] = 0x1DCD"),
    ("        setw(ss, bp - 0x14, 0x13)", "        setw(ss, bp - 0x14, 0x12)"),
    ("        reg['ES'], reg['DI'] = word(ds, 0xE0E2), word(ds, 0xE0E0)\n        cell", "        reg['ES'], reg['DI'] = word(ds, 0xE0E0), word(ds, 0xE0E2)\n        cell"),
    ("        cell[reg['DI'] - 0x100 & 0xFFFF] = ", "        cell[reg['DI'] + 0x100 & 0xFFFF] = "),
    ("        cell[reg['DI'] - 0x100 & 0xFFFF] = 0x7A if st['vga'] else 0x7A ^ 0xFF", "        cell[reg['DI'] - 0x100 & 0xFFFF] = 0x7A if st['vga'] else 0"),
    ("        cell[reg['DI'] - 0x100 & 0xFFFF] = 0x7A if st['vga'] else 0x7A ^ 0xFF", "        cell[reg['DI'] - 0x100 & 0xFFFF] = 0x7B if st['vga'] else 0x7A ^ 0xFF"),
    ("        if not st['vga']:\n            call(TEXT)", "        if st['vga']:\n            call(TEXT)"),
    ("            reg['DI'] = 0x1DCD", "            reg['DI'] = 0x1DAF"),
    ("        push(1)\n        call(REFRESH)\n        call(TEXT)", "        push(0)\n        call(REFRESH)\n        call(TEXT)"),
    # 1E4F
    ("        push(1, 1)\n        call(CURSOR)", "        push(0, 1)\n        call(CURSOR)"),
    ("        if ds[0xDE30]:", "        if ds[0xDE31]:"),
    ("        if ds[0xDE30]:", "        if word(ds, 0xDE30):"),
    ("            push(reg['DS'], reg['DI'], 0)\n            call(WRITE)", "            push(reg['DS'], reg['DI'], 1)\n            call(WRITE)"),
    ("            reg['DI'] = 0xFA26\n", "            reg['DI'] = 0xFA27\n"),
    ("            call(WRITE)\n            call(WRITELN)", "            call(WRITELN)\n            call(WRITE)"),
    ("        call(PALETTE)\n        call(TEXT)\n        call(CLEAR)", "        call(TEXT)\n        call(PALETTE)\n        call(CLEAR)"),
    # 1E8A
    ("        if ds[0xA44A]:", "        if ds[0xA44B]:"),
    ("        if ds[0xA44A]:", "        if word(ds, 0xA44A):"),
    ("        push(9, word(ds, 0xDEFC), word(ds, 0xDEFA))", "        push(9, word(ds, 0xDEFA), word(ds, 0xDEFC))"),
    ("        push(SS_SEG, reg['DI'], 1)", "        push(SS_SEG, reg['DI'], 0)"),
    ("        reg['DI'] = 0x1E85\n        push(CS_SEG, reg['DI'])", "        reg['DI'] = 0x1E86\n        push(CS_SEG, reg['DI'])"),
    ("        if not zero[0]:", "        if zero[0]:"),
    ("        reg['AX'], reg['DX'] = word(ds, 0xF920), word(ds, 0xF922)", "        reg['AX'], reg['DX'] = word(ds, 0xF922), word(ds, 0xF920)"),
    ("        setw(ds, 0xA50C, reg['AX'])\n        setw(ds, 0xA50E, reg['DX'])\n        return done()\n\n    def start", "        setw(ds, 0xA50C, reg['DX'])\n        setw(ds, 0xA50E, reg['AX'])\n        return done()\n\n    def start"),
    # 1EEE
    ("        push(reg['DS'], 0xDE22, 0xFA0)", "        push(reg['DS'], 0xDE22, 0xFA1)"),
    ("        push(reg['DS'], 0xDE22, 0xFA0)", "        push(reg['DS'], 0xDE24, 0xFA0)"),
    ("        reg['AX'], reg['DX'] = 0, word(ds, 0xA524)", "        reg['AX'], reg['DX'] = 0, word(ds, 0xA522)"),
    ("        setw(ds, 0xE0E0, reg['AX'])\n        setw(ds, 0xE0E2, reg['DX'])", "        setw(ds, 0xE0E0, reg['DX'])\n        setw(ds, 0xE0E2, reg['AX'])"),
    ("        reg['AX'], reg['DX'] = 0x6C, word(ds, 0xA522)", "        reg['AX'], reg['DX'] = 0x6D, word(ds, 0xA522)"),
    ("        reg['AX'], reg['DX'] = 0x6C, word(ds, 0xA522)", "        reg['AX'], reg['DX'] = 0x6C, word(ds, 0xA524)"),
    ("        setw(ds, 0xE0DC, 0x50)", "        setw(ds, 0xE0DC, 0x28)"),
    ("        reg['AX'], reg['DX'] = 0xA51C, reg['DS']", "        reg['AX'], reg['DX'] = 0xA51E, reg['DS']"),
    ("        reg['AX'], reg['DX'] = 0xA51C, reg['DS']", "        reg['AX'], reg['DX'] = 0xA51C, SS_SEG"),
    ("        setw(ds, 0xDE84, reg['AX'])\n        setw(ds, 0xDE86, reg['DX'])", "        setw(ds, 0xDE84, reg['DX'])\n        setw(ds, 0xDE86, reg['AX'])"),
    ("        push(SS_SEG, reg['DI'])\n        call(CURDIR)", "        push(reg['DS'], reg['DI'])\n        call(CURDIR)"),
    ("        push(reg['DS'], reg['DI'], 0x44)", "        push(reg['DS'], reg['DI'], 0x45)"),
    ("        push(CS_SEG, 0x1ED5, reg['DS'], reg['DI'], 0xC)", "        push(CS_SEG, 0x1ED5, reg['DS'], reg['DI'], 0xD)"),
    ("        push(CS_SEG, 0x1ED5, reg['DS'], reg['DI'], 0xC)", "        push(CS_SEG, 0x1ED9, reg['DS'], reg['DI'], 0xC)"),
    ("        push(reg['DS'], 0xE080, reg['DS'], reg['DI'], 0x52)", "        push(reg['DS'], 0xE080, reg['DS'], reg['DI'], 0x50)"),
    ("        push(CS_SEG, 0x1ED9, reg['DS'], reg['DI'], 0x50)", "        push(CS_SEG, 0x1ED5, reg['DS'], reg['DI'], 0x50)"),
    ("        reg['AX'], reg['DX'] = word(ds, 0xA50C), word(ds, 0xA50E)\n        setw(ds, 0xF920, reg['AX'])\n        setw(ds, 0xF922, reg['DX'])", "        reg['AX'], reg['DX'] = word(ds, 0xA50E), word(ds, 0xA50C)\n        setw(ds, 0xF920, reg['AX'])\n        setw(ds, 0xF922, reg['DX'])"),
    ("        reg['AX'], reg['DX'] = word(ds, 0xA50C), word(ds, 0xA50E)\n        setw(ds, 0xF920, reg['AX'])\n        setw(ds, 0xF922, reg['DX'])", "        reg['AX'], reg['DX'] = word(ds, 0xA50C), word(ds, 0xA50E)\n        setw(ds, 0xF922, reg['AX'])\n        setw(ds, 0xF920, reg['DX'])"),
    ("        reg['AX'], reg['DX'] = 0x1E8A, CS_SEG", "        reg['AX'], reg['DX'] = 0x1E8A, DS_SEG"),
    ("        reg['AX'], reg['DX'] = 0x1E8A, CS_SEG", "        reg['AX'], reg['DX'] = 0x1E8B, CS_SEG"),
    ("        push(reg['DS'], reg['DI'])\n        call(MOUSE)", "        push(reg['DI'], reg['DS'])\n        call(MOUSE)"),
    ("        setw(ds, 0xE0EE, reg['AX'])\n        setw(ds, 0xE0F0, reg['AX'])\n        ds[0xE0DA] = 1", "        setw(ds, 0xE0EE, reg['AX'])\n        ds[0xE0DA] = 1"),
    ("        setw(ds, 0xE0EA, reg['AX'])\n        setw(ds, 0xE0EC, reg['AX'])", "        setw(ds, 0xE0EA, reg['AX'])"),
    ("        ds[0xE0DA] = 1", "        ds[0xE0DA] = 0"),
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
