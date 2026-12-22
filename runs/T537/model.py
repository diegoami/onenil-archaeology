"""T537 (F532): the rules of ten routines of segment `1B55`, checked against their machine code.

`memory` maps a region name to a `bytearray` (`ds` and what its far pointers name). A rule returns the calls to the
routines it does not run; `script` gives their answers.
"""
import struct

DATA_SEG = 0x2864
SCREEN = 0xDD5C                     # DS: the screen's far pointer, passed by address
CHIN = b'Large chin'                # cs:1D73
FORM_TEXT = b'\x02'                 # cs:2EF8
CHIN_PLAYER, CHIN_FLAG = 0x3BE, 0xDCD8
NAMES_A, TABLE_A = 0x8A0C, 0x0FE0   # DS: 16-byte strings and the index table of the staff words
NAMES_B = 0x9A2C                    # DS: 16-byte strings
LEAGUE_NAMES = 0xDCE6               # DS: 16-byte strings by division
MARKS, D93EC, D935 = 0xD9E5, 0x93EC, 0xD935
TEAM_FLAGS = 0x85E8                 # DS: 32 bytes a number, the second 16 when the club's bit is set
FACTORS = (0x935B, 0x93A0, 0x93C2, 0x937C)
SUMS = (0xD1D4, 0xD1D6, 0xD1D8, 0xD1DA)
FUNDS = 0xD676                      # DS: words at FUNDS + 4 k
FORMS = 0xDA92                      # DS: three bytes a club
CODES = 0x108B                      # DS


def word(region, at):
    return struct.unpack_from('<H', region, at & 0xFFFF)[0]


def put_word(region, at, value):
    struct.pack_into('<H', region, at & 0xFFFF, value & 0xFFFF)


def signed(value, bits):
    value &= (1 << bits) - 1
    return value - (1 << bits) if value >> (bits - 1) else value


def toward_zero(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b > 0) else -q


def text16(memory, at):
    """The string at `DS:at`, as `0B6D` with a limit of 15 copies it."""
    ds = memory['ds']
    n = min(ds[at & 0xFFFF], 15)
    return bytes(ds[(at + 1) & 0xFFFF:(at + 1 + n) & 0xFFFF])


def pascal(memory, at):
    ds = memory['ds']
    n = ds[at & 0xFFFF]
    return bytes(ds[(at + 1) & 0xFFFF:(at + 1 + n) & 0xFFFF])


def club_row(club):
    return (62 * club - 62) & 0xFFFF


def say(text, row, column):
    return ('0283', text, row & 0xFF, column & 0xFF)


def show_screen(source):
    return ('052F', DATA_SEG, source, DATA_SEG, SCREEN)


def staff_word(memory, staff, row, column):
    """`1D7E`: the word for a staff record's skill and value."""
    record = memory['staff']
    skill = signed(max(record[(4 * staff + 3) & 0xFFFF], 1), 8)
    value = min(record[(4 * staff + 2) & 0xFFFF], 0xB0)
    if staff == CHIN_PLAYER and memory['ds'][CHIN_FLAG] == 9:
        text = CHIN
    elif skill == 1:
        text = text16(memory, NAMES_A + 16 * memory['ds'][TABLE_A + 1 + toward_zero(value - 1, 8) + 1])
    else:
        at = TABLE_A + 12 * skill + toward_zero(value - 1, 16) + 1
        text = text16(memory, NAMES_A + 16 * memory['ds'][at & 0xFFFF])
    text = text[:1].upper() + text[1:]
    return [say(text, row, column)]


def staff_line(memory, staff, row, column):
    """`1E90`: the staff record's name, then the letter `DCD4` gives, left of it."""
    at = (11 * staff) & 0xFFFF
    name = bytes(memory['names'][at + 1:at + 1 + memory['names'][at]])
    return [say(name, row, column),
            say(bytes([memory['d4'][staff]]), row, column - (memory['names'][at] + 1))]


def club_staff(memory, club):
    """`1F46`: the club's four staff, each with his line, his post's word and his skill word."""
    calls = [show_screen(0x39AA), ('0EE3', club, 2, 0x22)]
    row = 4
    for k in range(5):
        staff = word(memory['club'], club_row(club) + 0x28 + 2 * k)
        if staff:
            calls += staff_line(memory, staff, row, 0x35)
            calls.append(say(pascal(memory, NAMES_B + 16 * memory['d0'][staff]), row + 1, 0x35))
            calls += staff_word(memory, staff, row + 2, 0x35)
        row += 4
    return calls


def mark_value(memory, club):
    """`2700`: a club's byte at `DS:D9E5` times a thousand."""
    return memory['ds'][(MARKS + club) & 0xFFFF] * 1000


def club_report(memory, club, flag, script):
    """`2EFA`: the club's page."""
    ds, rows = memory['ds'], memory['club']
    row = club_row(club)
    calls = [show_screen(0x23D8)]
    for i in range(1, 4):
        calls.append(('041B', ds[(FORMS + 3 * club + i) & 0xFFFF], FORM_TEXT, 6, ds[CODES + i]))
    calls.append(('0F3B', club, 4, 0x35))
    calls.append(say(pascal(memory, NAMES_B + 16 * memory['d7b6'][club - 1]), 8, 0x35))
    calls.append(say(pascal(memory, LEAGUE_NAMES + 16 * signed(rows[(row + 0x37) & 0xFFFF], 8)), 0x0A, 0x35))
    for value, line in ((rows[(row + 0x36) & 0xFFFF], 0x0C), (mark_value(memory, club), 0x0E)):
        calls.append(('07C9', value))
        calls.append(say(b'N%d' % value, line, 0x35))
    step = min(toward_zero(ds[(D935 + club) & 0xFFFF], 0x12), 0x0B)
    calls.append(say(pascal(memory, NAMES_A + 16 * ds[(D93EC + step) & 0xFFFF]), 0x10, 0x35))
    value = rows[(row + 0x32) & 0xFFFF]
    calls.append(('07C9', value))
    calls.append(say(b'N%d' % value, 0x12, 0x35))
    human = club in (ds[0xDCBA], ds[0xDCBB])
    game = memory['game']
    if not (flag & 0xFF or human or game[0x19] == club or game[0x1A] == club):
        return calls
    calls.append(show_screen(0x2522))
    put_word(ds, 0xDD64, 0x70)
    if human:
        which = 1 if ds[0xDCBA] == club else 2
        at = 0x5E * which
        funds = word(memory['managers'], at - 0x0C) | word(memory['managers'], at - 0x0A) << 16
        calls.append(('101E', funds, 0x14, 0x36))
    else:
        calls.append(('357B', club))
        calls.append(('101E', script['357B'], 0x14, 0x36))
    calls.append(('364E', club))
    calls.append(('101E', script['364E'], 0x16, 0x36))
    return calls


def averages(memory, club, script):
    """`311E`: the four sums of the first eleven's players who are available, each a sixteenth of eleven."""
    ds, p15 = memory['ds'], memory['p15']
    row = club_row(club)
    for at in SUMS:
        put_word(ds, at, 0)
    calls = []
    for place in range(11):
        player = word(memory['club'], row + 2 * place)
        calls.append(('4F89', player))
        if script['4F89'].get(player, 0) & 0xFF:
            continue
        base = 15 * player
        energy = signed(p15[(base + 8) & 0xFFFF], 8)
        confidence = min(signed(p15[(base + 6) & 0xFFFF], 8), 0x20)
        put_word(ds, 0xD1D4, word(ds, 0xD1D4) + confidence)
        if energy > 0:
            put_word(ds, 0xD1D6, word(ds, 0xD1D6) + signed(p15[(base + 7) & 0xFFFF], 8))
        calls.append(('4E0C', player))
        put_word(ds, 0xD1DA, word(ds, 0xD1DA) + (script['4E0C'].get(player, 0) & 0xFF))
        put_word(ds, 0xD1D8, word(ds, 0xD1D8) + energy)
    for at in SUMS:
        put_word(ds, at, word(ds, at) // 11)
    put_word(ds, 0xD1D4, max(word(ds, 0xD1D4), 1))
    return calls


def finances(memory, club, script):
    """`321F`: `50EB`, the three bars of the funds and the sum of the wage answers of the grown first eleven."""
    ds = memory['ds']
    calls = [('50EB', club, 1, 0)]
    for k in range(1, 4):
        put_word(ds, FUNDS + 4 * k, word(ds, FUNDS + 4 * k) >> 2)
    for k in range(4):
        if word(ds, FUNDS + 4 * k) > 0x100:
            put_word(ds, FUNDS + 4 * k, 0x100)
        calls.append(('0203', k + 9, 0x27, word(ds, FUNDS + 4 * k) >> 4))
    total = 0
    for place in range(11):
        player = word(memory['club'], club_row(club) + 2 * place)
        if player and memory['p8'][(8 * player + 1) & 0xFFFF] > 0x11:
            calls.append(('485D', player))
            total = (total + script['485D'][player]) & 0xFFFFFFFF
    put_word(ds, 0xDD64, 0x70)
    calls.append(('101E', total, 0x0E, 0x36))
    return calls


def team_page(memory, club, script):
    """`3323`: the main screen's view of a club."""
    ds, rows = memory['ds'], memory['club']
    ds[0x0D90] = 3
    calls = [show_screen(0x3B82), ('0EE3', club, 1, 0x17)]
    tactics = rows[(club_row(club) + 0x39) & 0xFFFF]
    for number in range(1, 9):
        on = 1 if tactics & (1 << (number - 1)) else 0
        calls.append(say(pascal(memory, TEAM_FLAGS + 32 * number + 16 * on), number + 0x0F, 0x35))
    calls.append(('10AF', club))
    calls.append(say(script['10AF'], 2, 0x35))
    calls += averages(memory, club, script)
    for at, table, line in zip(SUMS, FACTORS, range(4, 8)):
        index = ds[(table + word(ds, at)) & 0xFFFF]
        calls.append(say(pascal(memory, NAMES_A + 16 * index), line, 0x35))
    return calls + finances(memory, club, script)


def sundries(memory, club, script):
    """`35F5`: (the value, the call): half of the staff's byte and `265B`, times ten thousand."""
    staff = word(memory['club'], (62 * club - 14) & 0xFFFF)
    total = (memory['staff'][(4 * staff + 2) & 0xFFFF] + script['265B']) & 0xFFFF
    half = toward_zero(signed(total, 16), 2)
    return (half * 10000) & 0xFFFFFFFF, [('265B', club)]


def handout(memory, club, script):
    """`38CA`: a quarter of `35F5`'s value, toward zero."""
    value, calls = sundries(memory, club, script)
    return toward_zero(signed(value, 32), 4) & 0xFFFFFFFF, calls
