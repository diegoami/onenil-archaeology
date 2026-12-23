"""T469: the rules of two routines of unknown role (a model, checked against the routines' machine code).

`rule(name, args, ds, regions, script)` returns (None, the calls to the stubs in order, ds, regions). `regions` holds the clubs' 62-byte rows (`rows`, where `DS:D7C2` points). The stubs are the screen routines `232A:052F`, `232A:041B` and `1B55:0EE3` (nothing is answered).
`0006:1E82()` is an empty far procedure. `01EF:49EE(page)` is the club browser's left list (F231): it draws the heading of the club of the page's first place and the places `page` ... `page + 15`.
"""
DS_SEG = 0x2864
PLACES, KINDS, BADGES = 0xD7D5, 0xA23C, 0xDCE6     # DS:D7D5 + i: the club at place i; DS:A23C + kind: a byte; DS:DCE6 + 16 kind: a 16-byte entry
SIZES = {'rows': 0x4000}


def signed_byte(v):
    v &= 0xFF
    return v - 256 if v > 127 else v


def rule(name, args, ds, regions, script):
    ds = bytearray(ds)
    rows = bytearray(bytes(regions.get('rows', b'')).ljust(SIZES['rows'], b'\0'))
    calls = []
    if name == '1E82':
        return None, calls, ds, {'rows': bytes(rows)}
    if name != '49EE':
        raise ValueError(name)
    page = args[0] & 0xFFFF
    calls.append(('052F', 0xDD5C, DS_SEG, 0x4E12, DS_SEG))
    club = ds[(PLACES + page) & 0xFFFF]
    if club == 0:
        raise ValueError('the club of the first place is 0: its row is outside the table')
    kind = signed_byte(rows[(club * 0x3E - 0x3E + 0x37) & 0xFFFF])
    calls.append(('041B', 0xDD5C, DS_SEG, 3, 3, ((kind << 4) + BADGES) & 0xFFFF, DS_SEG, ((0xFF00 if kind < 0 else 0) | ds[(kind + KINDS) & 0xFFFF])))      # the byte is pushed as a word: its high byte is the kind's sign extension
    if page + 15 < 0x10000:                    # the routine's word `page + 15` must not wrap below the page
        line = 5
        for place in range(page, page + 16):
            calls.append(('0EE3', 3, line, ds[(PLACES + place) & 0xFFFF]))
            line += 1
    return None, calls, ds, {'rows': bytes(rows)}
