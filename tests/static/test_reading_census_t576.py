"""T576 (F571): the second reading census: the table follows from the executed record and the listings, and the mapping of a trace is right on a small program."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t576_census", ROOT / "runs/T576/census.py")
census = importlib.util.module_from_spec(spec)
spec.loader.exec_module(census)


def test_the_record_is_consistent():
    assert census.check() == 0


def test_the_ranges_and_statuses():
    order = [0, 1, 2, 5]
    assert census.ranges({0, 1, 5}, order) == '0000-0001 0005'
    assert census.offsets_of('0000-0001 0005', order) == {0, 1, 5}
    assert [census.status(g, order) for g in (set(), {0}, {0, 1}, set(order))] == ['none', 'stub', 'partial', 'run']


def test_a_trace_maps_to_its_segment(tmp_path):
    code = {'0AB9': {0x10: b'\x55', 0x11: b'\xcd\x21'}, '1B55': {0x10: b'\x90'}}
    trace = tmp_path / 't'
    trace.write_text('1.1 1000 10010 55\n1.1 1000 10011 90\n')     # loaded at another segment; `int 21h` stood in for by a `nop`
    assert census.mapped(trace, code) == ({('0AB9', 0x10), ('0AB9', 0x11)}, 0)
