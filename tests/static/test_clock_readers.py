"""T432 (F427): the clock-readers record (runs/T432/clock-r0001.json): the checker accepts it and refuses a changed field; the committed listings have one AH=2Ch site and no AH=2Ah site; the BIOS tick readers are the 11 sites of F427. No originals are read."""
import copy
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
spec = importlib.util.spec_from_file_location("t432_run", ROOT / "runs/T432/run.py")
run = importlib.util.module_from_spec(spec)
sys.modules["t432_run"] = run
spec.loader.exec_module(run)
RECORD = json.loads(run.RECORD.read_text())
CODE = ROOT / "static" / "1-0-exe" / "code"


def test_the_record_holds():
    run.verify(RECORD)


def test_the_date_changes_nothing():
    v = RECORD["verdict"]
    assert v == {"draws_equal": True, "memory_equal": True, "dos_calls_equal": True, "date_calls": 0, "time_calls_per_run": [1]}
    assert len({r["date"] and tuple(r["date"]) for r in RECORD["rows"]}) == 6


def test_the_listings_read_the_time_once_and_the_date_never():
    sites = [(p.name, l) for p in sorted(CODE.glob("seg_*.asm")) for l in p.read_text().splitlines() if re.search(r"int 0x21\s*; INT 21h AH=2[AC]", l)]
    assert len(sites) == 1 and "AH=2C" in sites[0][1] and sites[0][0].startswith("seg_26C9")
    assert not any("AH=2A" in l for p in CODE.glob("seg_*.asm") for l in p.read_text().splitlines())


def test_the_bios_tick_readers_are_eleven_sites_in_seven_routines():
    lspec = importlib.util.spec_from_file_location("t432_listing", ROOT / "runtime" / "emul" / "listing.py")
    listing = importlib.util.module_from_spec(lspec)
    lspec.loader.exec_module(listing)
    out = set()
    for p in sorted(CODE.glob("seg_*.asm")):
        seg = int(p.name.split("_")[1], 16)
        for l in p.read_text().splitlines():
            m = re.match(r"([0-9A-F]{4})\s+[0-9A-F ]+\s+les di, ptr \[0xde26\]", l)
            if m:
                out.add(("%04X:%04X" % listing.routine_of(seg, int(m.group(1), 16))))
    assert out == {"0AB9:ED8F", "1998:0008", "232A:09BF", "24BC:092B", "24BC:098F", "24BC:18FF", "24BC:19A6"}


def changed(mutate):
    rec = copy.deepcopy(RECORD)
    mutate(rec)
    return rec


MUTATIONS = {
    "schema": lambda r: r.update(schema="x"),
    "a date": lambda r: r["rows"][1].update(date=[1995, 8, 3, 4]),
    "a time": lambda r: r["rows"][0].update(time=[10, 1, 0, 0]),
    "no draws": lambda r: r["rows"][2]["draws"].update(count=0),
    "a digest": lambda r: r["rows"][3].update(memory_sha256="0" * 63),
    "verdict": lambda r: r["verdict"].update(date_calls=1),
    "a date call": lambda r: r["image_scan"].update(mov_ah_2A=["1"]),
    "a second time site": lambda r: r["image_scan"].update(mov_ah_2C=["1", "2"]),
    "census": lambda r: r["listing_census"]["sites_by_ah"].update({"2A": 1}),
    "an int 1A": lambda r: r["image_scan"].update(int_1A=["5"]),
    "memory differs": lambda r: r["rows"][4].update(memory_sha256="f" * 64),
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_a_changed_record_is_refused(name):
    with pytest.raises(SystemExit):
        run.verify(changed(MUTATIONS[name]))
