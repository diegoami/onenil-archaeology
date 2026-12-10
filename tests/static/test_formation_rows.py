"""T190 (F187): the formation row of a new game's players is the league file's club_block_c byte."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t190_check", ROOT / "runs/T190/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_block_is_the_tail_of_the_file_after_the_player_pool():
    assert check.block_start(66924) == 58028       # F03 R16, ENGL-94
    assert check.block_start(66954) == 58058       # ENGL-95: the pool is 30 bytes longer
    assert check.block_start(68472) == 58028 + (68472 - 66924)


def test_the_formation_byte_of_club_c_is_the_c_th_byte_of_the_block():
    lf = bytearray(66954)
    base = 58058
    lf[base] = 7
    lf[base + 175] = 9
    assert check.formation_byte(bytes(lf), 1) == 7 and check.formation_byte(bytes(lf), 176) == 9
    assert check.formation_byte(bytes(lf), 2) == 0


def test_a_formation_row_orders_the_slots_by_the_t189_tables():
    t189 = check.T189
    assert [t189.position(2, k) for k in range(1, 12)] == [0, 1, 2, 2, 6, 6, 10, 11, 9, 12, 13]
