"""T686: the transfer market's list and the scout as drawn (runs/T686). The records draw again from the listings, and a changed rule or key set is refused."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t686_check', ROOT / 'runs/T686/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)
S = check.STATES


def test_the_records_draw_again_and_hold_no_stored_screens_cell():
    screens = list(S.SCREENS)
    assert check.record_problems(screens) == []
    assert check.leak_problems(screens) == []


def test_without_a_club_neither_screen_shows_anything():
    for screen in ('market', 'conditions'):
        result, _ = check.visit(screen, {'employed': False}, [S.ESC])
        assert result['returned'] and result['shots'] == []


def test_the_market_is_listed_by_position():
    machine = check.FORM.machine()
    ds, regions = S.world(check.ORACLE)
    machine.run(S.MARKET, [], ds, regions, [S.ESC])
    data = bytes(machine.uc.mem_read(check.ORACLE.DS_SEG * 16, 0x10000))
    count = int.from_bytes(data[0xD686:0xD688], 'little')
    ids = [int.from_bytes(data[0xD1DA + 2 * n:0xD1DC + 2 * n], 'little') for n in range(1, count + 1)]
    positions = [regions['p8'][8 * i + 7] for i in ids]
    assert count > 20 and positions == sorted(positions)


def test_another_title_is_refused():
    want = [s['cells'] for s in check.FORM.latest('market')['states'] if s['name'] == 'a half with nobody']
    patched = check.draw('market', ['a half with nobody'], [(check.ORACLE.DS_SEG * 16 + 0x00E4 + 9 + 1, b'X')])['states']
    assert [s['cells'] for s in patched] != want


def test_another_set_of_keys_is_refused():
    name = 'the conditions, on the first cell'
    record = check.stored_latest('keys')['pages'][name]
    got = check.outcomes(name)
    assert got == {k: record[k] for k in got}
    assert got != {**got, 'changes': []}
