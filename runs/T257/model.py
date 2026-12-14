"""T257: the rule of the Return key of the fixture list, `1B55:4119(club)` with `40DF(club, week)` (a model, checked against the routine's machine code).

`press_return(state, club)` returns the flags (the byte `+0x3A` of the club records, index 1 ... 176) after the key. `state` is a dict:
`week` (byte 0 of the game record `[DS:D7D2]`), `calendar` ({(club, game week): (kind byte, opponent, status byte)}, absent = zeros),
`flags`, `humans` (the bytes `DS:DCBA` and `DS:DCBB`).
"""


def opponent(state, club, game_week):
    """The calendar entry's byte +1 (`[DS:D7CA] + 174 club + 3 week - 0xB0`): the club met in the game week, 0 for none."""
    entry = state['calendar'].get((club, game_week))
    return entry[1] if entry else 0


def free_week(state, club, game_week):
    """`40DF`: true when the game week is 0x3A or the club has no opponent in it."""
    return game_week == 0x3A or opponent(state, club, game_week) == 0


def press_return(state, club):
    flags = list(state['flags'])
    game_week = state['week'] + 1                                  # 4121-4130: the next game week, not the week of a screen
    if free_week(state, club, game_week):                          # 4132-4139
        return flags
    rival = opponent(state, club, game_week)                       # 4144-415F
    humans = set(state['humans'])                                  # 4164-4194, 419C-41D2: the set {DS:DCBA, DS:DCBB}
    if club in humans or rival in humans:
        return flags                                               # a human's game is played shown anyway
    flags[club] = 1 if flags[club] == 0 else 0                     # 41D6-41F6: the club's flag
    flags[rival] = 1 if flags[rival] == 0 else 0                   # 41FA-4212: then its opponent's, read after the first store
    return flags
