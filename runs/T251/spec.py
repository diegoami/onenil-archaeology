"""The crafted history of T251: thirty records in use (plain numbers: clubs, colours, levels, places, rounds; no byte of the original's), the newest first, the years 1996 down to 1967.

Record n (1-based, as the list shows it before the season's end) is made from a linear congruential sequence of a fixed seed, so that the thirty pages differ and every field of a page is
a club, a round or a place that the list can draw (the records of runs/T250/spec.py show the page's rules)."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location('t250_spec', HERE.parent / 'T250/spec.py')
T250 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(T250)
OWN = T250.OWN
COUNT = 30
POOL = [0x42, 0x02, 0x0F, 0x7A, 0x68, 0x61, 0x62, 0x71, 0x72, 0x77, 0x7B, 0x7C, 0x7E, 0x7F, 0x81, 0x89, 0x8B, 0x91, 0x92, 0x94, 0x97, 0xA0, 0xA3, 0x66, 0x6B, 0x6C, 0x45, 0x0B, 0x17]
COLOURS = [2, 3, 4, 5, 6, 12, 14]
SEED = 251


def lcg(state):
    """The next state and a value of 0 ... 2^15 - 1 (the numbers of a classic 32-bit generator)."""
    state = (state * 1103515245 + 12345) & 0x7FFFFFFF
    return state, state >> 16


def spec_of(n, state):
    """The record that stands at the position n (1 ... 30) before the season's end."""
    def pick(items):
        nonlocal state
        state, v = lcg(state)
        return items[v % len(items)]
    cups = {k: (pick(POOL), pick(POOL), pick(COLOURS), pick(COLOURS)) for k in T250.KINDS}
    champions = [[pick(POOL) for _ in range(3)] for _ in range(5)]
    far = {3: 1 + n % 8, 4: 1 + (3 * n) % 8, 6: n % 6, 7: n % 10, 8: (7 * n) % 10}
    return dict(year=1997 - n, cups=cups, champions=champions, entry=(n % 5, 1 + n % 16, OWN, far)), state


def records():
    state, out = SEED, []
    for n in range(1, COUNT + 1):
        spec, state = spec_of(n, state)
        out.append(spec)
    return out


SPEC = records()
RECORDS = [T250.record_bytes(s) for s in SPEC]
