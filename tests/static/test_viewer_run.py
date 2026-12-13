"""T245 (F241): the committed run of the seasonal history viewer: the record against its screenshots."""
import copy
import importlib.util
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t245_check", ROOT / "runs/T245/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())
RUN = check.HERE / RECORD['run']


def test_the_committed_run_matches_its_record():
    assert check.errors(RECORD, RUN) == []
    assert check.SHOTS == ['01-history-list.png', '02-viewer.png', '03-after-escape-1.png', '04-after-escape-2.png'] and check.SIZE == (720, 400)
    assert check.CRAFTED_WEEK == (144042, 0x39) and RECORD['crafted_save']['value'] == 0x39


def test_a_changed_digest_or_size_is_refused():
    rec = copy.deepcopy(RECORD)
    rec['shots']['02-viewer.png']['sha256'] = '0' * 64
    assert check.errors(rec, RUN) == ['02-viewer.png: digest']
    rec = copy.deepcopy(RECORD)
    rec['shots']['04-after-escape-2.png']['bytes'] += 1
    assert check.errors(rec, RUN) == ['04-after-escape-2.png: digest']


def test_a_wrong_list_of_screenshots_or_crafted_byte_is_refused():
    rec = copy.deepcopy(RECORD)
    del rec['shots']['03-after-escape-1.png']
    assert check.errors(rec, RUN) == ['the screenshots listed are not the four of the run']
    for key, value in (('week_byte_offset', 1), ('value', 0x3A)):
        rec = copy.deepcopy(RECORD)
        rec['crafted_save'][key] = value
        assert check.errors(rec, RUN) == ['crafted save']


def test_the_images_must_say_the_viewer_returns_to_the_list_and_the_menu(tmp_path):
    for name in check.SHOTS:
        shutil.copy(RUN / name, tmp_path / name)
    rec = copy.deepcopy(RECORD)
    (tmp_path / check.SHOTS[2]).write_bytes((RUN / check.SHOTS[1]).read_bytes())          # Escape leaves the viewer on the viewer
    rec['shots'][check.SHOTS[2]] = rec['shots'][check.SHOTS[1]]
    assert check.errors(rec, tmp_path) == ['the first Escape does not give the list again']
    shutil.copy(RUN / check.SHOTS[2], tmp_path / check.SHOTS[2])
    (tmp_path / check.SHOTS[3]).write_bytes((RUN / check.SHOTS[0]).read_bytes())          # the menu is the list again
    rec = copy.deepcopy(RECORD)
    rec['shots'][check.SHOTS[3]] = rec['shots'][check.SHOTS[0]]
    assert check.errors(rec, tmp_path) == ['the list, the viewer and the menu are not three images']


def test_a_file_that_is_not_a_png_of_the_size_is_refused(tmp_path):
    for name in check.SHOTS:
        shutil.copy(RUN / name, tmp_path / name)
    junk = b'not a png'
    (tmp_path / check.SHOTS[1]).write_bytes(junk)
    import hashlib
    rec = copy.deepcopy(RECORD)
    rec['shots'][check.SHOTS[1]] = dict(bytes=len(junk), sha256=hashlib.sha256(junk).hexdigest())
    assert check.errors(rec, tmp_path) == [f'{check.SHOTS[1]}: not a {check.SIZE} PNG']
    assert check.png_size(junk) is None and check.png_size((RUN / check.SHOTS[0]).read_bytes()) == (720, 400)
