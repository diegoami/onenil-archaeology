"""T501 (F496): the runs of the original with the human lineup arranged: the records' shape and the numbers the finding states."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t501_play", ROOT / "runs/T501/play.py")
play = importlib.util.module_from_spec(spec)
spec.loader.exec_module(play)


def test_the_records_are_accepted():
    assert play.check() == 0


def test_every_record_is_a_header_and_weeks_or_a_stop():
    paths = sorted(play.HERE.glob('play-*-r0001.jsonl'))
    assert len(paths) == 20
    for path in paths:
        lines = [json.loads(line) for line in path.read_text().splitlines()]
        assert lines[0]['task'] == 'T501' and lines[0]['arrangement'] in play.ARRANGEMENTS
        assert all(('week' in line) != ('stopped' in line) for line in lines[1:])


def test_the_numbers_of_the_finding():
    a = play.analysis()
    assert a['weeks'] == 38 and sum(a['all'].values()) == 102 and sum(a['human'].values()) == 66
    assert sum(a['forward'].values()) == 20 and a['forward'][10] == 19 and a['forward'][9] == 1
    assert [a['all'][s] for s in range(2, 12)] == [1, 2, 4, 6, 7, 11, 8, 14, 29, 20]
    assert [a['human'][s] for s in range(2, 12)] == [0, 2, 3, 3, 4, 10, 4, 12, 19, 9]
    assert round(play.chi_square(a['all']), 1) == 11.2 and round(play.chi_square(a['human']), 1) == 15.1


def test_a_skewed_count_does_not_fit_the_table():
    counts = {s: 0 for s in range(2, 12)}
    counts[2] = 50
    assert play.chi_square(counts) > 16.9


def test_the_arrangements_move_the_centre_forward_and_the_formation():
    raw = bytearray(194426)
    places = [(play.ROW + 2 * i, pid) for i, pid in enumerate([1, 2, 3, 4, 5, 6, 7, 8, 9, play.CF, 11])]
    for at, pid in places:
        raw[at:at + 2] = pid.to_bytes(2, 'little')
    for name, place in (('A', 10), ('B', 5), ('C', 7)):
        data = play.arranged(bytes(raw), name)
        ids = [int.from_bytes(data[play.ROW + 2 * i:play.ROW + 2 * i + 2], 'little') for i in range(11)]
        assert ids.index(play.CF) + 1 == place and sorted(ids) == sorted([1, 2, 3, 4, 5, 6, 7, 8, 9, play.CF, 11])
    assert play.arranged(bytes(raw), 'D')[play.ROW + 0x39] == play.FORMATION10
