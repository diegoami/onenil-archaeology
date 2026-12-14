"""T253 (F249): the DOS layer's call, number text and drive question, the report's table, and the File access denied bars of a read-only drive with the retry question."""
import copy
import hashlib
import importlib.util
import json
import shutil
import struct
import sys
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t253_check", ROOT / "runs/T253/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())
RUN = check.HERE / 'run-r0001'
CITED = {(f, a): t for f, a, t in check.CITED}


def line(name, addr):
    return CITED[(name, addr)]


# ---------------------------------------------------------------- the listing

def test_the_listing_holds_every_cited_instruction_and_string():
    assert check.listing_errors() == []
    assert len(CITED) == len(check.CITED) == 594
    assert {f for f, _, _ in check.CITED} == {'seg_0000_01.asm', 'seg_26B8_01.asm', 'seg_24BC_01.asm', 'seg_24BC_03.asm', 'seg_26C9_03.asm', 'seg_26C9_02.asm', 'seg_24BC_02.asm', 'seg_232A_01.asm', 'seg_232A_02.asm'}


def test_a_changed_instruction_string_or_table_entry_is_refused(monkeypatch):
    cited = list(check.CITED)
    for i in range(0, len(cited), 41):
        f, a, t = cited[i]
        monkeypatch.setattr(check, 'CITED', cited[:i] + [(f, a, t + ' ')] + cited[i + 1:])
        assert check.listing_errors() == [f'{f} {a}: {t} ']
    monkeypatch.setattr(check, 'CITED', cited)
    for addr in check.TEXTS:
        monkeypatch.setattr(check, 'TEXTS', {**check.TEXTS, addr: 'x'})
        assert check.listing_errors() == [f'seg_24BC_02.asm {addr:04X}: x'] + (['the report table'] if addr == 0x0D87 else [])
        monkeypatch.undo()
    for (name, addr) in check.OTHER_TEXTS:
        monkeypatch.setattr(check, 'OTHER_TEXTS', {**check.OTHER_TEXTS, (name, addr): 'x'})
        assert check.listing_errors() == [f'{name} {addr}: x']
        monkeypatch.undo()
    monkeypatch.setitem(check.DS, 0xA335, 15)
    assert check.listing_errors() == ['DS:A335']
    monkeypatch.undo()
    monkeypatch.setattr(check, 'TABLE', {**check.TABLE, 5: 'Access denied'})
    assert check.listing_errors() == ['the report table']
    monkeypatch.undo()
    monkeypatch.setattr(check, 'TABLE', {k: v for k, v in check.TABLE.items() if k != 5})
    assert check.listing_errors() == ['the report table']


def test_the_key_instructions_of_the_dos_call():
    assert line('seg_26B8_01.asm', '00AB') == 'mov al, 0x21' and line('seg_26B8_01.asm', '00AD') == 'push ax'                  # MsDos = Intr(0x21)
    assert line('seg_26B8_01.asm', '00BE') == 'mov byte ptr cs:[0xe2], al' and line('seg_26B8_01.asm', '00E1') == 'int 0'        # the operand of the int at 00E1 is patched
    assert line('seg_26B8_01.asm', '00E3') == 'pushf' and line('seg_26B8_01.asm', '00C9') == 'mov bx, ax'
    assert line('seg_26B8_01.asm', '00D2') == 'mov bp, ax' and line('seg_26B8_01.asm', '00D7') == 'mov di, ax' and line('seg_26B8_01.asm', '00DC') == 'mov es, ax'
    assert line('seg_26B8_01.asm', '00DE') == 'pop ds' and line('seg_26B8_01.asm', '00DF') == 'pop si' and line('seg_26B8_01.asm', '00E0') == 'pop ax'
    assert line('seg_26B8_01.asm', '010C') == 'retf 6'


def test_the_key_instructions_of_the_number_text_and_the_drive_question():
    assert line('seg_24BC_01.asm', '0815') == 'call far 26C9:190A' and line('seg_24BC_01.asm', '0826') == 'call far 26C9:0B6D' and line('seg_24BC_01.asm', '080C') == 'push 0'
    assert line('seg_24BC_01.asm', '0813') == 'push 0xf' and line('seg_24BC_01.asm', '082C') == 'retf 4'
    assert [line('seg_24BC_01.asm', a) for a in ('07D0', '07D4', '07D8', '07DC', '07E0')] == ['cmp al, 1', 'cmp al, 0x4e', 'cmp al, 0x59', 'cmp al, 0x6e', 'cmp al, 0x79']
    assert line('seg_24BC_01.asm', '07E8') == 'call far 26C9:1986' and line('seg_24BC_01.asm', '07ED') == 'cmp al, 0x59' and line('seg_24BC_01.asm', '07F3') == 'inc ax'
    assert line('seg_26C9_03.asm', '1829') == 'mov si, 0xa' and line('seg_26C9_03.asm', '184B') == 'add dl, 0x30'
    assert line('seg_26C9_03.asm', '192C') == 'cmp ax, dx' and line('seg_26C9_03.asm', '1932') == 'cmp cx, dx' and line('seg_26C9_03.asm', '1938') == 'cmp ax, cx'
    assert line('seg_24BC_02.asm', '0FAE') == 'mov di, 0xe77' and line('seg_24BC_02.asm', '0FC6') == 'call 0x802' and line('seg_24BC_02.asm', '0FC1') == 'xor dx, dx'
    assert line('seg_24BC_02.asm', '0EF3') == 'cmp ax, 5' and line('seg_24BC_02.asm', '0EF8') == 'mov di, 0xda1'
    assert line('seg_232A_01.asm', '0008') == 'enter 0x1014, 0' and line('seg_232A_01.asm', '005E') == 'enter 0x300, 0'


def test_the_constants():
    assert check.REGISTERS == ['ax', 'bx', 'cx', 'dx', 'bp', 'si', 'di', 'ds', 'es', 'flags'] and (check.INT_DOS, check.INT_AT) == (0x21, 0xE2)
    assert (check.MAX_TEXT, check.SILENT_CODES, check.NOT_FOUND, check.STRING_MAX, check.WIDTH, check.CODE_DENIED, check.DRIVE_ATTRIBUTE) == (0x50, (0, 1), 2, 15, 0, 5, 14)
    assert check.SCREENS == [0, 0, 1, 2, 3, 2, 3] and (check.CELL_W, check.CELL_H, check.BPP) == (9, 16, 3)
    assert len(check.TABLE) == 12 and check.report_table()[2] == ' not found' and set(check.report_table()) == set(check.TABLE) | {2}
    assert check.KEYS == [None, 'space', 'space', 'y', 'space', 'y', 'space'] and len(check.NAMES) == 7


# ---------------------------------------------------------------- the model

@pytest.mark.parametrize('value,width,maxlen,want', [
    (0, 0, 15, '0'), (5, 0, 15, '5'), (4, 0, 15, '4'), (65535, 0, 15, '65535'), (123456789, 0, 15, '123456789'), (-7, 0, 15, '-7'), (-2147483647, 0, 15, '-2147483647'),
    (42, 5, 15, '   42'), (42, 2, 15, '42'), (42, 1, 15, '42'), (42, 20, 15, ' ' * 13 + '42'), (-42, 5, 15, '  -42'),
    (123456, 0, 4, '1234'), (123456, 9, 4, '1234'), (7, 9, 4, '   7')])
def test_the_number_text_is_the_decimal_string_cut_and_padded(value, width, maxlen, want):
    assert check.str_long(value, width, maxlen) == want


def test_the_number_text_of_an_error_code():
    assert [check.number_text(c) for c in (4, 15, 0x98, 0xFFFF)] == ['4', '15', '152', '65535']


def test_the_text_of_each_code():
    assert check.error_text(5) == 'File access denied' and check.error_text(3) == 'Path not found' and check.error_text(0xA1) == 'Device read fault'
    assert check.error_text(2, 'SAVE1.95') == 'SAVE1.95 not found' and check.error_text(2, 'x' * 100) == 'x' * 0x50 + ' not found'
    assert check.error_text(0) is None and check.error_text(1) is None and check.error_text(5, report_flag=0) is None and check.error_text(2, 'a', 0) is None
    assert check.error_text(4) == 'Dos error 4' and check.error_text(0x97) == 'Dos error 151' and check.error_text(0x9B) == 'Dos error 155' and check.error_text(0xFFFF) == 'Dos error 65535'
    assert all(check.error_text(code) == text for code, text in check.TABLE.items())


def test_the_bar_row_is_error_and_the_text_cut():
    assert check.bar_row(5) == 'ERROR: File access denied' and check.bar_row(2, 'SAVE1.95') == 'ERROR: SAVE1.95 not found' and check.bar_row(0) is None
    assert check.bar_row(2, 'n' * 200) == ('ERROR: ' + 'n' * 200)[:0x50] and len(check.bar_row(2, 'n' * 200)) == 0x50


def test_the_question_row_is_centred_with_the_smaller_share_on_the_left():
    row = check.question_row('try again')
    assert row == '■' * 31 + ' try again? (Y/N) ' + '■' * 31 and len(row) == 80
    row = check.question_row('Do you want to load a saved game')
    assert row == '■' * 19 + ' Do you want to load a saved game? (Y/N) ' + '■' * 20 and len(row) == 80


def test_the_game_reads_the_font_and_then_the_palette_at_its_start(monkeypatch):
    assert check.startup_reads() == check.STARTUP_READS == ['1-0.tfn', '1-0.pal']
    assert line('seg_0000_01.asm', '000F') == 'call far 232A:12C0' and line('seg_232A_02.asm', '12EC') == 'call 8' and line('seg_232A_02.asm', '12EF') == 'call 0x5e'
    assert line('seg_232A_02.asm', '12B1') == 'call far 24BC:1389' and line('seg_24BC_03.asm', '13B3') == 'call 0x1341' and line('seg_24BC_03.asm', '1366') == 'push 0x3d02'
    assert line('seg_24BC_03.asm', '1369') == 'call 0x10a4'
    monkeypatch.setattr(check, 'STARTUP_READS', ['1-0.pal', '1-0.tfn'])
    assert check.listing_errors() == ['the start-up reads']


def test_the_drive_question_takes_escape_n_and_y_only():
    assert [check.drive_answer(k) for k in (0x59, 0x79)] == [1, 1] and [check.drive_answer(k) for k in (1, 0x4E, 0x6E)] == [0, 0, 0]
    assert all(check.drive_answer(k) is None for k in (0, 2, 0x20, 0x58, 0x5A, 0x78, 0x7A, 13, 0xFF))


def test_the_drive_question_is_the_message_and_the_key_hint():
    assert check.drive_row('Drive not ready : Retry disk access') == 'Drive not ready : Retry disk access? (Y/N)'
    assert check.drive_row('x' * 100) == 'x' * 0x50 and check.drive_row('x' * 70) == 'x' * 70 + '? (Y/N)' and check.drive_row('x' * 75) == 'x' * 75 + '? (Y/'
    assert check.drive_row('') == '? (Y/N)'


def test_the_retry_answer():
    assert check.retry_answer('y', 1) == 'again' and check.retry_answer('y', 0) == 'again'
    assert check.retry_answer('n', 1) == 'end' and check.retry_answer('n', 0) == 0


def png_of(width, height, pixels, mode=0):
    """A colour-type-2 PNG: `pixels(x, y)` gives the 3 bytes; every row filtered with `mode` (0 none, 1 sub, 2 up, 3 average, 4 paeth)."""
    rows = [b''.join(bytes(pixels(x, y)) for x in range(width)) for y in range(height)]
    raw, prev = b'', bytes(width * 3)
    for line in rows:
        out = bytearray()
        for x, v in enumerate(line):
            a = line[x - 3] if x >= 3 else 0
            b = prev[x]
            c = prev[x - 3] if x >= 3 else 0
            pred = [0, a, b, (a + b) >> 1, None][mode]
            if mode == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if pa <= pb and pa <= pc else b if pb <= pc else c
            out.append((v - pred) & 255)
        raw += bytes([mode]) + bytes(out)
        prev = line
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')


def noise(x, y):
    """Pixels that make every filter's predictor differ and tie."""
    v = (x * 2654435761 + y * 40503 + (x * y) * 97) & 0xFFFFFF
    return (v & 255, (v >> 8) & 255, (v >> 16) & 255) if (x + y) % 3 else (y * 5 % 256, y * 5 % 256, y * 5 % 256)


@pytest.mark.parametrize('mode', [0, 1, 2, 3, 4])
def test_the_png_reader_returns_the_pixels_of_every_filter(mode):
    rows = check.png_rows(png_of(40, 30, noise, mode))
    assert len(rows) == 30 and all(len(r) == 40 * 3 for r in rows)
    assert all(rows[y][x * 3:x * 3 + 3] == bytes(noise(x, y)) for y in range(30) for x in range(40))
    flat = lambda x, y: (200, 100, 50)
    rows = check.png_rows(png_of(10, 6, flat, mode))
    assert all(rows[y][x * 3:x * 3 + 3] == bytes(flat(x, y)) for y in range(6) for x in range(10))


@pytest.mark.parametrize('a,b,c', [(80, 110, 100), (120, 90, 100), (110, 80, 100), (90, 120, 100), (10, 200, 10), (200, 10, 10), (50, 50, 50), (0, 0, 0)])
def test_the_paeth_predictor_breaks_ties_in_the_order_left_up_upper_left(a, b, c):
    """A 2 x 2 image whose last pixel has the neighbours a (left), b (up) and c (upper left) of the case: the encoder's predictor is the PNG specification's."""
    pixels = {(0, 0): (c, c, c), (1, 0): (b, b, b), (0, 1): (a, a, a), (1, 1): (5, 6, 7)}
    rows = check.png_rows(png_of(2, 2, lambda x, y: pixels[(x, y)], 4))
    assert rows[1][3:6] == bytes((5, 6, 7)) and rows[1][0:3] == bytes((a, a, a)) and rows[0][3:6] == bytes((b, b, b))


def test_the_paeth_predictor_ties_are_those_of_the_specification():
    def predictor(a, b, c):
        p = a + b - c
        pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
        return a if pa <= pb and pa <= pc else b if pb <= pc else c
    assert [predictor(*t) for t in [(80, 110, 100), (120, 90, 100), (110, 80, 100), (90, 120, 100)]] == [80, 120, 80, 120]
    for a, b, c in [(80, 110, 100), (120, 90, 100), (110, 80, 100), (90, 120, 100)]:
        pixels = {(0, 0): (c,) * 3, (1, 0): (b,) * 3, (0, 1): (a,) * 3, (1, 1): (predictor(a, b, c),) * 3}
        data = png_of(2, 2, lambda x, y: pixels[(x, y)], 4)
        assert check.png_rows(data)[1][3:6] == bytes((predictor(a, b, c),) * 3)


def test_the_png_reader_refuses_what_it_does_not_read():
    good = png_of(2, 2, lambda x, y: (0, 0, 0))
    assert len(check.png_rows(good)) == 2
    for at, value in ((24, 16), (25, 6), (25, 3), (28, 1)):              # the bit depth, the colour type, the interlace
        data = bytearray(good)
        data[at] = value
        with pytest.raises(ValueError, match='^png$'):
            check.png_rows(bytes(data))


def test_the_differing_cells_are_those_of_the_changed_pixels():
    w, h = 18, 32                                                           # two cells wide, two cells high
    base = lambda x, y: (0, 0, 0)
    a = png_of(w, h, base)
    assert check.differing_cells(a, a) == set()
    assert check.differing_cells(a, png_of(w, h, lambda x, y: (1, 0, 0) if (x, y) == (10, 20) else (0, 0, 0))) == {(1, 1)}
    assert check.differing_cells(a, png_of(w, h, lambda x, y: (0, 0, 9) if (x, y) in ((0, 0), (8, 15), (9, 16)) else (0, 0, 0))) == {(0, 0), (1, 1)}
    assert check.differing_cells(a, png_of(9, h, base)) is None
    assert check.differing_cells(a, png_of(w, 16, base)) is None


def test_the_blinking_cells_are_the_key_letters_of_the_row():
    row = check.question_row('try again')
    assert check.blink_cells(row) == {(24, 44), (24, 45), (24, 46)}
    assert row[44:47] == 'Y/N'
    assert check.blink_cells(check.question_row('Do you want to load a saved game')) == {(24, 55), (24, 56), (24, 57)}
    assert check.blink_cells('ERROR: File access denied') == set()


# ---------------------------------------------------------------- the runs

def errors_of(rec, directory=RUN):
    return check.record_errors(rec, directory)


def mutated(run=None, **changes):
    rec = copy.deepcopy(RECORD)
    if run:
        rec['runs'][run].update(changes)
    else:
        rec.update(changes)
    return rec


def test_the_record_is_accepted():
    assert errors_of(RECORD) == []
    assert RECORD['task'] == 'T253' and sorted(RECORD['runs']) == ['run1', 'run2']
    assert [s['bottom'] for s in RECORD['runs']['run1']['steps']] == check.expected_rows()
    assert check.expected_rows()[0] == 'ERROR: File access denied' and check.expected_rows()[4] == check.expected_rows()[6]


def test_a_record_of_another_task_or_other_runs_is_refused():
    assert errors_of(mutated(task='T252')) == ['task']
    rec = mutated()
    del rec['runs']['run2']
    assert errors_of(rec) == ['the runs']


def test_a_wrong_bottom_row_step_or_end_is_refused():
    for run in ('run1', 'run2'):
        steps = copy.deepcopy(RECORD['runs'][run]['steps'])
        steps[3]['bottom'] = 'ERROR: Path not found'
        assert f'{run} step 3: the bottom row' in errors_of(mutated(run, steps=steps))
        steps = copy.deepcopy(RECORD['runs'][run]['steps'])
        steps[1]['key'] = 'Return'
        assert f'{run}: the steps' in errors_of(mutated(run, steps=steps))
        steps = copy.deepcopy(RECORD['runs'][run]['steps'])
        steps[2]['shot'] = 'x'
        assert f'{run}: the steps' in errors_of(mutated(run, steps=steps))
        assert f'{run}: the end' in errors_of(mutated(run, ended_with_code_0=False))
        assert f'{run}: the end' in errors_of(mutated(run, last_key='y'))
    assert 'the two runs differ' in errors_of(mutated('run2', save_sha256='0' * 64))


def test_a_screenshot_of_another_size_is_refused_whatever_its_digest(tmp_path):
    shutil.copytree(RUN, tmp_path / 'run')
    d = tmp_path / 'run'
    tiny = png_of(1, 1, lambda x, y: (0, 0, 0))
    rec = copy.deepcopy(RECORD)
    for run in ('run1', 'run2'):
        for shot in ('03-load-bar', '05-retry-bar'):
            (d / run / f'{shot}.png').write_bytes(tiny)
            rec['runs'][run]['steps'][check.NAMES.index(shot)]['sha256'] = hashlib.sha256(tiny).hexdigest()
    errs = errors_of(rec, d)
    assert {'run1/03-load-bar.png: the size', 'run2/03-load-bar.png: the size', 'run1/05-retry-bar.png: the size', 'run2/05-retry-bar.png: the size'} <= set(errs)
    assert check.png_size(tiny) == (1, 1) and check.png_size((RUN / 'run1' / '00-bar-1.png').read_bytes()) == check.SCREEN_SIZE == (720, 400)


def test_screens_that_cannot_be_compared_are_refused_in_either_branch(tmp_path, monkeypatch):
    shutil.copytree(RUN, tmp_path / 'run')
    d = tmp_path / 'run'
    tiny = png_of(1, 1, lambda x, y: (0, 0, 0))
    rec = copy.deepcopy(RECORD)
    monkeypatch.setattr(check, 'png_size', lambda data: check.SCREEN_SIZE)              # let the screens through to the pair checks
    for run in ('run1', 'run2'):
        (d / run / '03-load-bar.png').write_bytes(tiny)
        rec['runs'][run]['steps'][3]['sha256'] = hashlib.sha256(tiny).hexdigest()
    errs = errors_of(rec, d)
    assert '03-load-bar and 05-retry-bar: the screens cannot be compared' in errs                  # a pair that should be the same
    assert '00-bar-1 and 03-load-bar: the screens cannot be compared' in errs                      # a pair that should differ


def test_a_digest_that_is_not_the_files_is_refused():
    steps = copy.deepcopy(RECORD['runs']['run2']['steps'])
    steps[0]['sha256'] = '0' * 64
    assert 'run2/00-bar-1.png: digest' in errors_of(mutated('run2', steps=steps))


def test_screens_that_differ_or_repeat_against_the_model_are_refused(tmp_path):
    shutil.copytree(RUN, tmp_path / 'run')
    d = tmp_path / 'run'
    assert errors_of(RECORD, d) == []

    def put(run, shot, source_shot):
        data = (d / 'run1' / f'{source_shot}.png').read_bytes()
        (d / run / f'{shot}.png').write_bytes(data)
        rec = copy.deepcopy(RECORD)
        rec['runs'][run]['steps'][check.NAMES.index(shot)]['sha256'] = hashlib.sha256(data).hexdigest()
        return rec
    original = (d / 'run2' / '03-load-bar.png').read_bytes()
    rec = put('run2', '03-load-bar', '02-title')                         # another screen in the second run
    assert "03-load-bar: the two runs' screens differ outside the blinking letters" in errors_of(rec, d)
    (d / 'run2' / '03-load-bar.png').write_bytes(original)
    rec = put('run1', '05-retry-bar', '04-question')                     # the retry bar should be the load bar
    errs = errors_of(rec, d)
    assert '03-load-bar and 05-retry-bar: the screens should be the same' in errs
    shutil.rmtree(d)
    shutil.copytree(RUN, d)
    data = (d / 'run1' / '00-bar-1.png').read_bytes()                    # the second bar should be the first
    for shot in ('02-title',):
        rec = copy.deepcopy(RECORD)
        (d / 'run1' / f'{shot}.png').write_bytes(data)
        (d / 'run2' / f'{shot}.png').write_bytes(data)
        for run in ('run1', 'run2'):
            rec['runs'][run]['steps'][2]['sha256'] = hashlib.sha256(data).hexdigest()
        assert '00-bar-1 and 02-title: the screens should differ' in errors_of(rec, d)


def test_make_record_reads_two_directories(tmp_path):
    for n in (1, 2):
        d = tmp_path / f'run{n}'
        d.mkdir()
        (d / 'files.json').write_text(json.dumps(RECORD['runs'][f'run{n}']))
    assert check.make_record(tmp_path / 'run1', tmp_path / 'run2') == RECORD


def test_the_record_is_not_overwritten(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['check.py', '--record', 'a', 'b'])
    with pytest.raises(SystemExit, match='records are immutable'):
        check.main()


def test_the_checker_runs(monkeypatch, capsys):
    monkeypatch.setattr(sys, 'argv', ['check.py', '--check'])
    assert check.main() == 0
    out = capsys.readouterr().out
    assert 'listing ok: 594 cited instructions, 7 strings' in out and 'run ok' in out and 'two runs' in out


def test_the_checker_fails_when_the_record_is_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, 'argv', ['check.py', '--check'])
    monkeypatch.setattr(check, 'RECORD', tmp_path / 'absent.json')
    with pytest.raises(SystemExit, match='T253 FAILED: absent.json is missing'):
        check.main()


def test_the_checker_fails_on_a_changed_listing_or_a_wrong_record(monkeypatch, tmp_path):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(sys, 'argv', ['check.py', '--check'])
    monkeypatch.setattr(check, 'CITED', [(f, a, t + 'x')] + check.CITED[1:])
    with pytest.raises(SystemExit, match='listing'):
        check.main()
    monkeypatch.setattr(check, 'CITED', [(f, a, t)] + check.CITED[1:])
    bad = tmp_path / 'r.json'
    bad.write_text(json.dumps(mutated(task='T1')))
    monkeypatch.setattr(check, 'RECORD', bad)
    with pytest.raises(SystemExit, match='FAILED'):
        check.main()
