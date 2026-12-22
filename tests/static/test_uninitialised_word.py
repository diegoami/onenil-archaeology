"""T549 (F544): the checker passes and a changed record or listing line is found."""
import copy
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('t549_check', ROOT / 'runs/T549/check.py')
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)

QUICK, WATCHED, FILL = (check.load(n) for n in ('quick-r0001.json', 'watched-r0001.json', 'fill-r0001.json'))


def test_the_check_passes():
    assert check.listing_problems() == []
    assert check.record_problems(QUICK, WATCHED, FILL) == []


def test_another_writer_is_found():
    quick = copy.deepcopy(QUICK)
    quick['writers'][0]['writer'] = '0AB9:8999'
    assert check.record_problems(quick, WATCHED, FILL)
    watched = copy.deepcopy(WATCHED)
    watched['writers'].pop()
    assert check.record_problems(QUICK, watched, FILL)


def test_another_segment_or_a_word_without_effect_is_found():
    quick = copy.deepcopy(QUICK)
    quick['d7c4_at_86E9_by_save']['league8'] += 1
    assert check.record_problems(quick, WATCHED, FILL)
    quick = copy.deepcopy(QUICK)
    quick['forced']['word_0']['week_image_equal'] = True
    assert check.record_problems(quick, WATCHED, FILL)


def test_a_fill_that_mattered_is_found():
    fill = copy.deepcopy(FILL)
    fill['words_that_differ'] = 1
    assert check.record_problems(QUICK, WATCHED, fill)


def test_a_changed_listing_line_is_found(monkeypatch):
    monkeypatch.setattr(check, 'CITED', check.CITED + [('seg_0AB9_03.asm', '1B34', 'add word ptr [bp - 4], 0x21')])
    assert check.listing_problems()
