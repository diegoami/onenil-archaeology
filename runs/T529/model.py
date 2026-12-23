"""T529 (F524): the rules of ten routines of segments `0AB9` and `1B55`, checked against their machine code.

`memory` maps a region name to a `bytearray`: the data segment `ds` and what its far pointers name (`club`, `p8`,
`p15`, `game` (`D7D2`), `calendar` (`D7CA`), `screen` (`DD5C`), `history` (`DCE2`), `codes` (`D7AA`)). The calls a
rule returns are the calls to the routines it does not run.
"""
import struct

DATA_SEG = 0x2864                           # the data segment's paragraph: the screen pointer is passed by address
ZONE_TEXT = b'Protect zone'                 # cs:8A02 and cs:8A53
MARK_TEXT = b'P'                            # cs:8A60
NAMES_AT = 0x0B5A                           # DS: eleven-byte strings, indexed by the signed flag
CLUB_ROW = 62
TABLE_957D, TABLE_96B1, TABLE_1022, TABLE_1327, D935 = 0x957D, 0x96B1, 0x1022, 0x1327, 0xD935
BAR_SOURCE = 0x1D5E                         # DS: the block `478C` shows first
BLOCK = 0x233A                              # a manager's bytes in `DCE2`'s segment
ENTRY = 0x12                                # a history entry
SHIFTED = 0x2316                            # bytes moved up by one entry


def word(region, at):
    return struct.unpack_from('<H', region, at & 0xFFFF)[0]


def put_word(region, at, value):
    struct.pack_into('<H', region, at & 0xFFFF, value & 0xFFFF)


def signed(value, bits=32):
    value &= (1 << bits) - 1
    return value - (1 << bits) if value >> (bits - 1) else value


def pstring(region, at, limit):
    n = min(region[at & 0xFFFF], limit)
    return bytes(region[(at + 1) & 0xFFFF:(at + 1 + n) & 0xFFFF])


def club_row(club):
    return (CLUB_ROW * club - CLUB_ROW) & 0xFFFF


def screen_call(text, column, row, memory):
    return ('039D', text, column, row, DATA_SEG, 0xDD5C)


def zone_label(memory, flag):
    """`8A0F`: `Protect zone` while a match is shown and the flag is set; else the string the flag indexes."""
    if memory['ds'][0x0D91] and flag & 0xFF:
        return [screen_call(ZONE_TEXT, 0x13, 0x12, memory)]
    at = (NAMES_AT + 11 * signed(flag, 8)) & 0xFFFF
    return [screen_call(pstring(memory['ds'], at, 255), 0x13, 0x12, memory)]


def player_zone(memory, player):
    """`8A62`: nothing for a position below 2; a player with bit 7 of `p15[0xB]` shows the zone and `P`; else
    bit 8 of his club's byte `+0x39` is shown by `8A0F`."""
    if memory['p8'][8 * player + 6] < 2:
        return []
    if memory['p15'][15 * player + 0xB] & (1 << 6):
        return [screen_call(ZONE_TEXT, 0x13, 0x12, memory), screen_call(MARK_TEXT, 0x23, 0x12, memory)]
    tactics = memory['club'][(club_row(memory['p8'][8 * player]) + 0x39) & 0xFFFF]
    return zone_label(memory, 1 if tactics & (1 << 7) else 0)


def fixture(memory, week, place, value):
    """`E5EF`: the fixture of the club at `place` in `week`; returns the byte put into the caller's frame."""
    ds = memory['ds']
    club = ds[(0xD4FB + place) & 0xFFFF]
    at = (0xAE * club + 3 * week - 0xB1) & 0xFFFF
    entry = memory['calendar']
    ds[0xD6DD] = 0 if entry[at] in (1, 2, 9) else 1
    put_word(ds, 0xD086, 0)
    put_word(ds, 0xD6E6, club)
    put_word(ds, 0xD6E4, entry[(at + 1) & 0xFFFF])
    ds[0x0D29] = 1 if entry[(at + 2) & 0xFFFF] & 0x0F == 1 else 0
    return value & 0xFF


def crowd(memory, club, draw):
    """`2735`: a 32-bit number for the club's fixture of the week: (answer, the draw's bound)."""
    ds, game, calendar = memory['ds'], memory['game'], memory['calendar']
    week = game[0]
    at = (0xAE * club + 3 * week - 0xB1) & 0xFFFF
    value = ds[(D935 + club) & 0xFFFF]
    if not ds[0xD6DD]:
        factor = 8
    elif not calendar[at]:
        factor = 12
    else:
        factor = 15
    step = min(value // 18, 11)
    table = ds[TABLE_1022 + (12 if calendar[(at + 2) & 0xFFFF] & 0x0F else 0) + step]
    product = signed(factor * signed(table * value))
    product = signed(product * signed(0x1F - memory['club'][(club_row(club) + 0x36) & 0xFFFF]))
    quotient = abs(product) // 30 * (1 if product >= 0 else -1)
    return (quotient + draw) & 0xFFFFFFFF, [('076D', 999)]


def attribute_bars(memory, player):
    """`478C`: for each of the 22 numbers a bar of attribute 0x70 as long as the weighted skill."""
    ds = memory['ds']
    calls = [('052F', DATA_SEG, BAR_SOURCE, DATA_SEG, 0xDD5C)]
    if not player:
        return calls
    put_word(ds, 0xDD64, 0x70)
    row = 8 * player
    scale = memory['p8'][row + 4] + 1
    for number in range(1, 23):
        step = ds[TABLE_957D + 22 * memory['p8'][row + 7] + number]
        weight = ds[TABLE_96B1 + 22 * memory['p8'][row + 5] + step]
        length = ((weight * scale) & 0xFFFF) >> 8
        start = (160 * (number + 1) - 0x76) & 0xFFFF
        for i in range(length):
            memory['screen'][(start + 1 + 2 * i) & 0xFFFF] = ds[0xDD64]
    return calls


def percentage(value, total):
    """`5634`: (the text `part.hh` cut to 10, the calls): `value` as a percentage of `total`, two decimals."""
    value, total = signed(value), signed(total)
    if value == 0:
        scaled = 0
    else:
        divisor = max(total, 1)
        product = signed(value * 100)
        scaled = abs(product) // divisor * (1 if product >= 0 else -1)
    remainder = abs(scaled) % 100 * (1 if scaled >= 0 else -1)
    whole = abs(scaled) // 100 * (1 if scaled >= 0 else -1)
    decimals = bytearray(str(remainder).rjust(2).encode())
    if decimals[0:1] == b' ':
        decimals[0] = ord('0')
    head = b'L%d' % (whole & 0xFFFFFFFF)
    calls = [('190A', remainder, 2, 10), ('07C9', whole & 0xFFFFFFFF)]
    return (head + b'.' + bytes(decimals))[:10], calls


def player_record(memory, record, player, extra):
    """`6308`: the six bytes written at `record` (an offset in the region `out`)."""
    out = memory['out']
    out[(record + 4) & 0xFFFF] = memory['codes'][player]
    put_word(out, record, player)
    put_word(out, record + 2, extra)
    out[(record + 5) & 0xFFFF] = memory['p8'][8 * player + 7]


def history_entry(memory, player, club, manager, value):
    """`6350`: a new entry at the head of a manager's list, the older ones moved up (the last one is lost)."""
    history = memory['history']
    base = (BLOCK * manager - 0x233A) & 0xFFFF
    head = (base + ENTRY) & 0xFFFF
    moved = bytes(history[base:base + SHIFTED])
    history[head:head + SHIFTED] = moved
    history[head] = memory['codes'][player]
    put_word(history, head + 1, player)
    history[head + 3] = 1 if memory['ds'][0xDCB9 + manager] == club else 0
    history[head + 4] = value & 0xFF
    history[head + 5] = memory['p8'][8 * player + 1]
    put_word(history, head + 0x0B, word(memory['p15'], 15 * player))
    put_word(history, head + 0x0D, word(memory['p15'], 15 * player + 2))
    history[head + 6] = memory['p8'][8 * player + 7]
    put_word(history, head + 0x0F, memory['game'][1])
    history[head + 0x11] = memory['game'][0]


def refresh(memory, argument):
    """`791E`: `421A`, then `7826` for each of the five codes at `DS:1328`."""
    calls = [('421A', argument)]
    for i in range(1, 6):
        code = memory['ds'][TABLE_1327 + i]
        calls.append(('7826', code, (code + 7) & 0xFFFF))
    return calls


def save_week(memory, name):
    """`7991`: the week's save: the file name is `name`, a dot and the week number plus `DS:DCDA` less one."""
    ds, game = memory['ds'], memory['game']
    game[0] = (game[0] - 1) & 0xFF
    number = (game[1] + word(ds, 0xDCDA) - 1) & 0xFFFF
    filename = (name + b'.' + b'%d' % number)[:12]
    old_path = pstring(ds, 0xD73E, 80)
    path = pstring(ds, 0xD6EC, 255) + filename        # a directory of at most 68 and 12: within the 80 copied
    ds[0xD73F:0xD73F + len(path)] = path        # the saved name stays beyond the restored path's end
    calls = [('795A',), ('00C1', number), ('0DE2', path, filename, game[0])]
    ds[0xD73E] = len(old_path)
    ds[0xD73F:0xD73F + len(old_path)] = old_path
    game[0] = 0x3A
    return calls
