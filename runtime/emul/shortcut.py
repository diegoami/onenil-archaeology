"""T619: run a timed delay (24BC:19A6) out without emulating its polls.

`19A6` sets a target (`[bp-4]`, `[bp-2]`) and loops from 19CA, polling keypressed, until the tick counter it reads through `DS:DE26` is above the target.
With no key, the polls do nothing that lasts; the ticks do. So at 19CA the guest is stopped once and every timer tick up to the end of the delay is
delivered as `Guest.run` delivers it (the BIOS count, then the game's handler, run as code); the guest then runs on, polls once and leaves the loop.
The instruction budget, which is the harness's time, moves on with the ticks. Nothing is pressed.

What differs from a run that emulates the polls: the handler always interrupts at 19CA, so what it leaves below the stack pointer can differ. Whether
that matters is measured, not assumed (two weeks run both ways).
"""
import guest

LOOP = "24BC:19CA"
COUNTER_POINTER = 0xDE26
MAX_TICKS = 1_000_000


def _signed(v):
    return v - 0x100000000 if v & 0x80000000 else v


def _dword(g, linear):
    return _signed(int.from_bytes(g.mem(linear, 4), "little"))


def _counter(g):
    pointer = g.mem(g.DS * 16 + COUNTER_POINTER, 4)
    off, seg = int.from_bytes(pointer[:2], "little"), int.from_bytes(pointer[2:], "little")
    return _dword(g, seg * 16 + off)


def _target(g):
    return _dword(g, g.reg("ss") * 16 + ((g.reg("bp") - 4) & 0xFFFF))


def skip(g):
    """Deliver ticks until the counter is above the target; the guest is stopped at 19CA. Returns the number of ticks."""
    back = g.reg("cs") * 16 + g.reg("ip")
    target, ticks = _target(g), 0
    if g.next_irq0 is None:
        g.next_irq0 = g.budget + g.irq0_period()
    while _counter(g) <= target:
        if not g.reg("eflags") & 0x200:
            raise guest.GuestError("a timed delay with interrupts off cannot end")
        if ticks >= MAX_TICKS:
            raise guest.GuestError(f"a timed delay not over after {MAX_TICKS} ticks")
        g.budget = max(g.budget, g.next_irq0)
        g._irq0()
        ticks += 1
        g.next_irq0 += g.irq0_period()
        here = g.reg("cs") * 16 + g.reg("ip")
        if here != back:                        # the game's handler is installed: run it to its iret
            g.mu.emu_start(here, back, count=100_000)
            if g.error is not None:
                raise g.error
            if g.reg("cs") * 16 + g.reg("ip") != back:
                raise guest.GuestError("the timer handler did not return")
        if g._retime:
            g._retime = False
            g.next_irq0 = g.budget + g.irq0_period()
    return ticks


def install(g):
    """Make `g.run` take every timed delay the short way. Returns the list that gets each delay's number of ticks."""
    skips, hit = [], []
    run = g.run

    def at_loop(g):
        if _counter(g) <= _target(g):
            hit.append(True)
            g.waiting_for_key = True            # ends Guest.run's slice loop
            g.mu.emu_stop()

    def shortcut_run(max_steps=200_000_000):
        while True:
            stopped = run(max_steps)
            if not hit:
                return stopped
            hit.clear()
            g.waiting_for_key = False
            skips.append(skip(g))

    g.code_hook(LOOP, at_loop)
    g.run = shortcut_run
    return skips
