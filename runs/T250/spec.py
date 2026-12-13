"""The crafted history records of T250: plain numbers (clubs, colours, levels, places, rounds), no byte of the original's.

A record is 0x3B bytes (F182): bytes 0 ... 11 the cups' clubs (byte 2k - 6 and 2k - 5 for the kinds k = 3, 4, 6, 7, 8), 12 ... 23 their colours (byte 2k + 6 + j), 0x18 ... 0x26 the
champions (three clubs of each of the five divisions), 0x27 the year word, 0x29 ... 0x31 the entry of the first human manager (level, place, club, then at +3, +4, +6, +7, +8 how far
the club went in each cup), 0x32 ... 0x3A the entry of the second.
"""
OWN = 0x82          # the club of the game's manager (Blackburn R in the pre-league28 save): the entry's club in most records
KINDS = (3, 4, 6, 7, 8)
ENTRY_AT, ENTRY_SIZE, YEAR_AT, CHAMPIONS_AT, RECORD_SIZE = 0x29, 9, 0x27, 0x18, 0x3B

# each record: year, cups {kind: (club at byte 2k - 6, club at byte 2k - 5, colour at 2k + 6, colour at 2k + 7)}, champions [[3 clubs] x 5], entry (level, place, club, far {kind: v})
SPEC = [
    dict(year=2008, cups={3: (0x66, 0x6C, 3, 2), 4: (0x6B, 0x45, 12, 14), 6: (0x0B, 0x17, 6, 5), 7: (0x7B, 0x62, 4, 3), 8: (0x72, 0x7E, 2, 12)},
         champions=[[0x42, 0x02, 0x0F], [0x7A, 0x68, 0x61], [0x71, 0x77, 0x8B], [0x81, 0x7F, 0x97], [0x94, 0xA0, 0xA3]],
         entry=(2, 1, OWN, {3: 1, 4: 2, 5: 2, 6: 1, 7: 1, 8: 1})),
    dict(year=2007, cups={5: (0x62, 0x6B, 3, 4), 3: (0x6C, 0x66, 14, 3), 4: (0x45, 0x6B, 2, 12), 6: (0x17, 0x0B, 5, 6), 7: (0x62, 0x7B, 3, 4), 8: (0x7E, 0x72, 12, 2)},
         champions=[[0x0F, 0x42, 0x02], [0x61, 0x7A, 0x68], [0x8B, 0x71, OWN], [0x97, 0x81, 0x7F], [0xA3, 0x94, 0xA0]],
         entry=(3, 3, OWN, {3: 3, 4: 4, 6: 3, 7: 3, 8: 3})),
    dict(year=2006, cups={3: (0x66, 0x0B, 3, 3), 4: (0x6C, 0x17, 12, 12), 6: (0x45, 0x62, 6, 6), 7: (0x7B, 0x72, 4, 4), 8: (0x7E, 0x6B, 14, 14)},
         champions=[[0x42, 0x0F, 0x02], [OWN, 0x68, 0x7A], [0x77, 0x71, 0x61], [0x7F, 0x97, 0x81], [0xA0, 0x94, 0xA3]],
         entry=(1, 5, OWN, {3: 5, 4: 6, 6: 5, 7: 5, 8: 5})),
    dict(year=2005, cups={3: (0x0B, 0x66, 3, 2), 4: (0x17, 0x6C, 12, 14), 6: (0x62, 0x45, 6, 5), 7: (0x72, 0x7B, 4, 3), 8: (0x6B, 0x7E, 2, 12)},
         champions=[[0x02, 0x0F, 0x42], [0x68, 0x7A, 0x61], [0x71, 0x8B, 0x77], [0x81, 0x97, 0x7F], [0xA3, 0xA0, 0x94]],
         entry=(4, 16, OWN, {3: 7, 4: 8, 6: 2, 7: 7, 8: 9})),
    dict(year=2004, cups={3: (0x66, OWN, 3, 2), 4: (OWN, 0x6C, 12, 14), 6: (0x45, 0x0B, 6, 5), 7: (0x7B, OWN, 4, 3), 8: (OWN, 0x7E, 2, 12)},
         champions=[[0x42, 0x02, 0x0F], [OWN, 0x7A, 0x68], [0x71, 0x77, 0x61], [0x7F, 0x97, 0x81], [0xA0, 0x94, 0xA3]],
         entry=(1, 2, OWN, {3: 6, 4: 6, 6: 0, 7: 9, 8: 9})),
    dict(year=2003, cups={3: (0x66, 0x6C, 3, 2), 4: (0x6B, 0x45, 12, 14), 6: (0x0B, 0x17, 6, 5), 7: (0x7B, 0x62, 4, 3), 8: (0x72, 0x7E, 2, 12)},
         champions=[[0x42, 0x02, 0x0F], [0x7A, 0x68, 0x61], [0x71, 0x77, 0x8B], [0x81, 0x7F, 0x97], [0x94, 0xA0, 0xA3]],
         entry=(0, 0, 0, {})),
    dict(year=2002, cups={}, champions=[[0x42, 0x02, 0x0F], [0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]],
         entry=(0, 1, OWN, {5: 4})),
    dict(year=2001, cups={}, champions=[[0x42, 0, 0], [0x7A, 0, 0], [0, 0, 0], [0, 0, 0], [0x94, 0xA0, 0xA3]],
         entry=(3, 7, OWN, {3: 1, 4: 2, 6: 3, 7: 5, 8: 7})),
]


def record_bytes(spec):
    r = bytearray(RECORD_SIZE)
    for k, (a, b, ca, cb) in spec['cups'].items():
        r[2 * k - 6], r[2 * k - 5], r[2 * k + 6], r[2 * k + 7] = a, b, ca, cb
    for i, three in enumerate(spec['champions']):
        r[CHAMPIONS_AT + 3 * i:CHAMPIONS_AT + 3 * i + 3] = bytes(three)
    r[YEAR_AT:YEAR_AT + 2] = spec['year'].to_bytes(2, 'little')
    level, place, club, far = spec['entry']
    r[ENTRY_AT:ENTRY_AT + 3] = bytes([level, place, club])
    for k, v in far.items():
        r[ENTRY_AT + k] = v
    return bytes(r)
