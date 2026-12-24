"""T685: the squad list's boxes as drawn (runs/T685). The records draw again from the listings, and a changed rule or key set is refused."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t685_check', ROOT / 'runs/T685/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)
S = check.STATES


def test_the_records_draw_again_and_hold_no_stored_screens_cell():
    screens = list(S.SCREENS)
    assert check.record_problems(screens) == []
    assert check.leak_problems(screens) == []


def test_the_bytes_written_are_the_records():
    assert check.writes_problems() == []


def test_u_without_weeks_left_opens_the_contract_screen():
    for args in ({'marks': S.TRIALIST(S.PICKED)}, {'marks': [S.mark(S.PICKED, 'p15', 0x0C, 0), *S.LISTED(S.PICKED)]}):
        machine = check.FORM.machine()
        ds, regions = S.world(check.ORACLE, **args)
        shots = machine.run(S.ROUTINE, S.WORDS, ds, regions, [S.DOWN, S.U, S.ESC, S.ESC, S.ESC])['shots']
        assert 5280 in check.ORACLE.split(shots[2]['screen'], shots[2]['origin'])['screens'].values()      # its stored screen, DS:14A0h


def test_the_position_and_length_boxes_wrap():
    pid = S.YOUTH + 43
    _, _, after = check.visit({}, [S.H, S.UP, S.RETURN, S.UP, S.RETURN, S.ESC])
    assert after['p8'][8 * pid + 6] == 13 and after['p15'][15 * pid + 0x0C] == 4


def test_a_changed_question_is_refused():
    want = [s['cells'] for s in check.FORM.latest('sell')['states'] if s['name'] == 'sold']
    patched = check.draw('sell', ['sold'], [(0x1B55 * 16 + 0x66C1, b'B')])['states']      # the question's first letter
    assert [s['cells'] for s in patched] != want


def test_another_set_of_keys_is_refused():
    record = check.stored_latest('keys')['boxes']['the sale question']
    got = check.groups('the sale question')
    assert got == {k: record[k] for k in got}
    assert got != {**got, 'the groups apart': [[1], [89, 121]]}
