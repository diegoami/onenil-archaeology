"""T259: the rule of the squad browser `0AB9:AD43(record, mode)` and the squad screen `01EF:0F98(club)` (a model, checked against the routines' machine code).

A state is a dict: `cursor` (the byte `DS:037E`), `toggle` (`DS:9A2A`), `flag8606`, `manager` (byte +4 of the game record), `humans`
({manager: club}, the bytes `DS:DCB9 + manager`), `squads` ({club: the words of the club record}). The result lists the events the stubs see:
`('draw', mode, record offset, cursor, toggle)` for each call of `AC87`, `('copy',)` for each buffer copy, `('bid', player)` for each call of `01EF:0D49`.
"""
SLOTS = 20                      # 0AD43's `push 0x14`: the cursor runs 1 ... 20
KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT, KEY_HOME, KEY_END, KEY_PGUP, KEY_PGDN, KEY_INSERT = 5, 6, 7, 8, 9, 0xA, 0xB, 0xC, 0xD
KEY_ESCAPE, KEY_RETURN = 1, 2


def chooser(key, cursor):
    """`232A:0EC4(&DS:037E, 20)` (with `0E60` under it): the cursor after a key (the key is the word `DS:DE88`)."""
    if key in (KEY_UP, KEY_LEFT):
        return cursor - 1 if cursor - 1 >= 1 else cursor - 1 + SLOTS - 1 + 1       # 042B: below the bottom it comes to the top
    if key in (KEY_DOWN, KEY_RIGHT):
        return cursor + 1 if cursor + 1 <= SLOTS else cursor + 1 - SLOTS + 1 - 1   # above the top it comes to the bottom
    if key in (KEY_HOME, KEY_PGUP):
        return 1
    if key in (KEY_END, KEY_PGDN):
        return SLOTS
    return cursor


def browse(record_offset, mode, state, keys):
    """`AD43`: draws, copies the buffer, reads a key, until Escape or Return. Returns (events, cursor, toggle, the last key)."""
    cursor, toggle = state.get('cursor', 1), state.get('toggle', 0)
    events, keys = [], list(keys)
    while True:
        events.append(('draw', mode, record_offset, cursor, toggle))        # AD47-AD51
        events.append(('copy',))                                            # AD54-AD63
        key = keys.pop(0)                                                   # AD68 (232A:099B)
        stepped = 0 if key in (KEY_LEFT, KEY_RIGHT) else key                # AD6D-AD7E: 7 and 8 do not reach the chooser
        cursor = chooser(stepped, cursor)                                   # AD83-AD8A
        if key == KEY_INSERT:
            toggle = 1 if toggle == 0 else 0                                # ADAF-ADC0
        if key in (KEY_ESCAPE, KEY_RETURN):                                 # AD95-ADA9
            return events, cursor, toggle, key


def screen_mode(state, club):
    """`01EF:0F98`, 0FB0-0FE7: 2 when the viewer's flag is 0 and a manager has a club that is not this one, else 0."""
    if state.get('flag8606', 0) != 0:
        return 0
    own = state.get('humans', {}).get(state.get('manager', 1), 0)
    return 2 if own not in (0, club) else 0


def squad_screen(state, club, keys, record_offset):
    mode = screen_mode(state, club)
    events, cursor, toggle, keys = [], state.get('cursor', 1), state.get('toggle', 0), list(keys)
    while True:
        part, cursor, toggle, key = browse(record_offset, mode, dict(state, cursor=cursor, toggle=toggle), keys)
        events += part
        keys = keys[len(part) // 2:]
        if key == KEY_RETURN and mode == 2:                                 # 1006-100D
            words = state['squads'].get(club, [])
            player = words[cursor - 1] if 0 <= cursor - 1 < len(words) else 0
            if player != 0:                                                 # 101F
                events.append(('bid', player))                              # 1036: the bid screen `01EF:0D49(player)`
        if key == KEY_ESCAPE:                                               # 0FF9-1003: Return leaves the browser but not this loop
            return events, cursor, toggle, key
