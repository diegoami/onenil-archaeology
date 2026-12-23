"""T531 (F526): the reading census: the record's table and totals agree, and derive again from the commits it names when the clone has them."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t531_census", ROOT / "runs/T531/census.py")
census = importlib.util.module_from_spec(spec)
spec.loader.exec_module(census)


def test_the_record_is_consistent():
    assert census.internal_problems() == []
    meta = json.loads(census.META.read_text())
    assert meta['routines'] == sum(n for n, _ in meta['classes'].values())
    assert meta['instructions'] == sum(i for _, i in meta['classes'].values())


def test_the_record_derives_from_its_commits():
    assert census.check() == 0


def test_the_classes_of_a_small_program():
    files = {
        'static/1-0-exe/code/seg_0AB9_01.asm': '; ---- routine 0AB9:0000  (found by: call)\n0000  C3              ret\n; ---- routine 0AB9:0001  (found by: call)\n0001  90              nop\n0002  C3              ret\n',
        'runs/T1/check.py': "import unicorn\nCITED = [\n ('seg_0AB9_01.asm', '0000', 'ret'),\n]\n",
        'findings/F1.md': 'It reads `0AB9:0001` (`seg_0AB9_01.asm` 0001-0002).\n',
        'static/1-0-exe/week-graph.tsv': '', 'static/1-0-exe/calls.tsv': '0AB9:0001\t0AB9:0000\t1\n'}
    rows = {r['routine']: r for r in census.derive(files)}
    assert rows['0AB9:0000']['class'] == 'machine' and rows['0AB9:0001']['class'] == 'covered'
