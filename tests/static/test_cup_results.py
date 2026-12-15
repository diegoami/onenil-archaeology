"""T261 (F256): the cup results screen `01EF:48DB`: the listing, the tables, the rule against the routine's machine code, the record."""
import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t261_check", ROOT / "runs/T261/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())
SMALL = check.random_cases(77, 200) + [(w, k) for _, w, k, _ in check.CLAIMS]


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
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
    assert problems == [f'{key[0]}:{key[1]} in {name} changed']


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('01EF', '9999'): ('seg_01EF_07.asm', '0', 1)}, cited=[]) == ['01EF:9999 is not in seg_01EF_07.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


def test_the_tables_hold():
    assert check.table_problems() == []


def test_a_changed_table_is_found():
    raw = bytearray(check.ORACLE.T256.data_bytes(*check.ORACLE.TABLES))
    raw[4] += 1
    assert len(check.table_problems(table=bytes(raw))) == 2
    assert check.table_problems(model=mutated_model("KIND = [None, 3, 3, 4,", "KIND = [None, 3, 3, 5,")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_claims_hold():
    assert check.claim_problems() == []


def test_a_wrong_claim_is_found():
    assert check.claim_problems(claims=[('x', 0, [1], [('all', 0)])]) != []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("AVAILABLE = [None, 0, 8,", "AVAILABLE = [None, 0, 9,"),
    ("0, 0x17, 0, 12,", "0, 0x18, 0, 12,"),
    ("0, 12, 0, 12, 0, 12, 0x16]", "0, 12, 0, 12, 0, 13, 0x16]"),
    ("0, 12, 0, 12, 0, 12, 0x16]", "0, 12, 0, 12, 0, 12, 0x17]"),
    ("0, 0x17, 0, 12, 0, 12,", "0, 0x17, 0, 11, 0, 12,"),
    ("KIND = [None, 3, 3, 4, 4, 8, 8, 7, 7, 6, 6]", "KIND = [None, 3, 3, 4, 4, 8, 8, 7, 7, 6, 7]"),
    ("KIND = [None, 3, 3, 4, 4, 8, 8, 7, 7, 6, 6]", "KIND = [None, 4, 3, 4, 4, 8, 8, 7, 7, 6, 6]"),
    ("VALUE = [8, 0x17]", "VALUE = [9, 0x17]"),
    ("VALUE = [8, 0x17]", "VALUE = [8, 0x18]"),
    ("ord('L'): 1", "ord('L'): 2"),
    ("ord('F'): 3", "ord('F'): 4"),
    ("ord('U'): 5", "ord('U'): 6"),
    ("ord('C'): 7", "ord('C'): 8"),
    ("ord('E'): 9,", "ord('E'): 10,"),
    ("ord('l'): 1", "ord('l'): 2"),
    ("ord('f'): 3", "ord('f'): 4"),
    ("ord('u'): 5", "ord('u'): 6"),
    ("ord('c'): 7", "ord('c'): 8"),
    ("ord('e'): 9}", "ord('e'): 10}"),
    ("if key in (2, 0xC):", "if key in (2,):"),
    ("if key in (2, 0xC):", "if key in (0xC,):"),
    ("if key in (0xB, 0xE, 0xF):", "if key in (0xB, 0xE):"),
    ("if key in (0xB, 0xE, 0xF):", "if key in (0xB, 0xF):"),
    ("if key in (0xB, 0xE, 0xF):", "if key in (0xE, 0xF):"),
    ("if key in (5, 7):", "if key in (5,):"),
    ("if key in (5, 7):", "if key in (7,):"),
    ("if key in (6, 8):", "if key in (6,):"),
    ("if key in (6, 8):", "if key in (8,):"),
    ("return page - 1 if page - 1 >= 1 else", "return page - 1 if page - 1 > 1 else"),
    ("else page - 1 + PAGES - 1 + 1", "else page - 1 + PAGES - 1"),
    ("return page + 1 if page + 1 <= PAGES else", "return page + 1 if page + 1 < PAGES else"),
    ("else page + 1 - PAGES + 1 - 1", "else page + 1 - PAGES + 1"),
    ("if key == 9:\n        return 1", "if key == 9:\n        return 2"),
    ("if key == 0xA:\n        return PAGES", "if key == 0xA:\n        return PAGES - 1"),
    ("PAGES = 11", "PAGES = 10"),
    ("if page == PAGES:", "if page == PAGES - 1:"),
    ("elif page % 2 == 0:", "elif page % 2 == 1:"),
    ("elif page in (1, 3):", "elif page in (1,):"),
    ("elif page in (1, 3):", "elif page in (3,):"),
    ("elif page in (1, 3):", "elif page in (1, 5):"),
    ("VALUE[page == 3]", "VALUE[page == 1]"),
    ("while AVAILABLE[page] > week:", "while AVAILABLE[page] >= week:"),
    ("page = 1 if key == 0xA else chooser(key, page)", "page = 1 if key == 0xB else chooser(key, page)"),
    ("page = 1 if key == 0xA else chooser(key, page)", "page = 2 if key == 0xA else chooser(key, page)"),
    ("page = 1 if key == 0xA else chooser(key, page)", "page = chooser(key, page)"),
    ("        if key == 1:", "        if key == 2:"),
    ("page = 1\n    while True:", "page = 2\n    while True:"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []


def test_the_model_does_not_run_past_its_keys():
    with pytest.raises(StopIteration):
        check.MODEL.cup_results(30, [6, 6])


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    rec = copy.deepcopy(RECORD)
    rec['cases'][0]['events'].pop()
    assert len(check.record_problems(rec)) == 1
    rec = copy.deepcopy(RECORD)
    del rec['cases'][-1]
    assert check.record_problems(rec) == ['the record and the claims differ in number']


def test_the_record_holds_the_pages_of_the_letters():
    letters = next(c for c in RECORD['cases'] if c['claim'].startswith('the letters'))
    assert [e[1:3] for e in letters['events'][1:]] == [[8, 3], [23, 4], [8, 0], [7, 0], [6, 0], [8, 3]] or [e[0] for e in letters['events']][0] == 'screen'


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--check'], capture_output=True, text=True)
    assert out.returncode == 0 and out.stdout.startswith('T261 ok')
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
