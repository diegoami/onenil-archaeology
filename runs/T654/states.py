"""T654: the made-up world: invented clubs and managers, two human managers, staff entries with ids and ratings.

No name or byte of the original's data files is used."""
import struct

HUMANS = (3, 5)                      # the clubs of the managers 1 and 2 (`DS:DCBA`, `DCBB`)
COMPUTER = 9                         # the club A of the direct states
CLUB_NAMES = {3: b'MADE UP TOWN', 5: b'NOWHERE CITY', 9: b'INVENTED UNITED'}
MANAGER_KIND, ASSISTANT_KIND = 0, 1
LEAGUES = (b'FIRST MADE UP', b'SECOND MADE UP', b'THIRD MADE UP', b'FOURTH MADE UP', b'FIFTH MADE UP')
PERSONS = (b'ANN EXAMPLE', b'BEN SAMPLE', b'CAL PRETEND', b'DEE FICTION', b'EVE MOCKUP')
# `37A6`: the slot of a club B for the leagues 1 and 2 (the upper eight of the next league), and the slots of the clubs A
B_SLOTS = (33, 49)
A_SLOTS = tuple(16 * league + 8 + r for league in (1, 2, 3) for r in range(1, 9))


def staff_id(club, kind):
    return 1100 + 2 * club + kind        # outside the pool's windows (`DS:0272`: from 1, 201, …, 801)


def club_name(club, names):
    return names.get(club, CLUB_NAMES.get(club, f'CLUB {club}'.encode()))


def world(oracle, *, names=None, week=25, rival=None, seed=0x1234, ratings=(10, 100), leagues=False):
    """Every club 1 … 176 has a manager and an assistant; `ratings` (a computer club in a slot of the clubs A, the rest).
    `rival` puts the two human clubs at the slots of `37A6`'s clubs B."""
    names = names or {}
    ds = bytearray(oracle.LISTING.data_bytes(0, 0x10000))
    for _, (at, seg) in oracle.REGIONS.items():
        ds[at:at + 4] = struct.pack('<HH', 0, seg)
    reg = {name: bytearray(oracle.SIZE) for name in oracle.REGIONS}
    ds[0xDE1E:0xDE22] = struct.pack('<HH', 0, oracle.REGIONS['screen'][1])
    ds[0xDE82:0xDE84] = struct.pack('<H', 24 * 80 + 1)
    ds[0xE0DC:0xE0DE] = struct.pack('<H', 80)
    ds[0xF872:0xF874] = struct.pack('<H', 25)
    ds[0xDCBA], ds[0xDCBB] = HUMANS
    slots = list(range(177))
    if rival:
        for slot, club in zip(B_SLOTS, HUMANS):
            other = slots.index(club)
            slots[slot], slots[other] = club, slots[slot]
    ds[0xD7D5:0xD7D5 + 177] = bytes(slots)
    reg['game'][0] = week
    reg['seed'][0:4] = struct.pack('<I', seed)     # `DS:DE84` points at the draw's state
    for k, league in enumerate(LEAGUES):
        ds[0xDCE6 + 16 * k:0xDCE6 + 16 * k + len(league) + 1] = bytes([len(league)]) + league
    low = {slots[s] for s in A_SLOTS} - set(HUMANS)
    for club in range(1, 177):
        record = 62 * (club - 1)
        name = club_name(club, names)
        reg['clubnames'][16 * (club - 1):16 * (club - 1) + len(name) + 1] = bytes([len(name)]) + name
        for kind in (MANAGER_KIND, ASSISTANT_KIND):
            sid = staff_id(club, kind)
            reg['clubs'][record + 0x28 + 2 * kind:record + 0x2A + 2 * kind] = struct.pack('<H', sid)
            reg['staff'][4 * sid:4 * sid + 4] = bytes([club, 0, ratings[0] if club in low else ratings[1], kind])
    for kind in (MANAGER_KIND, ASSISTANT_KIND):      # the pool a computer club B hires from: no club, the window's kind
        for sid in range(200 * kind + 1, 200 * kind + 201):
            reg['staff'][4 * sid + 3] = kind
    if leagues:                      # `7164`'s winners: one club of each league, and its manager's name
        for k, person in enumerate(PERSONS):
            winner = slots[1 + 16 * k]
            reg['clubs'][62 * (winner - 1) + 0x35] = 7
            sid = staff_id(winner, MANAGER_KIND)
            reg['managers'][11 * sid:11 * sid + len(person[:10]) + 1] = bytes([len(person[:10])]) + person[:10]
    return bytes(ds), {name: bytes(data) for name, data in reg.items()}


def event(oracle, a, b, kind, **changes):
    """The arguments of `01EF:36E5(frame, wB, wA, kind)` for the clubs A and B."""
    ds, regions = world(oracle, **changes)
    words = [kind, staff_id(a, kind), staff_id(b, kind), oracle.CALLER_FRAME]
    return dict(routine='01EF:36E5', words=words, ds=ds, regions=regions, near=True, frame=[(2, a), (4, b)])
