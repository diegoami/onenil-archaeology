"""T634: the last step of a dismissal (`01EF:29CE`, 2A85 .. 2AAC) as a plain rule, compared with the machine code.

`tail(ds, game, staff, i)`: `ds` the 64 KiB data segment as `291E` leaves it, `game` the bytes around the far pointer `DS:D7D2` (indexed by offset), `staff` those around `DS:DCC8`, `i` the dismissed manager.
It returns (the data-segment address read, the offset in the staff segment of the byte changed, its new value)."""
JOB_WORD = 3                                       # game record + 2 i + 3: manager i's person id
READ_BASE = 0xDCB9                                 # DS:DCB9 + the person id
STAFF = 0xDCC8                                     # the far pointer of the people's 4-byte entries
ENTRY = 4
RATING = 2                                         # byte +2 of an entry
GAME = 0xD7D2                                      # the far pointer of the game record


def word(buf, at):
    return buf[at] + 256 * buf[at + 1]


def tail(ds, game, staff, i):
    person = word(game, word(ds, GAME) + 2 * i + JOB_WORD)
    address = READ_BASE + person
    cell = word(ds, STAFF) + ds[address] * ENTRY + RATING
    return address, cell, (staff[cell] >> 1) + 1
