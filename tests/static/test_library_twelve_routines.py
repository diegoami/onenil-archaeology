"""T504 (F499): twelve routines of the library segment `24BC` read as machine code: `18FF` (the timer-tick handler, entered at its register saves `18F7`), `194F` (the timer vector), `197C` (the timer rate), `1991` (the timer reset),
`19A6` (the wait), `19ED` (the text mode), `1A45`, `1AB7` and `1AD5` (the palette set-up), `1B08`, `1B1C` and `1B30` (the VGA graphics controller and the screen fill): the listing, the rule against the routines' machine code,
the instructions executed, the record."""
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
spec = importlib.util.spec_from_file_location("t504_check", ROOT / "runs/T504/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
lspec = importlib.util.spec_from_file_location("t504_listing", ROOT / "runtime" / "emul" / "listing.py")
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
    return [check.random_case(rng, name) for name in check.NAMES for _ in range(40)] + [n[1:4] for n in check.NAMED] + boundary[::4] + [c for c in boundary if c[0] in ('18FF', '19A6', '1B30')][::2]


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
    assert check.listing_problems(pins={('24BC', '9999'): ('seg_24BC_03.asm', '0', 1)}, cited=[], prefix=[], callees=[]) == ['24BC:9999 is not in seg_24BC_03.asm']


@pytest.mark.parametrize('site', check.CITED[::13] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')], prefix=[], callees=[]) != []


def test_the_handlers_entry_is_pinned_and_a_changed_save_is_found():
    assert check.ENTRY_SAVES == ('seg_24BC_03.asm', '18F7', ['push ax', 'push bx', 'push cx', 'push dx', 'push si', 'push di', 'push ds', 'push es'])
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[]) == []
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[], entry=(check.ENTRY_SAVES[0], check.ENTRY_SAVES[1], ['push ax', 'push bx', 'push cx', 'push dx', 'push si', 'push di', 'push es', 'push ds'])) != []
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[], entry=(check.ENTRY_SAVES[0], '18F8', check.ENTRY_SAVES[2])) != []
    lines = check.read_listing('seg_24BC_03.asm').replace('18F7                  db 50 53 51 52 56 57 1E 06', '18F7                  db 50 53 51 52 56 57 06 1E')
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[], read=lambda n: lines) != []


def test_the_twelve_routines_are_pinned_whole():
    counts = {name: sum(1 for _, a, _ in check.CITED if check.ORACLE.ENTRIES[name][1] <= int(a, 16) <= check.ORACLE.ENTRIES[name][5]) for name in check.NAMES}
    assert counts == {'18FF': 31, '194F': 17, '197C': 10, '1991': 10, '19A6': 26, '19ED': 26, '1A45': 45, '1AB7': 11, '1AD5': 18, '1B08': 10, '1B1C': 10, '1B30': 36} and len(check.CITED) == 250
    assert {k[1]: v[2] for k, v in check.PINS.items()} == {'18FF': 36, '194F': 20, '197C': 11, '1991': 11, '19A6': 29, '19ED': 27, '1A45': 46, '1AB7': 12, '1AD5': 19, '1B08': 11, '1B1C': 11, '1B30': 39}      # (the lines of the routine's listing: the instructions and its data lines)


def test_a_stub_that_pops_what_the_return_does_not_is_found():
    by = {(c[1], c[5]): c for c in check.CALLEES}
    vec = by[('26B8', '0094')]
    assert vec[4] == 'retf 6' and check.listing_problems(pins={}, cited=[], prefix=[], callees=[vec]) == []
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[(*vec[:4], 'retf 4', *vec[5:])]) != []
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[(*vec[:4], 'ret 6', *vec[5:])]) != []
    none = by[('24BC', '0C58')]                          # no word: a bare `retf`
    assert none[4] == 'retf' and check.listing_problems(pins={}, cited=[], prefix=[], callees=[none]) == []
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[(*none[:4], 'retf 2', *none[5:])]) != []
    move = by[('24BC', '01C2')]
    assert move[4] == 'retf 0xa' and check.listing_problems(pins={}, cited=[], prefix=[], callees=[move]) == []
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[(*move[:4], 'retf 8', *move[5:])]) != []
    assert check.listing_problems(pins={}, cited=[], prefix=[], callees=[(*vec[:6], 2)]) != []


def test_every_stub_of_the_oracle_has_its_return_pinned_and_the_model_pops_the_same():
    stubs = {(int(c[1], 16), int(c[5], 16)) for c in check.CALLEES}
    assert stubs == set(check.ORACLE.STUBS) and len(stubs) == 7
    assert {name: v[2] for name, v in ((v[0], v) for v in check.ORACLE.STUBS.values())} == check.MODEL.POPS
    assert {n: sorted(e[4]) for n, e in check.ORACLE.ENTRIES.items()} == {
        '18FF': [], '194F': ['26B8:0094'], '197C': [], '1991': ['26B8:0094'], '19A6': ['24BC:0C58'], '19ED': ['24BC:0D5F', '26B8:00B2'], '1A45': ['24BC:01C2', '24BC:1AD5', '26B8:00B2'], '1AB7': ['26B8:00B2'],
        '1AD5': ['26B8:00B2'], '1B08': [], '1B1C': [], '1B30': ['24BC:0222']}
    assert check.ORACLE.EFFECTS == check.MODEL.EFFECTS and check.MODEL.SNAP == {v[0]: v[4] for v in check.ORACLE.STUBS.values() if v[4]}


def test_the_routines_and_the_stubs_are_routines_of_the_listings_with_the_returns_the_oracle_gives():
    routines = listing.routines()
    for name, entry in check.ORACLE.ENTRIES.items():
        info = routines[(entry[0], int(name, 16))]
        assert info['returns'] == {'handler': {'iret'}, 'near': {'near'}, 'far': {'far'}}[entry[2]] and info['frame'] is True, name
    assert int(check.ENTRY_SAVES[1], 16) == check.ORACLE.ENTRIES['18FF'][1]          # the oracle starts the handler at the first save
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
    state = check.build_state('1B1C', (0x1234,), check.call('1B1C', (0x1234,), ds={0xDE88: 9}, ss={0x8006: 7}, ax=0x1234)[2])
    assert state['ds'][0xDE88] == 9 and state['ss'][0x8006] == 7 and state['regs'] == {'AX': 0x1234, 'BX': 0xB0B1, 'CX': 0xBABE, 'DX': 0xDEAD, 'SI': 0x5151, 'DI': 0xD1D1, 'ES': 0xE5E5, 'BP': 0x1357, 'DS': 0x2864} and state['regions'] == {}
    assert state['ds'][0xDE26:0xDE2A] == (0x40).to_bytes(2, 'little') + (0x5000).to_bytes(2, 'little')
    state = check.build_state('18FF', (0x246, 0, 0x800), check.call('18FF', (0x246, 0, 0x800), offsets={'tick': 0x1234}, tick={0x1235: 8})[2])
    assert state['ds'][0xDE26:0xDE2A] == (0x1234).to_bytes(2, 'little') + (0x5000).to_bytes(2, 'little') and state['regions']['tick'][0x1235] == 8 and sorted(state['regions']) == ['tick']
    assert state['ss'][0xFFEA:0xFFF0] == b''.join(w.to_bytes(2, 'little') for w in (0x800, 0, 0x246)) and state['regs']['DS'] == 0x1234          # the last word pushed is the lowest: ip, cs, flags
    state = check.build_state('1B30', (1, 2, 3), check.call('1B30', (1, 2, 3), blank=True, ds={0xE0DE: 4})[2])
    assert state['ds'][0xE0DE] == 4 and state['ds'][0x1000] == 0 and state['regions'] == {}


def test_the_cases_are_the_same_every_time():
    a = check.boundary_cases()
    b = check.boundary_cases()
    assert repr(a) == repr(b) and len(a) > 800
    assert repr(check.random_cases()) == repr(check.random_cases())


def case(prefix):
    return check.machine(*next(n for n in check.NAMED if n[0].startswith(prefix))[1:4])


def test_every_routine_returns_balanced():
    """The routines pop what their `ret n` pops: `194F`, `197C`, `19A6`, `1B08` and `1B1C` 2 bytes (a word), `1AD5` 4 (a far pointer), `1B30` 6, the others nothing; the handler pops the interrupt's 6 bytes."""
    for name in check.NAMES:
        got = check.machine(*next(n for n in check.NAMED if n[1] == name and 'never' not in n[0] and 'answers end' not in n[0] and 'more answers' not in n[0] and 'wraps' not in n[0])[1:4])
        assert got['balanced'] is True, name
    assert [check.ORACLE.ENTRIES[n][3] for n in check.NAMES] == [3, 1, 1, 0, 1, 0, 0, 0, 2, 1, 1, 3]
    for address, text in (('194E', 'iret'), ('1979', 'ret 2'), ('198E', 'retf 2'), ('19A5', 'retf'), ('19EA', 'retf 2'), ('1A44', 'retf'), ('1AB6', 'retf'), ('1AD4', 'retf'), ('1B05', 'retf 4'), ('1B19', 'retf 2'),
                          ('1B2D', 'retf 2'), ('1B80', 'retf 6')):
        assert any(a == address and t == text for _, a, t in check.CITED), address


def changes(got, key):
    return dict(got['diff'].get(key, []))


def words(got, name):
    return [c for c in got['calls'] if c[0] == name]


def test_the_named_answers_of_the_timer_routines():
    saved = [0xBEEF, 0xB0B1, 0xBABE, 0xDEAD, 0x5151, 0xD1D1, 0x1234, 0xE5E5]
    got = case('18FF: the delay word 5')
    assert got['value'] == [0xBEEF, 0xB0B1, 0xBABE, 0xDEAD, 0x5151, 0xD1D1, 0xE5E5, 0x1234, 0x1357, 0x0246] and got['calls'] == [] and got['balanced'] is True
    assert changes(got, 'ds') == {0xA4CC: 8, 0xE0D8: 4} and changes(got, 'tick') == {0x40: 4}          # the clock 0x00020005 -> 0x00020004
    ss, junk = changes(got, 'ss'), check.ORACLE.junk_stack(5)          # (a byte the routine writes may be the junk's own: it is then not a change)

    def at(a):
        return ss.get(a, junk[a])
    assert [at(0xFFE8 - 2 * k) | at(0xFFE9 - 2 * k) << 8 for k in range(8)] == saved and at(0xFFD8) | at(0xFFD9) << 8 == 0x1357          # the eight saves from the top down (AX BX CX DX SI DI DS ES), then bp, below the three words of the interrupt
    got = case('18FF: ... the delay word 0 stays 0')
    assert 0xE0D8 not in changes(got, 'ds') and changes(got, 'ds') == {0xA4CC: 8}
    assert changes(case('18FF: ... the delay word 1 goes to 0'), 'ds')[0xE0D8] == 0
    assert changes(case('18FF: ... the delay word 0xFFFF'), 'ds')[0xE0D8] == 0xFE
    got = case('18FF: ... the phase 0x40')
    assert changes(got, 'ds')[0xA4CC] == 1 and got['diff'].get('tick') is None
    got = case('18FF: ... the phase 0x3F')
    assert changes(got, 'ds')[0xA4CC] == 0x40 and changes(got, 'tick') == {0x40: 4}
    assert changes(case('18FF: ... the phase 0x41'), 'ds')[0xA4CC] == 0x42
    assert changes(case('18FF: ... the phase 0 goes'), 'ds')[0xA4CC] == 1
    got = case('18FF: ... the phase 0xFFFF')
    assert changes(got, 'ds')[0xA4CC] == 0 and changes(got, 'ds')[0xA4CD] == 0
    assert case('18FF: ... the clock 0 is not positive')['diff'].get('tick') is None
    assert changes(case('18FF: ... the clock 1 goes to 0'), 'tick') == {0x40: 0}
    assert changes(case('18FF: ... the clock 0x00010000'), 'tick') == {0x40: 0xFF, 0x41: 0xFF, 0x42: 0}
    assert changes(case('18FF: ... the clock 0x7FFFFFFF'), 'tick') == {0x40: 0xFE}
    assert case('18FF: ... the clock 0x80000000')['diff'].get('tick') is None
    assert case('18FF: ... the clock 0xFFFFFFFF')['diff'].get('tick') is None
    assert changes(case('18FF: ... the clock 0x00008000'), 'tick') == {0x40: 0xFF, 0x41: 0x7F}
    assert case('18FF: ... the clock 0x80000001')['diff'].get('tick') is None
    assert changes(case('18FF: ... the clock at the end of the segment'), 'tick') == {0: 2, 0xFFFE: 0xFF, 0xFFFF: 0xFF}          # 0x00030000 - 1: the high word is at offset 0
    assert case('18FF: ... the flags word 0x0A97')['value'][9] == 0x0A97
    got = case('194F: the flag 1')
    assert got['value'] == [0x7777, 0xB0B1, 0xBABE, 0xDEAD, 0x5151, 0x18F7, 0xE5E5, 0x2864, 0x1357] and got['calls'] == [('26B8:0094', 0x1C, 0x24BC, 0x18F7)] and got['diff'] == {} and got['balanced'] is True
    got = case('194F: ... the flag 0:')
    assert got['calls'] == [('26B8:0094', 0x1C, 0x5678, 0x1234)] and got['value'][5] == 0xD1D1
    assert case('194F: ... the flag 0x100')['calls'] == [('26B8:0094', 0x1C, 0x5678, 0x1234)]
    assert case('194F: ... the flag 0x0101')['calls'] == [('26B8:0094', 0x1C, 0x24BC, 0x18F7)]
    assert case('194F: ... the flag 0xFF')['calls'] == [('26B8:0094', 0x1C, 0x24BC, 0x18F7)]
    got = case('197C: the word 0x4D3B')
    assert got['calls'] == [('OUT', 0x43, 0x36), ('OUT', 0x40, 0x3B), ('OUT', 0x40, 0x4D)] and got['value'][0] == 0xBE4D and got['diff'] == {}
    got = case('197C: ... the word 0xFFFF')
    assert got['calls'] == [('OUT', 0x43, 0x36), ('OUT', 0x40, 0xFF), ('OUT', 0x40, 0xFF)] and got['value'][0] == 0xBEFF
    got = case('197C: ... the word 0x0100')
    assert got['calls'][1:] == [('OUT', 0x40, 0), ('OUT', 0x40, 1)] and got['value'][0] == 0x1201
    got = case('1991: the timer is reset')
    assert got['calls'] == [('OUT', 0x43, 0x36), ('OUT', 0x40, 0xFF), ('OUT', 0x40, 0xFF), ('26B8:0094', 0x1C, 0x5678, 0x1234)] and changes(got, 'ds') == {0xE0DA: 1} and got['value'][0] == 0x7777
    got = case('1991: ... `DS:E0DA` was 0')
    assert changes(got, 'ds') == {0xE0DA: 1} and got['calls'][3] == ('26B8:0094', 0x1C, 0, 0)


def test_the_named_answers_of_the_wait():
    got = case('19A6: the wait of 1 * 18 * 1')
    assert got['calls'] == [('24BC:0C58',), ('24BC:0C58',)] and changes(got, 'tick') == {0x40: 119} and got['value'] == [0x77, 0xB0B1, 0xBABE, 0, 0x5151, 0x40, 0x5000, 0x2864, 0x1357]          # the target 118 is in the frame
    assert changes(got, 'ss') == {0xFFE4: 118, 0xFFE5: 0, 0xFFE6: 0, 0xFFE7: 0}
    got = case('19A6: ... a non-zero AL')
    assert got['calls'] == [('24BC:0C58',)] and got['value'][0] == 0x1201 and got['value'][3] == 0 and got['diff'].get('tick') is None
    got = case('19A6: ... AL = 0 with AH set')
    assert len(got['calls']) == 2 and got['value'][0] == 1
    got = case('19A6: ... the key after two rounds')
    assert len(got['calls']) == 3 and got['value'][0] == 0x55FF and changes(got, 'tick') == {0x40: 106}
    got = case('19A6: ... the clock equal to the target')
    assert len(got['calls']) == 2 and changes(got, 'tick') == {0x40: 119}
    got = case('19A6: ... the clock already above the target')
    assert len(got['calls']) == 1 and got['value'][0] == 0x65 and changes(got, 'ss')[0xFFE4] == 100
    assert case('19A6: ... the wait of 0 with the clock not moving')['value'] is None
    assert case('19A6: ... the wait needs more answers')['value'] is None
    got = case('19A6: ... the delay byte 3')
    assert changes(got, 'ss')[0xFFE4] == 84 and changes(got, 'ss')[0xFFE5] == 4 and got['value'][0] == 0x455          # 1000 + 108 = 0x454, then one more
    got = case('19A6: ... the delay byte 0')
    assert changes(got, 'ss')[0xFFE4] == 232 and len(got['calls']) == 2
    got = case('19A6: ... n * 18 is cut to a word')
    assert changes(got, 'ss')[0xFFE4] == 0x52 and got['value'][0] == 0x53
    got = case('19A6: ... and cut to a word again')
    assert changes(got, 'ss')[0xFFE4] == 0x22 and changes(got, 'ss')[0xFFE5] == 0xEE and got['value'][0] == 0xFF22          # 0xFFEE * 0xFF = 0xFEFF12 -> 0xFF12; + 0x10 = 0xFF22
    got = case('19A6: ... the clock near the end of the low word')
    assert changes(got, 'ss')[0xFFE4] == 2 and changes(got, 'ss')[0xFFE6] == 1 and got['value'][:4:3] == [3, 1]
    got = case('19A6: ... the target 0x7FFFFFF0')
    assert got['value'][0] == 0xFFF0 and got['value'][3] == 0x7FFF and changes(got, 'ss')[0xFFE7] == 0x80 and len(got['calls']) == 1
    got = case('19A6: ... the clock longword at the end of the segment')
    assert got['value'][5] == 0xFFFE and changes(got, 'tick')[0xFFFE] == 19
    assert case('19A6: ... the target wraps')['value'] is None


def test_the_named_answers_of_the_screen_routines():
    got = case('19ED: INT 10h with AX = 3')
    assert got['value'] == [0x4242, 0xB0B1, 0xBABE, 0xB800, 0x5151, 0xFFD6, 0xE5E5, 0x2864, 0x1357] and got['calls'][0][:5] == ('26B8:00B2', 0x10, 0x9000, 0xFFD6, 3) and got['calls'][1] == ('24BC:0D5F', 0x1A, 1)
    assert len(got['calls']) == 2 and len(got['diff']['ds']) == 18 and changes(got, 'ss') == {0xFFD6: 0, 0xFFD7: 3, 0xFFD8: 2, 0xFFD9: 1, 0xFFDA: 4, 0xFFDB: 3, 0xFFDC: 6, 0xFFDD: 5, 0xFFE8: 0x46, 0xFFE9: 0x0A}          # the stub's answer (0x0300, 0x0102, 0x0304, 0x0506, flags 0x0A46) in the record
    assert changes(case('19ED: ... the video segment 0 and 0xFFFF'), 'ds')[0xDE1D] == 0xFF and changes(case('19ED: ... the video segment 0 and 0xFFFF'), 'ds')[0xDE21] == 0xFF
    got = case('19ED: ... the data segment all zero')
    assert changes(got, 'ds') == {0xDE1D: 0xB8, 0xDE21: 0xB8, 0xDE82: 0x81, 0xDE83: 7, 0xE0DC: 0x50, 0xF872: 0x19, 0xF874: 0x19, 0xF876: 0x50}          # DE1A.. 0 and the rest of the words are 0 already
    got = case('1A45: three INT 10h calls')
    assert [c[4:] for c in words(got, '26B8:00B2')] == [(0x1002, 0x25FB, 0x6F4A, 0xA4CE), (0x1201, 0x2231, 0x3333, 0x4444), (0x1013, 0x0001, 0x8888, 0x9999)]          # BX of the second call: the stub's 0x2222 with BL = 0x31
    assert got['calls'][3:] == [('24BC:01C2', 0x2864, 0xA47C, 0x2864, 0xF575, 0x30), ('24BC:1AD5', 0x2864, 0xF575)] and got['value'][0] == 0x2468 and got['value'][5] == 0xF575
    got = case('1A45: ... the interrupt writes nothing')
    assert [c[4:5] for c in words(got, '26B8:00B2')] == [(0x1002,), (0x1201,), (0x1013,)] and words(got, '26B8:00B2')[0][7] == 0xA4CE
    got = case('1AB7: INT 10h with AX = 0x1200')
    assert got['calls'][0][4] == 0x1200 and got['calls'][0][5] & 0xFF == 0x31 and got['value'][5] == 0xFFD6 and got['value'][0] == 5
    assert case('1AB7: ... the interrupt answers a plain AX')['value'][0] == 0x3333
    got = case('1AD5: INT 10h with AX = 0x1012')
    assert got['calls'] == [('26B8:00B2', 0x10, 0x9000, 0xFFD2, 0x1012, 0, 0x10, 0xF578)] and got['value'] == [0x246, 0xB0B1, 0xBABE, 0xDEAD, 0x5151, 0xFFD2, 0x2864, 0x2864, 0x1357]
    got = case('1AD5: ... another pointer')
    assert got['calls'][0][4:] == (0x1012, 0, 0x10, 0xFFFF) and got['value'][6] == 0xA000 and got['value'][0] == 0x4444


def test_the_named_answers_of_the_graphics_controller_routines():
    got = case('1B08: port 0x3CE')
    assert got['calls'] == [('OUT', 0x3CE, 0), ('OUT', 0x3CF, 0x34)] and got['value'] == [0xAA34, 0xB0B1, 0xBABE, 0x3CF, 0x5151, 0xD1D1, 0xE5E5, 0x2864, 0x1357] and got['diff'] == {}
    assert case('1B08: ... the word 0xFF00')['calls'][1] == ('OUT', 0x3CF, 0)
    got = case('1B1C: port 0x3CE')
    assert got['calls'] == [('OUT', 0x3CE, 8), ('OUT', 0x3CF, 0x34)] and got['value'][0] == 0xAA34 and got['value'][3] == 0x3CF
    assert case('1B1C: ... the word 0xFFFF')['calls'][1] == ('OUT', 0x3CF, 0xFF)
    got = case('1B30: a linear screen')
    assert got['calls'] == [('24BC:0222', 0xA000, 0x10, 0x1F40, 0)] and got['value'] == [0x4321, 0xB0B1, 0xBABE, 0xDEAD, 0x5151, 0x10, 0xA000, 0x2864, 0x1357]
    assert case('1B30: ... from the row 2')['calls'] == [('24BC:0222', 0xA000, 0x10 + 640, 960, 0xFF)]
    got = case('1B30: ... the mode byte 0 is a planar screen')
    assert got['calls'] == [('OUT', 0x3CE, 8), ('OUT', 0x3CF, 0xFF), ('OUT', 0x3CE, 0), ('OUT', 0x3CF, 0xFF), ('24BC:0222', 0xA000, 0x10 + 2 * 0x50, 3 * 0x50, 0)] and got['value'][3] == 0
    got = case('1B30: ... planar: ports')
    assert got['calls'][3] == ('OUT', 0x3CF, 0x34) and got['calls'][4] == ('24BC:0222', 0xA000, 0xB0, 0xF0, 0)
    got = case('1B30: ... planar with the width 0x8000')
    assert got['calls'][4] == ('24BC:0222', 0xA000, 0x8010, 0x8000, 0) and got['value'][3] == 2          # 3 * 0x8000 = 0x18000 as an offset: 0x8000; 5 * 0x8000 = 0x28000: low 0x8000, high 2
    got = case('1B30: ... linear: the products are cut')
    assert got['calls'] == [('24BC:0222', 0xA000, 0x4010, 0x4000, 0x55)]
    assert case('1B30: ... the buffer offset wraps')['calls'] == [('24BC:0222', 0xB800, 0x130, 0x140, 0)]
    got = case('1B30: ... a linear screen with the mode byte 2')
    assert got['calls'] == [('24BC:0222', 0xA000, 0x10, 0x280, 3)]


def test_the_loops_that_the_answers_do_not_end_are_not_returns():
    """A wait whose answers end while the clock is not above the target does not return in the instructions it may take, and the model says so."""
    never = [n for n in check.NAMED if check.machine(*n[1:4])['value'] is None]
    assert [n[0][:4] for n in never] == ['19A6'] * 3
    for claim, name, args, spec in never:
        assert check.machine(name, args, spec)['value'] is None and check.compare(name, args, spec) is None, claim
    claim, name, args, spec = next(n for n in check.NAMED if n[0].startswith('19A6: ... the wait needs more answers'))
    assert check.machine(name, args, {**spec, 'script': {'24BC:0C58': [(0, 5), (0, 100)]}})['value'] is not None          # the same wait returns when the answers go on past the target


def test_the_cases_execute_every_instruction():
    """The named, random and boundary calls together execute every instruction of the twelve routines (none is dead code) and the handler's eight saves."""
    assert check.comparison_problems() == []          # (the runs are cached: this runs them all once)
    assert check.coverage_problems() == [] and check.DEAD == {}
    cov = {name: check.coverage(name) for name in check.NAMES}
    assert {n: (v['instructions'], v['executed']) for n, v in cov.items()} == {'18FF': (39, 39), '194F': (17, 17), '197C': (10, 10), '1991': (10, 10), '19A6': (26, 26), '19ED': (26, 26), '1A45': (45, 45), '1AB7': (11, 11),
                                                                              '1AD5': (18, 18), '1B08': (10, 10), '1B1C': (10, 10), '1B30': (36, 36)}


def test_a_missing_instruction_or_an_extra_one_is_found():
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['19A6'] = {**cov['19A6'], 'missing': ['19D6']}
    assert check.coverage_problems(cov) != []
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['1B30'] = {**cov['1B30'], 'missing': ['9000']}
    assert check.coverage_problems(cov) != []
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['18FF'] = {**cov['18FF'], 'instructions': 31}
    assert check.coverage_problems(cov) != []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    # the frame, the stack and the tables
    ('START = 0xFFF0', 'START = 0xFFF2'),
    ('DS_SEG = 0x2864 ', 'DS_SEG = 0x2865 '),
    ('SS_SEG = 0x9000 ', 'SS_SEG = 0x9001 '),
    ('CS_SEG = 0x24BC ', 'CS_SEG = 0x24BD '),
    ('TICK_AT = 0xDE26 ', 'TICK_AT = 0xDE2A '),
    ('VEC_OFF_AT, VEC_SEG_AT = 0xE0D4, 0xE0D6 ', 'VEC_OFF_AT, VEC_SEG_AT = 0xE0D6, 0xE0D4 '),
    ('COUNT_AT = 0xE0D8 ', 'COUNT_AT = 0xE0DA '),
    ('PHASE_AT = 0xA4CC ', 'PHASE_AT = 0xA4CE '),
    ('DELAY_AT = 0xE0DA ', 'DELAY_AT = 0xE0DB '),
    ('VIDEO_AT = 0xA528 ', 'VIDEO_AT = 0xA52A '),
    ('MODE_AT = 0xE0DE ', 'MODE_AT = 0xE0DF '),
    ('BUFFER_AT = 0xE0E0 ', 'BUFFER_AT = 0xE0E2 '),
    ('WIDTH_AT = 0xE0DC ', 'WIDTH_AT = 0xE0DE '),
    ("SEGMENTS = {0x5000: 'tick'}", "SEGMENTS = {0x6000: 'tick'}"),
    ("reg['AX'] = reg['AX'] >> 8 << 8 | value", "reg['AX'] = value"),
    ("reg['AX'] = answer & 0xFFFF", "reg['AX'] = answer & 0xFF"),
    ("'24BC:01C2': 5,", "'24BC:01C2': 4,"),
    # the handler 18FF
    ("            setw(ss, START - 6 - 2 - 2 * k, reg[r])", "            setw(ss, START - 6 - 4 - 2 * k, reg[r])"),
    ("for k, r in enumerate(('AX', 'BX', 'CX', 'DX', 'SI', 'DI', 'DS')):", "for k, r in enumerate(('BX', 'AX', 'CX', 'DX', 'SI', 'DI', 'DS')):"),
    ("setw(ss, START - 6 - 16, reg['ES'])", "setw(ss, START - 6 - 16, reg['DS'])"),
    ("regs.append(word(ss, START - 2))", "regs.append(word(ss, START - 4))"),
    ("        if count != 0:\n            setw(ds, COUNT_AT, count - 1)", "        if count != 0:\n            setw(ds, COUNT_AT, count + 1)"),
    ("        if count != 0:\n", "        if count > 1:\n"),
    ("        if phase == 0x40:", "        if phase >= 0x40:"),
    ("            setw(ds, PHASE_AT, 1)\n            return done()", "            setw(ds, PHASE_AT, 0)\n            return done()"),
    ("        setw(ds, PHASE_AT, phase + 1)", "        setw(ds, PHASE_AT, phase + 2)"),
    ("if high != 0 and high < 0x8000 or high == 0 and low != 0:", "if high != 0 or high == 0 and low != 0:"),
    ("if high != 0 and high < 0x8000 or high == 0 and low != 0:", "if high != 0 and high < 0x8000:"),
    ("if high != 0 and high < 0x8000 or high == 0 and low != 0:", "if high != 0 and high < 0x8000 or high == 0:"),
    ("if high != 0 and high < 0x8000 or high == 0 and low != 0:", "if high != 0 and high < 0x8000 or high == 0 and low > 0x7FFF:"),
    ("            setw(table, at + 2, total >> 16)\n        return done()\n\n    def vector", "            setw(table, at + 2, high)\n        return done()\n\n    def vector"),
    # 194F, 197C, 1991
    ("        if ss[bp + 4]:", "        if ss[bp + 5]:"),
    ("push(0x1C, CS_SEG, 0x18F7)", "push(0x1C, 0x18F7, CS_SEG)"),
    ("            reg['DI'] = 0x18F7\n", "            reg['DI'] = 0x18F8\n"),
    ("        else:\n            push(0x1C, word(ds, VEC_SEG_AT), word(ds, VEC_OFF_AT))", "        else:\n            push(0x1C, word(ds, VEC_OFF_AT), word(ds, VEC_SEG_AT))"),
    ("        out(0x43, 0x36)\n        out(0x40, ss[bp + 6])\n        out(0x40, ss[bp + 7])", "        out(0x43, 0x36)\n        out(0x40, ss[bp + 7])\n        out(0x40, ss[bp + 6])"),
    ("        out(0x43, 0x36)\n        out(0x40, ss[bp + 6])", "        out(0x43, 0x34)\n        out(0x40, ss[bp + 6])"),
    ("        set_al(ss[bp + 7])\n        return done()\n\n    def reset", "        set_al(ss[bp + 6])\n        return done()\n\n    def reset"),
    ("        out(0x40, 0xFF)\n        out(0x40, 0xFF)\n        push", "        out(0x40, 0xFF)\n        out(0x40, 0x7F)\n        push"),
    ("        out(0x40, 0xFF)\n        push(0x1C, word(ds, VEC_SEG_AT), word(ds, VEC_OFF_AT))", "        out(0x40, 0xFF)\n        push(0x1C, word(ds, VEC_OFF_AT), word(ds, VEC_SEG_AT))"),
    ("        ds[DELAY_AT] = 1", "        ds[DELAY_AT] = 0"),
    # 19A6
    ("scaled = arg(0) * 0x12 * ds[DELAY_AT] & 0xFFFF", "scaled = arg(0) * 0x12 * ds[DELAY_AT]"),
    ("scaled = arg(0) * 0x12 * ds[DELAY_AT] & 0xFFFF", "scaled = arg(0) * 0x12 * word(ds, DELAY_AT) & 0xFFFF"),
    ("scaled = arg(0) * 0x12 * ds[DELAY_AT] & 0xFFFF", "scaled = arg(0) * 0x12 * ds[DELAY_AT] & 0xFFFFF"),
    ("scaled = arg(0) * 0x12 * ds[DELAY_AT] & 0xFFFF", "scaled = arg(0) * 0x11 * ds[DELAY_AT] & 0xFFFF"),
    ("word(table, at + 2) + (total >> 16) & 0xFFFF", "word(table, at + 2) & 0xFFFF"),
    ("word(table, at + 2) + (total >> 16) & 0xFFFF", "word(table, at + 2) + (total >> 16)"),
    ("        setw(ss, bp - 4, target_low)\n        setw(ss, bp - 2, target_high)", "        setw(ss, bp - 2, target_low)\n        setw(ss, bp - 4, target_high)"),
    ("            if call(KEY) & 0xFF:", "            if call(KEY):"),
    ("            if above(reg['DX'], reg['AX'], target_high, target_low):", "            if (reg['DX'], reg['AX']) > (target_high, target_low):"),
    ("            if above(reg['DX'], reg['AX'], target_high, target_low):", "            if above(target_high, target_low, reg['DX'], reg['AX']):"),
    ("            reg['AX'], reg['DX'] = word(table, at), word(table, at + 2)", "            reg['AX'], reg['DX'] = word(table, at + 2), word(table, at)"),
    ("        reg['ES'], reg['DI'] = word(ds, TICK_AT + 2), at\n        total", "        reg['DI'] = at\n        total"),
    # 19ED, 1A45, 1AB7, 1AD5
    ("        setw(ss, local, 3)\n        push(0x10, SS_SEG, local)\n        call(INTR)\n        reg['DX']", "        setw(ss, local, 2)\n        push(0x10, SS_SEG, local)\n        call(INTR)\n        reg['DX']"),
    ("        push(0x1A, 1)\n        call(CURSOR)", "        push(1, 0x1A)\n        call(CURSOR)"),
    ("        setw(ds, 0xDE1E, 0)\n", ""),
    ("        setw(ds, 0xDE20, reg['DX'])", "        setw(ds, 0xDE20, 0)"),
    ("        setw(ds, 0xDE1C, reg['DX'])", "        setw(ds, 0xDE1C, reg['DX'] + 1)"),
    ("setw(ds, 0xDE82, 0x781)", "setw(ds, 0xDE82, 0x780)"),
    ("        setw(ds, WIDTH_AT, 0x50)\n        setw(ds, 0xF874, 0x19)", "        setw(ds, WIDTH_AT, 0x19)\n        setw(ds, 0xF874, 0x19)"),
    ("        setw(ds, 0xF876, 0x50)", "        setw(ds, 0xF876, 0x19)"),
    ("        setw(ss, bp - 0xE, 0xA4CE)", "        setw(ss, bp - 0xE, 0xA4CF)"),
    ("        setw(ss, bp - 4, DS_SEG)\n", "        setw(ss, bp - 4, SS_SEG)\n"),
    ("        ss[local] = 1\n", "        ss[local] = 2\n"),
    ("        ss[bp - 0x11] = 0\n", "        ss[bp - 0x11] = 1\n"),
    ("        push(DS_SEG, 0xA47C, DS_SEG, 0xF575, 0x30)", "        push(DS_SEG, 0xF575, DS_SEG, 0xA47C, 0x30)"),
    ("        reg['DI'] = 0xF575\n        push(DS_SEG, 0xF575)", "        reg['DI'] = 0xF575\n        push(SS_SEG, 0xF575)"),
    ("        ss[bp - 0x14] = 0\n        push(0x10, SS_SEG, bp - 0x14)", "        ss[bp - 0x14] = 1\n        push(0x10, SS_SEG, bp - 0x14)"),
    ("        reg['ES'] = arg(1)\n", "        reg['ES'] = arg(0)\n"),
    ("        setw(ss, bp - 0xE, arg(0))", "        setw(ss, bp - 0xE, arg(1))"),
    ("        setw(ss, bp - 0x10, 0x10)", "        setw(ss, bp - 0x10, 0x11)"),
    ("        ss[bp - 0x13] = 0x10\n        ss[bp - 0x14] = 0x12\n", "        ss[bp - 0x13] = 0x10\n        ss[bp - 0x14] = 0x13\n"),
    # 1B08, 1B1C, 1B30
    ("        out(0x3CE, index)\n        out(0x3CF, ss[bp + 6])", "        out(0x3CF, index)\n        out(0x3CE, ss[bp + 6])"),
    ("        reg['DX'] = 0x3CF\n", "        reg['DX'] = 0x3CE\n"),
    ("'1B08': lambda: graphics(0), '1B1C': lambda: graphics(8)", "'1B08': lambda: graphics(8), '1B1C': lambda: graphics(0)"),
    ("        if ds[MODE_AT]:", "        if not ds[MODE_AT]:"),
    ("            offset = word(ds, BUFFER_AT) + arg(2) * 0x140 & 0xFFFF", "            offset = word(ds, BUFFER_AT) + arg(1) * 0x140 & 0xFFFF"),
    ("            count = arg(1) * 0x140 & 0xFFFF", "            count = arg(2) * 0x140 & 0xFFFF"),
    ("            fill = arg(0)\n", "            fill = arg(0) & 0xFF\n"),
    ("            out(0x3CF, 0xFF)\n", "            out(0x3CF, 0x7F)\n"),
    ("            out(0x3CE, 8)\n            out(0x3CF, 0xFF)\n            out(0x3CE, 0)", "            out(0x3CE, 0)\n            out(0x3CF, 0xFF)\n            out(0x3CE, 8)"),
    ("            offset = word(ds, BUFFER_AT) + word(ds, WIDTH_AT) * arg(2) & 0xFFFF", "            offset = word(ds, BUFFER_AT) + word(ds, WIDTH_AT) * arg(2)"),
    ("            reg['DX'] = product >> 16", "            reg['DX'] = 0"),
    ("            fill = 0\n", "            fill = 1\n"),
    ("        push(reg['ES'], reg['DI'], count, fill)", "        push(reg['ES'], reg['DI'], fill, count)"),
    ("        reg['ES'], reg['DI'] = word(ds, BUFFER_AT + 2), offset", "        reg['ES'], reg['DI'] = word(ds, BUFFER_AT), offset"),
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
