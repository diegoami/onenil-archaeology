"""T628 (F623): the rule of the main menu and of the season viewer by the current manager's club `c = DS:DCB9[m]` (0: no club), as event lists. `m` is the game record's byte 4 (the manager whose turn it is).

An event is (the routine, its words). The addresses are those of the listing."""

LINE_ONE_HUMAN, LINE_FIRST_OF_TWO, LINE_SECOND = 0x5A28, 0x5A4E, 0x59EE
BOTTOM_WITH_CLUB, BOTTOM_WITHOUT = 0x132E, 0x145E
BUFFER = 0xDD5C
# the rows whose routine the menu calls whatever the club (`0006:1CFF-1E78`)
ALWAYS = {8: ('4743', 1), 10: ('48DB',), 12: ('07A1', 2), 13: ('1D7A',), 14: ('0F7B',), 15: ('1A67',), 16: ('07A1', 5), 17: ('10BF',), 5: ('0EA4',), 6: ('1569',), 18: ('38EF',)}
FIRST_CALL = {'0EA4': '0E7D', '1569': '0098', '38EF': '052F'}         # what a row's routine does first with a club; without one it returns at once


def panel(s):
    """`0006:1197`: the box and the manager's name; with no club nothing more. With a club only the calls that carry the club are stated (F224 reads the rest)."""
    head = [('052F', 0x69C4), ('041B', 7, 11 * s['manager'], 5, 3, BUFFER)]
    if not s['club']:
        return head
    return head + [('0EE3', s['club'], 3, 3), ('40DF', s['club'], s['week'] + 1)]


def club_block(s):
    """`1BFE` / `15C6`: the club's view (`1B55:345A(club, 1)`), or `144B` for a manager with none: the sacked notice, then by the offer byte `+0x18 + m`."""
    if s['club']:
        return [('345A', s['club'], 1)]
    if s['offer']:
        return [('052F', 0x5066), ('052F', 0x55D6), ('0EE3', s['offer'], 14, 29)]
    return [('052F', 0x5066), ('052F', 0x516E)]


def title_line(s):
    """`1B81-1BBE`: by the number of humans and whose turn it is (not by the club)."""
    if s['humans'] == 1:
        return LINE_ONE_HUMAN
    return LINE_FIRST_OF_TWO if s['turn'] == 1 else LINE_SECOND


def bottom(s):
    """`1C2E`."""
    return BOTTOM_WITH_CLUB if s['club'] else BOTTOM_WITHOUT


def draw_menu(s):
    """One drawing of the main menu up to the read of a key (`1B60-1C5C`)."""
    head = [('052F', 0x45E6), ('052F', 0x4342), ('052F', title_line(s)), ('795A',), ('041B', 11, None, 2, 71, BUFFER), ('0203', s['cursor'] + 4, 59, 20)]
    return head + panel(s) + club_block(s) + [('052F', bottom(s)), ('0F8B', 0xE0, 18)]


def press(s, key):
    """What the key does (`1C61-1E78`): (the cursor `DS:00E0`, the turn, the calls)."""
    row, turn, club = s['cursor'], s['turn'], s['club']
    if key == 0x20:                                    # 1C61: the space bar is Return on the row 3, and the cursor moves there
        row, key = 3, 2
    if row == 2 and turn != 2:                         # 1C72: the row 2 is a rule for the first manager: the key is queued again
        return row, turn, [('0783', key)]
    if key == 0xD2:
        return row, turn, [('0E40',)]
    if key == 0xCF:
        return row, turn, [('0DE2',)]
    if key == 0x0D:
        return row, turn, [('3108',)]
    if key in (0x54, 0x74) and club:                  # 1CC0-1CD4
        return row, turn, [('966F', club)]
    if key != 2:
        return row, turn, []
    if row == 1:
        if s['humans'] == 1 or turn == 2:
            return row, turn, [('4D08',)] + ([('0783', 0xCF)] if s['autosave'] else [])
        return row, turn + 1, []
    if row == 2:
        return 1, turn - 1, []
    if row == 3:
        return row, turn, [('CBF0', 1)] if club else []
    if row == 4:
        if not club:
            return row, turn, []
        calls = [('40DF', club, s['week'] + 1), ('0098', s['no_game'], b'No game this week')]
        return row, turn, calls if s['refused'] else calls + [('07A1', 4)]
    if row == 7:
        return row, turn, [('3524',)] if club else []
    if row == 9:
        return row, turn, [('3EE3', s['week'], 0)]
    if row == 11:
        return row, turn, [('42D7', s['week'] + 1)]
    return row, turn, [ALWAYS[row]] if row in ALWAYS else []


def one_pass(s):
    """One pass of `1B52`: the drawing, then what the key pressed does."""
    row, turn, calls = press(s, s['key'])
    return {'calls': draw_menu(s) + calls, 'cursor': row, 'turn': turn}


def viewer(s):
    """`0006:14E2` with Escape: the file's tests and loads, the drawing (the same panel and the same club test), the menu of seven rows, the loads back."""
    draw = [('052F', 0x4C6E), ('052F', 0x4342), ('795A',), ('041B', 11, None, 2, 71, BUFFER), ('0203', s['viewer_row'], 59, 20)] + panel(s)
    draw += [('0507', 0, 1, 19, 11, 23)] + club_block(s) + [('052F', 0x6322), ('052F', 0x4C4A), ('0F8B', 0x28, 7)]
    return [('1250',), ('0098', 0), ('0DE2',), ('7A5D',)] + draw + [('1054',), ('7A5D',), ('1054',)]


def first_call(row_routine, club):
    """What `0EA4`, `1569`, `38EF` do first: nothing when the manager has no club."""
    return [FIRST_CALL[row_routine]] if club else []


def division(club, level):
    """`4743`, `3EE3`, `1D7A`: the division shown first: the manager's club's league level + 1, the first division with no club."""
    return level + 1 if club else 1


def squad_mode(viewer_flag, own, chosen):
    """`0F98`: the squad screen's mode (0: view only, 2: with the bid): the viewer, the manager's own club or no club give 0."""
    return 0 if viewer_flag or own == chosen or not own else 2
