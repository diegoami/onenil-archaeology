"""T695 (F690): the rule of the status colour `1B55:724A` and the places each of its call sites colours, as the finding states them."""


def colour(fitness, status, position_colour):
    """`724A`'s answer for the fitness byte `p15+8`, the status byte `p15+0Bh` and the byte `DS:8708 + position` of the position the caller handed it."""
    if fitness == 0:
        return 6
    if status & 0xA0:
        return 5
    if status & 2:
        return 4
    return position_colour


def cannot_play(fitness, status):
    """`4F89`'s answer for a real player, on the bytes the states use (the fitness byte is signed there)."""
    return fitness == 0 or status & 0xA6 != 0


def name(row, initial, first, last):
    """An initial and a surname."""
    return [[row, initial, initial], [row, first, last]]


# the upper part of the player panel's details page, printed in the colour the header left in `DS:DD64`: [row, first column, last column], from 1
PANEL = name(2, 3, 5, 12) + [[2, 23, 24], [3, 8, 23], [4, 11, 17], [4, 34, 34], [4, 37, 37], [4, 47, 49], [6, 21, 22], [6, 38, 42], [7, 24, 26], [7, 48, 49],
                             [11, 19, 28], [12, 19, 20], [14, 19, 27], [15, 19, 31], [16, 19, 30], [17, 19, 30], [18, 19, 23], [20, 19, 19], [20, 27, 27],
                             [20, 31, 34], [21, 19, 19], [21, 27, 27], [21, 31, 34]]
CANT_PLAY = [[23, 10, 19]]
AGE, INJURED = [7, 24, 26], [[7, 14, 20], [8, 14, 23]]          # an injured man's panel: two lines of the injury instead of the age (F483)


def places(site, fitness, status):
    """The cells call site `site` colours, for the made-up man of `states.py` with these bytes."""
    byte, found, extra = SITES[site]
    if extra and fitness == 0:
        found = [p for p in found if p != AGE] + INJURED
    return found + (extra if cannot_play(fitness, status) else [])

# call site -> (the player's position byte handed on: `p8+6` the one he plays, `p8+7` his first; the cells it colours; those it colours besides when he cannot play,
# which also marks the one site whose panel changes for an injured man)
# for the made-up world of `states.py` (a surname of eight letters)
SITES = {
    '06E8:2FFF': (6, name(7, 59, 61, 68), []),
    '06E8:34FA': (7, name(3, 12, 14, 21), []),
    '06E8:369C': (6, [[25, 22, 29]], []),
    '06E8:37F6': (6, name(18, 67, 69, 76), []),
    '06E8:3C01': (6, [[6, 59, 66]], []),
    '0AB9:8C9F': (6, [[18, 19, 25], [18, 33, 33]], []),
    '0AB9:8DC0': (6, PANEL, CANT_PLAY),
    '0AB9:932D': (7, [[3, 35, 45]], []),
    '0AB9:9360': (6, [[12, 38, 44]], []),
    '0AB9:AE11': (6, [[25, 22, 29]], []),
    '0AB9:AE49': (6, [[25, 38, 45]], []),
    '0AB9:C5BE': (6, [[3, 60, 69]], []),
    '1998:0531': (6, name(22, 43, 45, 52), []),
    '1B55:201E': (6, name(3, 59, 61, 68), []),
}
