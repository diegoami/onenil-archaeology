"""T177 (F176): where F171's stray decrement lands, read from the committed listing and the record."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t177_check", ROOT / "runs/T177/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []


def test_the_allocation_sequence_is_the_one_read():
    a = check.allocations()
    assert len(a) == 22
    names = [p for p, _ in a]
    assert names[names.index("D7BE"):names.index("DCC8") + 1] == \
        ["D7BE", "D7C2", "D7C6", "D7CA", "D7CE", "D7D2", "DCB6", "DCBC", "DCC0", "DCC4", "DCC8"]
    assert dict(a)["D7C2"] == 176 * 62 and dict(a)["DCC8"] == 1001 * 4


def test_the_stray_decrement_lands_on_staff_entry_315_byte_0():
    assert check.landing() == ("DCC8", 1260)
    assert divmod(1260, 4) == (315, 0)


def test_the_landing_follows_the_rounding_and_the_wrap():
    # without the 8-byte granularity (247 -> 248, 1770 -> 1776, 188 -> 192) the cell moves
    saved = check.rounded
    try:
        check.rounded = lambda s: s
        assert check.landing() != ("DCC8", 1260)
    finally:
        check.rounded = saved
    assert check.landing(wrap=check.WRAP + 4) == ("DCC8", 1264)
    assert check.WRAP == 65524


def test_the_record_agrees():
    rec = json.loads((ROOT / "runs/T177/stray-r0001.json").read_text())
    assert (rec["block"], rec["entry"], rec["byte"]) == ("DCC8", 315, 0)
    assert (rec["before"], rec["after"]) == (127, 126)
    assert rec["differing_bytes_other_than_2"] == 1
