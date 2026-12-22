"""T624: the rules of the bid screen's key loop (`01EF:0B1F`) and of the library's signed division (`26C9:0A67`), models checked against the routines' machine code.

`screen(...)` returns the loop's calls and what it writes; the price and the default bid it starts from are the asking-price rule's (F393, T398) and are given by the checker.
`divide(dividend, divisor, cpu)` returns `('ok', quotient, remainder)` (32-bit words) or `('error', 200)`, the runtime error "division by zero" the program ends with."""
import math
from fractions import Fraction

MASK = 0xFFFFFFFF
DS = 0x2864
STEPS = {5: 1000, 6: -1000, 7: 1000, 8: -1000, 9: 100000, 10: -100000, 11: 10000, 12: -10000}      # Up, Down, Left, Right, Home, End, PgUp, PgDn (the key codes of F235)
TOP = 99999999


def s32(value):
    return int.from_bytes(value.to_bytes(4, 'little'), 'little', signed=True)


def divide(dividend, divisor, cpu):
    a, b = s32(dividend), s32(divisor)
    if not b:
        return ('error', 200)
    q = math.trunc(Fraction(a, b))
    r = a - q * b
    if q == 2 ** 31 and cpu >= 2:          # -2^31 / -1: the 386 `idiv` overflows (the 286 path wraps)
        return ('error', 200)
    return ('ok', q & MASK, r & MASK)


def screen(player, m, price, bid, pointers, keys, chairman, answers):
    """The loop from its first drawing on. `pointers` = the words `DS:DD58`, `DD5A`, `DD5C`, `DD5E`; `keys` the words the key reader leaves in turn (Escape when they are out);
    `chairman` the answers of `1B55:3875`; `answers` of `01EF:07CC`, pairs (AL, whether it sets the screen's flag `[bp - 9]`)."""
    dd58, dd5a, dd5c, dd5e = pointers
    calls = []
    chairman, answers = iter(chairman), iter(answers)
    view = 0
    done = False
    end = 'escape'
    for word in list(keys) + [1]:
        if done:
            end = 'flag'
            break
        calls += [('052F', DS, 0x1862, DS, 0xDD5C), ('052F', DS, 0x1746, DS, 0xDD5C), ('101E', bid >> 16, bid & 0xFFFF, 0xC, 0x4C),
                  ('0A12', dd5e, dd5c, dd5a, dd58, 0xFA0), ('099B',)]
        last = word
        key = word & 0xFF
        if key == 1:
            break
        if key in STEPS:
            calls.append(('052F', DS, 0x145E, DS, 0xDD5C))
            bid = max(0, min(s32(bid + STEPS[key] & MASK), TOP))
        elif key == 0xD:
            view = int(not view)
            calls.append(('95B3', player))
        elif key == 2:
            calls.append(('3875', m, bid >> 16, bid & 0xFFFF))
            if not next(chairman):
                al, sets = next(answers)
                calls.append(('07CC', price, bid))
                done = sets
                if al:
                    end = 'bought'
                    break
    return {'calls': calls, 'bid': bid, 'view': view, 'last': last, 'end': end}


def answer(price, bid):
    """`01EF:07CC` for a computer seller when the contract screen fails: `(AL, the screen's flag [bp - 9])`. The club accepts a bid at or above its price (signed) and the flag is set
    with it, before the contract's result is looked at; a refused bid sets nothing."""
    return (0, int(s32(bid) >= s32(price)))
