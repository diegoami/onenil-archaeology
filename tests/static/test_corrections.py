"""T360 (F355): the corrections of onenil's lanes read against the listing: the routines, the cited instructions, the verdicts' record."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t360_check", ROOT / "runs/T360/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def test_the_listing_holds_every_routine_and_cited_instruction():
    assert check.listing_problems() == []


def test_the_ten_items_are_nine_confirmed_and_one_open():
    assert [i[4] for i in check.ITEMS].count('confirmed') == 9
    assert [i[4] for i in check.ITEMS if i[4] != 'confirmed'] == ['open']
    assert [i[0] for i in check.ITEMS] == [f'C{k}' for k in range(1, 11)]


@pytest.mark.parametrize('item', check.ITEMS, ids=lambda i: i[0])
def test_a_missing_instruction_is_found(item):
    name, address = item[5][0]
    problems = check.listing_problems(routines=[], items=[item], read=lambda n: '' if n == name else check.read_listing(n))
    assert any(f'{item[0]}:' in p for p in problems)


@pytest.mark.parametrize('routine', check.ROUTINES, ids=lambda r: f'{r[1]}:{r[2]}')
def test_a_missing_routine_is_found(routine):
    name, seg, address = routine
    problems = check.listing_problems(routines=[routine], items=[], read=lambda n: '' if n == name else check.read_listing(n))
    assert problems == [f'{seg}:{address} is not in {name}']


def test_a_changed_instruction_text_is_found_in_the_record():
    def read(name):
        text = check.read_listing(name)
        return text.replace('cmp byte ptr [bp + 6], 1', 'cmp byte ptr [bp + 6], 2') if name == 'seg_1998_02.asm' else text
    assert any('C2' in p for p in check.record_problems(read=read))


def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    bad = json.loads(json.dumps(RECORD))
    bad['items'][0]['verdict'] = 'refuted'
    assert check.record_problems(record=bad) != []
    bad = json.loads(json.dumps(RECORD))
    bad['items'].pop()
    assert any('number' in p for p in check.record_problems(record=bad))


def test_the_check_script_passes_and_refuses_to_overwrite():
    run = subprocess.run([sys.executable, '-B', str(ROOT / 'runs/T360/check.py'), '--check'], capture_output=True, text=True)
    assert run.returncode == 0 and 'T360 ok' in run.stdout
    again = subprocess.run([sys.executable, '-B', str(ROOT / 'runs/T360/check.py'), '--record'], capture_output=True, text=True)
    assert again.returncode == 1 and 'never overwritten' in again.stdout
