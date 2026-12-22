"""T619: a timed delay run out the short way ends as the emulated one does."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "runtime/emul"))
import guest        # noqa: E402
import shortcut     # noqa: E402

LOAD, APP = 0x100, 0x3000
# 24BC:19A6, the bytes of the listing
DELAY = bytes.fromhex("C8040000A0DAE030E48BD06B460612F7E231D2C43E26DE260305261355028946FC8956FE0EE88AF208C07517C43E26DE"
                      "268B05268B55023B56FE7F077CE63B46FC76E1C9CA0200")
HANDLER = bytes.fromhex("2EFF060002CF")           # inc word cs:[0200]; iret


def machine(n, handler=True, flags=0x202):
    memory = bytearray(0x110000)
    seg = 0x24BC + LOAD
    memory[seg * 16 + 0x19A6:seg * 16 + 0x19A6 + len(DELAY)] = DELAY
    memory[seg * 16 + 0x0C58:seg * 16 + 0x0C58 + 3] = bytes.fromhex("30C0CB")       # keypressed: no
    code = bytes([0x6A, n, 0x9A]) + (0x19A6).to_bytes(2, "little") + seg.to_bytes(2, "little") + bytes.fromhex("EBFE")
    memory[APP * 16:APP * 16 + len(code)] = code
    memory[APP * 16 + 0x100:APP * 16 + 0x100 + len(HANDLER)] = HANDLER
    ds = (LOAD + guest.DS_PARAGRAPH) * 16
    memory[ds + 0xE0DA] = 1
    memory[ds + 0xDE26:ds + 0xDE2A] = bytes.fromhex("6C004000")
    memory[8 * 4:8 * 4 + 4] = bytes.fromhex("000000F0")
    memory[0x1C * 4:0x1C * 4 + 4] = (0x100).to_bytes(2, "little") + APP.to_bytes(2, "little") if handler else bytes.fromhex("000000F0")
    return guest.Guest(memory=memory, load=LOAD, regs={"CS": APP, "IP": 0, "SS": 0x5000, "SP": 0x1000, "BP": 0x1234,
                                                       "DS": LOAD + guest.DS_PARAGRAPH, "EFLAGS": flags})


def state(g):
    return (g.reg("cs"), g.reg("ip"), g.reg("sp"), g.reg("bp"), int.from_bytes(g.mem(0x46C, 4), "little"), g.word_at(APP * 16 + 0x200),
            g.timer_ticks)


def run(g):
    """Run until the caller's instruction after the delay; its state there."""
    seen = []

    def back(g):
        if not seen:
            seen.append(state(g))
            g.waiting_for_key = True
            g.mu.emu_stop()

    g.code_hook(f"{APP - LOAD:04X}:0007", back)
    for _ in range(100):                           # the emulated way stops every 200,000 polls
        g.run(5_000_000)
        if seen:
            break
    assert seen, "the delay did not end"
    return seen[0]


@pytest.mark.parametrize("handler", [True, False])
def test_the_short_way_ends_as_the_emulated_way(handler):
    a = run(machine(1, handler))
    short = machine(1, handler)
    skips = shortcut.install(short)
    b = run(short)
    assert a[:4] == b[:4] == (APP, 7, 0x1000, 0x1234)
    assert a[4] == b[4] == 19                       # one above the target of one second
    assert a[5] == b[5] == (19 if handler else 0)
    assert skips == [19]


def test_the_short_way_runs_far_fewer_instructions_than_the_polls():
    g = machine(10)
    shortcut.install(g)
    assert run(g)[4] == 181


def test_interrupts_off_cannot_end():
    g = machine(1, flags=2)
    shortcut.install(g)
    with pytest.raises(guest.GuestError, match="interrupts off"):
        g.run(1_000)
