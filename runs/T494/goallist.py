#!/usr/bin/env python3
"""T494: the game's own goal list (F325 item 5), read by observe-only hooks. Counts at DS:D128+side and 3-byte entries (word id, byte x, +0x80 flag) at DS:D0E3+0x21*side+3*k, k from 1 to the count; cleared at the next match start (0AB9:87D4)."""


def hooks(week, club, goal_lists, last_tick):
    """Hook `week`: append to `goal_lists` the list before it is cleared, keep in `last_tick` the list at the latest tick of `club`'s match (by the week's end D6E4 and the list may belong to a later fixture).
    Return goal_list(g, at), which appends a reading."""
    def read_goal_list(g, at):
        ds = g.DS * 16
        sides = []
        for side in (0, 1):
            n = g.mem(ds + 0xD128 + side, 1)[0]
            raw_list = g.mem(ds + 0xD0E3 + 0x21 * side, 0x24)     # F325: the count rises before the entry is written at 3 * count, so slot 0 is not used
            sides.append({'club': g.word_at(ds + 0xD6E4 + 2 * side), 'count': n,
                          'first_slot': 1, 'entries': [{'id': raw_list[3 * k] + 256 * raw_list[3 * k + 1], 'x': raw_list[3 * k + 2] & 0x7F, 'flag': raw_list[3 * k + 2] >> 7}
                                                       for k in range(1, min(n, 11) + 1)]})
        return {'at': at, 'draw': week.draws, 'sides': sides}

    def goal_list(g, at):
        goal_lists.append(read_goal_list(g, at))

    def at_tick(g):
        if club in (g.word_at(g.DS * 16 + 0xD6E4), g.word_at(g.DS * 16 + 0xD6E6)):
            last_tick[:] = [read_goal_list(g, 'last-tick')]

    def before_clear(g):
        if g.reg('di') == 0:
            goal_list(g, '87D4')

    week.g.code_hook('0AB9:87D4', before_clear)
    week.g.code_hook('0AB9:7A02', at_tick)
    return goal_list
