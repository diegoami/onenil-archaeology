"""T545 (F540): the watched matches' tables and the pinned reading, and that the checker sees wrong ones."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECK = load('t545_check_under_test', 'runs/T545/check.py')
LATEST = json.loads((ROOT / 'runs/T545/watched-r0004.json').read_text())      # the finding's three matches
FOUR = json.loads((ROOT / 'runs/T545/watched-r0005.json').read_text())


def test_records_and_reading():
    for path in CHECK.records():
        assert CHECK.record_problems(json.loads(path.read_text())) == [], path.name
    assert CHECK.READING.problems() == []


def test_finding_counts():
    assert LATEST['arrivals'] == {'computer': {'goals': 6, 'marked': 7, 'reached': 6},
                                  'human': {'goals': 1, 'marked': 10, 'reached': 1}}
    assert LATEST['by_position']['human:12'] == {'calls': 251, 'goals': 0, 'marks': 2, 'players': 3, 'shots': 2, 'yes': 3}
    assert LATEST['by_position']['computer:12'] == {'calls': 308, 'goals': 3, 'marks': 3, 'players': 3, 'shots': 3, 'yes': 0}


def test_fourth_match_counts():
    assert FOUR['arrivals'] == {'computer': {'goals': 6, 'marked': 8, 'reached': 6},
                                'human': {'goals': 2, 'marked': 17, 'reached': 3}}


def test_human_on_side_0():
    five = json.loads((ROOT / 'runs/T545/watched-r0006.json').read_text())
    assert [m['data'].get('human_side', 1) for m in five['matches']] == [1, 1, 1, 1, 0]
    assert five['arrivals'] == {'computer': {'goals': 6, 'marked': 10, 'reached': 6},
                                'human': {'goals': 5, 'marked': 25, 'reached': 6}}
    seven = json.loads((ROOT / 'runs/T545/watched-r0007.json').read_text())
    assert seven['arrivals'] == five['arrivals']
    assert seven['arrivals_by_side'] == {'side 0': {'goals': 9, 'marked': 16, 'reached': 9},
                                         'side 1': {'goals': 2, 'marked': 19, 'reached': 3}}
    assert CHECK.TABLE.asked_and_held({}) == {}
    ticks = {'ticks': {'7C76:0:0:0': 3, '7C76:1:0:1': 4, '7D76:0:0:0': 9}}
    assert CHECK.TABLE.asked_and_held(ticks) == {'ticks': {'all': 7, 'held': 3}}


def test_sixth_match_counts():
    six = json.loads((ROOT / 'runs/T545/watched-r0008.json').read_text())
    assert six['arrivals'] == {'computer': {'goals': 6, 'marked': 13, 'reached': 7},
                               'human': {'goals': 8, 'marked': 30, 'reached': 9}}
    assert six['arrivals_by_side'] == {'side 0': {'goals': 9, 'marked': 19, 'reached': 10},
                                       'side 1': {'goals': 5, 'marked': 24, 'reached': 6}}


def test_wrong_tables_are_found():
    for change in (lambda r: r['arrivals']['human'].update(reached=2),
                   lambda r: r['by_position']['human:12'].update(goals=1),
                   lambda r: r['matches'][0]['data']['marked_shots'][0].update(reached=False),
                   lambda r: r['matches'][0]['data']['events'].pop(),
                   lambda r: r.update(reordered=[[1], [], []])):
        record = copy.deepcopy(LATEST)
        change(record)
        assert CHECK.record_problems(record)


def test_marked_shot_rules():
    shooter = {'side': 1, 'id': 7, 'p8_6': 12}
    mark = {'kind': 'mark', 'mark_al': 1, 'shooter': shooter, 'type': 1}
    table = CHECK.TABLE
    assert table.marked_shots([mark, {'kind': 'setup-entry'}, {'kind': 'shot'}])[0]['reached'] is False
    got = table.marked_shots([mark, {'kind': 'shot'}, {'kind': 'goal'}])[0]
    assert (got['reached'], got['goal']) == (True, True)
    assert table.marked_shots([mark, {'kind': 'kick55EF'}, {'kind': 'not-goal'}])[0]['goal'] is False
    assert table.marked_shots([dict(mark, mark_al=0)]) == []
    later = [mark, {'kind': 'kick55EF'}, {'kind': 'setup-entry'}, {'kind': 'shot'}, {'kind': 'goal'}]
    assert table.marked_shots(later)[0]['goal'] is False


def test_wrong_reading_is_found():
    name, address, text = CHECK.READING.CITED[0]
    assert CHECK.READING.problems(cited=[(name, address, text.replace('0', '1'))])
    assert CHECK.READING.problems(data={0x0A9A: [1, 4]})
