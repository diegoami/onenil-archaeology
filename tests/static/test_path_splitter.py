"""T256 (F251): the path splitter 24BC:14EE: the listing, the tables, the rule against the routine's machine code, the record."""
import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t256_check", ROOT / "runs/T256/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())
SMALL = [(p, 'C:\\ONENIL\\', 0, '') for p, d, n in check.CLAIMS] + check.random_paths(9, 150)


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing

def test_the_listing_holds_every_pinned_routine_and_cited_instruction():
    assert check.listing_problems() == []


@pytest.mark.parametrize('key', sorted(check.PINS))
def test_a_changed_routine_is_found(key):
    name = check.PINS[key][0]
    address = key[1]
    text = check.read_listing(name)
    lines = text.splitlines()
    head = next(i for i, l in enumerate(lines) if l.startswith(f'; ---- routine {key[0]}:{address}'))
    body = next(i for i in range(head + 1, len(lines)) if lines[i][:4].isalnum() and lines[i][4:6] == '  ')
    lines[body] = lines[body][:6] + ('00' if lines[body][6:8] != '00' else '01') + lines[body][8:]
    problems = check.listing_problems(read=lambda n: '\n'.join(lines) if n == name else check.read_listing(n))
    assert problems == [f'{key[0]}:{address} in {name} changed']


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('24BC', '9999'): ('seg_24BC_03.asm', '0', 1)}, cited=[]) == ['24BC:9999 is not in seg_24BC_03.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []
    assert check.listing_problems(pins={}, cited=[site]) == []


# ---------------------------------------------------------------- the tables

def test_the_tables_hold():
    assert check.data_problems() == []


def test_a_changed_set_is_found():
    got = bytearray(check.ORACLE.data_bytes(check.ORACLE.SET_AT, check.ORACLE.SET_AT + 32))
    got[5] ^= 0x08      # '+' joins the set
    problems = check.data_problems(set_bytes=bytes(got))
    assert len(problems) == 2 and 'changed' in problems[0] and "'+'" in problems[1] or '+' in problems[1]


def test_a_changed_string_is_found():
    problems = check.data_problems(strings={0x14E3: '/'})
    assert problems == ["the string at cs:14E3 is b'\\x01\\\\'"]


def test_a_default_extension_in_the_image_is_found():
    assert check.data_problems(ext_row=b'\x03') == ['the default extension (DS:A3F2) is not empty in the image']


def test_the_set_is_what_the_hex_says():
    assert check.ORACLE.data_bytes(0xA4AC, 0xA4CC).hex() == '00000000' 'fa67ff87ffffffd7ffffff6f00000000' + '00' * 12
    assert check.ORACLE.data_bytes(0xA3F0, 0xA3F3) == b'\x00\x01\x00'


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_claims_hold():
    assert check.claim_problems() == []


def test_a_wrong_claim_is_found():
    assert check.claim_problems(claims=[('abc', 'C:\\', 'ABC')]) != []
    assert check.claim_problems(claims=[('::a\\\\\\', 'C:\\', 'A')]) != []
    assert check.claim_problems(claims=[('abc', None, None)]) != []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("if ord(c) in VALID else ''", "if ord(c) in VALID or c == '/' else ''"),
    ("c.upper() if 'a' <= c <= 'z' else c", "c.upper()"),
    ("p = path[:80]", "p = path[:79]"),
    ("p = '*'  ", "p = '*.*'  "),
    ("n = p.find(':') + 1  ", "n = 0 + 0  "),
    ("directory = cwd  ", "directory = cwd[:5]  "),
    ("d = (cwd[:2] + d)[:80]", "d = cwd[:2] + d"),
    ("d = (cwd + d[2:])[:80]", "d = (cwd + d[2:])[:79]"),
    ("d = (cwd + d[2:])[:80]", "d = (cwd + d[2:])[:81]"),
    ("d = (d[:2] + '\\\\' + d[2:])[:80]", "d = d[:2] + d[2:]"),
    ("d = (d[:2] + '\\\\' + d[2:])[:80]", "d = (d[:2] + '\\\\' + d[2:])[:81]"),
    ("if d[0] == cwd[0]:", "if d[0] != cwd[0]:"),
    ("d = d.replace(':', '')", "d = d"),
    ("d = d[:1] + ':' + d[1:]", "d = d[:2] + ':' + d[2:]"),
    ("if d == before:", "if d != before:"),
    ("d = d[:i].rpartition('\\\\')[0] + d[i + 1:]", "d = d[:i + 1].rpartition('\\\\')[0] + d[i + 1:]"),
    ("d = d[:i].rpartition('\\\\')[0] + d[i + 1:]", "d = d[:i].rpartition('\\\\')[0] + d[i + 2:]"),
    ("d = d[:2] + d[3:]", "d = d[:3] + d[3:]"),
    ("d = d[:2] + d[3:]", "d = d[:2] + d[4:]"),
    ("elif n == 3:", "elif n == 4:"),
    ("if i < 0:", "if i > 0:"),
    ("directory = d.replace('*', '').replace('?', '')[:68]", "directory = d.replace('*', '')[:68]"),
    ("directory = d.replace('*', '').replace('?', '')[:68]", "directory = d.replace('*', '').replace('?', '')[:69]"),
    ("return directory, '*.*'", "return directory, '*'"),
    ("if '.' not in p and ext:", "if '.' not in p and not ext:"),
    ("p = p + '.' + ext", "p = p + ext"),
    ("if p == '*':", "if p == '*.':"),
    ("if p[0] == '.':", "if p[0] == '*':"),
    ("if p[-1] == '.' and not ext:", "if p[-1] == '.':"),
    ("stem[:8]", "stem[:7]"),
    ("stem[:8]", "stem[:9]"),
    ("(stem[:8] + p[len(stem):])[:12]", "(stem[:8] + p[len(stem):])[:11]"),
    ("if at(d, 2) != ':':", "if at(d, 2) == ':':"),
    ("if at(d, 3) != '\\\\':", "if at(d, 3) == '\\\\':"),
    ("p = p.replace(':', '')", "p = p"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new), cases=SMALL + check.random_paths(1, 400)) != []


def test_the_baseline_model_is_clean_on_the_small_set():
    assert check.comparison_problems(cases=SMALL) == []


# ---------------------------------------------------------------- the routine's own behaviour

def test_the_routine_never_returns_on_the_shortest_path_found():
    assert check.machine('::a\\\\\\', 'C:\\ONENIL\\') is None
    assert check.machine('::a\\\\', 'C:\\ONENIL\\') is not None
    with pytest.raises(check.MODEL.Hang):
        check.MODEL.split_path('::a\\\\\\', 'C:\\ONENIL\\', '', 0)


def test_the_stale_byte_decides_a_drive_and_a_name():
    assert check.stale_problems() == []


def test_the_model_with_the_games_state():
    cwd = 'C:\\ONENIL\\'
    split = lambda path: check.MODEL.split_path(path, cwd, '', 0)
    assert split('save') == (cwd, 'SAVE') == check.rule(check.MODEL, 'save', cwd)
    assert split('d:x') == ('D:\\', 'X') and split('c:x') == (cwd, 'X')      # the stale byte 0: not a backslash


def test_the_default_extension_is_used_when_there_is_one():
    assert check.machine('save', 'C:\\ONENIL\\', 0, 'DAT') == ('C:\\ONENIL\\', 'SAVE.DAT')
    assert check.machine('save', 'C:\\ONENIL\\', 0, '') == ('C:\\ONENIL\\', 'SAVE')
    assert check.machine('save.', 'C:\\ONENIL\\', 0, 'DAT') == ('C:\\ONENIL\\', 'SAVE.')
    assert check.machine('save.', 'C:\\ONENIL\\', 0, '') == ('C:\\ONENIL\\', 'SAVE.*')


def test_the_record_stores_what_the_routine_stores_in_its_82_bytes():
    r = check.ORACLE.Splitter().split('x\\y')
    assert r['sp_after'] == 0xFFF0 and (r['dir_len'], r['name_len']) == (len('C:\\ONENIL\\X\\'), 1)
    long = check.ORACLE.Splitter(cwd='C:\\' + 'D' * 60 + '\\').split('e' * 20 + '\\' + 'f' * 20)
    assert long['dir_len'] <= 68 and long['name_len'] <= 12


def test_a_long_path_is_cut_to_80_before_anything_else():
    path = 'a' * 100 + '\\x'
    assert check.machine(path, 'C:\\ONENIL\\') == check.machine(path[:80], 'C:\\ONENIL\\')


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    rec = copy.deepcopy(RECORD)
    rec['cases'][0]['result']['name'] = 'OTHER'
    assert len(check.record_problems(rec)) == 1
    rec = copy.deepcopy(RECORD)
    del rec['cases'][-1]
    assert check.record_problems(rec) == ['the record and the cases differ in number']


def test_the_record_holds_the_hang_and_the_stale_byte():
    hangs = [c for c in RECORD['cases'] if c['result'] == 'never returns']
    assert [c['path'] for c in hangs] == ['::a\\\\\\'] * 2
    d = {(c['path'], c['stale_byte']): c['result'] for c in RECORD['cases'] if c['cwd'] == 'C:\\ONENIL\\' and c['path'] == 'd:x'}
    assert d[('d:x', 0)]['dir'] == 'D:\\' and d[('d:x', 92)]['dir'] == 'D:'


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--check'], capture_output=True, text=True)
    assert out.returncode == 0 and out.stdout.startswith('T256 ok')
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout or 'never overwritten' in out.stdout
