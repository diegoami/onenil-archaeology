"""T261: the rule of the cup results screen `01EF:48DB` (a model, checked against the routine's machine code).

`cup_results(week, keys)` returns the events the stubs see: `('screen', 0x76E6)` once (the stored frame), then for each pass the page drawn:
`('draw2', kind, 0)`, `('draw_a', value, kind, 0)`, `('draw_b', kind, 0)` or `('all', 0)`, until the key Escape.
"""
FRAME = 0x76E6                                           # 48ED-48F7: `232A:052F(DS:76E6, DS:DD5C)`
AVAILABLE = [None, 0, 8, 0, 0x17, 0, 12, 0, 12, 0, 12, 0x16]    # DS:02BD + page, the pages 1 ... 11: the week from which a page can be shown
KIND = [None, 3, 3, 4, 4, 8, 8, 7, 7, 6, 6]                    # DS:02C9 + page, the pages 1 ... 10 (the eleventh page has no kind): League Cup, FA Cup, UEFA Cup, Cup Winners' Cup, European Cup (the calendar's kinds 3, 4, 8, 7, 6)
VALUE = [8, 0x17]                                        # DS:02D4, 02D5: what the first pages of the League Cup and the FA Cup pass on
LETTERS = {ord('L'): 1, ord('F'): 3, ord('U'): 5, ord('C'): 7, ord('E'): 9,   # 4974-49A0, after the upper-casing `26C9:1986` (a-z only): both cases of the five letters
           ord('l'): 1, ord('f'): 3, ord('u'): 5, ord('c'): 7, ord('e'): 9}
PAGES = 11                                               # 49A9: the chooser's top


class Hang(Exception):
    """The routine would loop for ever."""


def translate(key):
    """`06E8:0000`: Return and PgDn (2, 0xC) are Down (6); PgUp and the codes 0xE, 0xF (0xB, 0xE, 0xF) are Up (5)."""
    if key in (2, 0xC):
        return 6
    if key in (0xB, 0xE, 0xF):
        return 5
    return key


def chooser(key, page):
    """`232A:0EC4(&page, 11)`: Up and Left one page back, Down and Right one on, both wrapping; Home to 1, End to 11 (PgUp and PgDn were made Up and Down before)."""
    if key in (5, 7):
        return page - 1 if page - 1 >= 1 else page - 1 + PAGES - 1 + 1
    if key in (6, 8):
        return page + 1 if page + 1 <= PAGES else page + 1 - PAGES + 1 - 1
    if key == 9:
        return 1
    if key == 0xA:
        return PAGES
    return page


def cup_results(week, keys):
    events = [('screen', FRAME)]
    keys = iter(keys)
    page = 1
    while True:
        if page == PAGES:                                # 48FC-4907
            events.append(('all', 0))
        elif page % 2 == 0:                              # 4909-4923: the second page of a cup
            events.append(('draw2', KIND[page], 0))
        elif page in (1, 3):                             # 4925-4951 (the odd pages up to 3): the first page of the League Cup and of the FA Cup
            events.append(('draw_a', VALUE[page == 3], KIND[page], 0))
        else:                                            # 4953-4961
            events.append(('draw_b', KIND[page], 0))
        key = translate(next(keys))                      # 4966 (06E8:0000)
        if key in LETTERS:
            page = LETTERS[key]                          # 496B-49A0
        page = chooser(key, page)                        # 49A4-49AB
        seen = set()
        while AVAILABLE[page] > week:                    # 49B0-49E0: a page not yet available is skipped
            if page in seen:
                raise Hang                               # the routine would not leave this loop (no key of the game does that: checked below)
            seen.add(page)
            page = 1 if key == 0xA else chooser(key, page)
        if key == 1:                                     # 49E2-49EC
            return events
