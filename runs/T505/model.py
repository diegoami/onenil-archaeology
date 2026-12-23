"""T505 (F500): the rules of seven routines of segment `1B55`, checked against their machine code.

Each rule changes `memory` (region name: bytearray) as its routine does. The regions are the data segment `ds` and
what its far pointers name: `club` (`DS:D7C2`, 62 bytes a club, club 1 first), `p8` and `p15` (the players' 8- and
15-byte rows), `game` (`D7D2`), `streak` (`DCC0`, 46 bytes a club), `staff` (`DCC8`), `manager` (`D7B6`).
"""
import struct

LIST_MAX = 400                              # `453D` takes no more than 400 players
SLOTS = 20                                  # a squad list has 20 words
ORDER = 0xD7D5                              # DS: the clubs in the leagues' order, one byte a place (from 1)
LIST = 0xD1DA                               # DS: the word list; entry i is at LIST + 2 i
COUNT = 0xD686                              # DS: the number of entries
TOP = 0xD5AC                                # DS: 20 words of top scorers for each level
HUMANS = (0xDCBA, 0xDCBB)                   # DS: the human managers' clubs
MANAGERS = 0xDCB9                           # DS: the same bytes, indexed 1 and 2
PAIRS = ((0x0D, 0x0C), (0x0F, 0x0E), (0x11, 0x10), (0x13, 0x12))    # (current, best) in a club's 46 bytes


def word(region, at):
    return struct.unpack_from('<H', region, at & 0xFFFF)[0]


def put_word(region, at, value):
    struct.pack_into('<H', region, at & 0xFFFF, value & 0xFFFF)


def level_of(memory, club):
    """The club's byte `+0x37`, read as a signed byte."""
    value = memory['club'][(62 * club - 62 + 0x37) & 0xFFFF]
    return value - 256 if value >= 128 else value


def records(memory, club):
    """`210F`: each current run that exceeds its best replaces it; a run above its level's mark becomes the mark."""
    streak, game = memory['streak'], memory['game']
    base = 46 * club - 46
    for current, best in PAIRS:
        if streak[base + current] > streak[base + best]:
            streak[base + best] = streak[base + current]
    for kind, (current, _) in enumerate(PAIRS, 1):
        at = 4 * level_of(memory, club)
        if game[(at + 0x43 + kind) & 0xFFFF] < streak[base + current]:
            at = 4 * level_of(memory, club)
            game[(at + 0x2F + kind) & 0xFFFF] = club & 0xFF
            game[(at + 0x43 + kind) & 0xFFFF] = streak[base + current]


def goals(memory, player):
    return memory['p15'][(15 * player + 5) & 0xFFFF]


def sort_by_goals(memory, low, high):
    """`455D`: quicksort of the list's entries `low` ... `high`, most goals first (the entries are player ids)."""
    ds = memory['ds']

    def entry(i):
        return word(ds, LIST + 2 * i)

    i, j = low, high
    pivot = goals(memory, entry(((low + high) & 0xFFFF) >> 1))
    while True:
        while goals(memory, entry(i)) > pivot:
            i = (i + 1) & 0xFFFF
        while goals(memory, entry(j)) < pivot:
            j = (j - 1) & 0xFFFF
        if i <= j:
            a, b = entry(i), entry(j)
            put_word(ds, LIST + 2 * i, b)
            put_word(ds, LIST + 2 * j, a)
            i, j = (i + 1) & 0xFFFF, (j - 1) & 0xFFFF
        if not i <= j:
            break
    if low < j:
        sort_by_goals(memory, low, j)
    if i < high:
        sort_by_goals(memory, i, high)


def add_scorers(memory, region, at):
    """`463B` (with `453D`): the squad's players that are not goalkeepers go to the list, up to 400."""
    ds = memory['ds']
    for slot in range(SLOTS):
        player = word(memory[region], at + 2 * slot)
        if player and memory['p8'][(8 * player + 7) & 0xFFFF]:
            count = word(ds, COUNT)
            if count < LIST_MAX:
                put_word(ds, COUNT, count + 1)
                put_word(ds, LIST + 2 * (count + 1), player)


def top_scorers(memory, cursor_region, cursor_at):
    """`4694`: the sixteen clubs from the cursor's place; their level's list of 20 top scorers; cursor + 16."""
    ds = memory['ds']
    put_word(ds, COUNT, 0)
    first = word(memory[cursor_region], cursor_at)
    for place in range(first, (first + 15 & 0xFFFF) + 1):
        club = ds[(ORDER + place) & 0xFFFF]
        add_scorers(memory, 'club', (62 * club - 62) & 0xFFFF)
        if club == ds[HUMANS[0]]:
            add_scorers(memory, 'game', 0x58)
        elif club == ds[HUMANS[1]]:
            add_scorers(memory, 'game', 0x80)
    sort_by_goals(memory, 1, word(ds, COUNT))
    club = ds[(ORDER + word(memory[cursor_region], cursor_at)) & 0xFFFF]
    to = (TOP + 40 * level_of(memory, club)) & 0xFFFF
    ds[to:to + 40] = bytes(ds[LIST + 2:LIST + 42])
    put_word(memory[cursor_region], cursor_at, word(memory[cursor_region], cursor_at) + 16)


def staff_bonus(memory, club):
    """`4A37`: 16 plus two staff records' byte `+2`, the first shifted right by 5, the second by 4."""
    base = 62 * club - 62
    first = word(memory['club'], base + 0x28)
    second = word(memory['club'], base + 0x2A)
    return (memory['staff'][(4 * first + 2) & 0xFFFF] >> 5) + 16 + (memory['staff'][(4 * second + 2) & 0xFFFF] >> 4)


def rework_squad(memory, region, at, excluded, counter):
    """`6E40`: `6DE4` (stubbed: the words reversed, into a copy), `6D04` (stubbed), and the copy goes back."""
    words = [word(memory[region], at + 2 * k) for k in range(SLOTS)]
    for k, value in enumerate(reversed(words)):
        put_word(memory[region], at + 2 * k, value)
    return [('6DE4', region, at), ('6D04', region, at, excluded, counter)]


def rework_managers(memory):
    """`6E74`: each human manager's club squad and second squad go through `6E40`."""
    ds = memory['ds']
    calls = []
    for manager in (1, 2):
        club = ds[MANAGERS + manager]
        if not club:
            continue
        excluded = memory['manager'][(club - 1) & 0xFFFF]
        calls += rework_squad(memory, 'club', (62 * club - 62) & 0xFFFF, excluded, 0)
        calls += rework_squad(memory, 'game', (40 * manager + 0x30) & 0xFFFF, excluded, 0)
    return calls
