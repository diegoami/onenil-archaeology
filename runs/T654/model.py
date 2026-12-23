"""T654 (F649): the message of `01EF:36E5`, its row and what answers it, as a rule. The staff moves after it are F222's and F563's."""
TEXT = ': your assistant has joined '
PROMPT = ' : hit any key'                 # `24BC:0702`: ` : ` and `hit any key`
WIDTH = 80
ATTRIBUTE = 3                            # `DS:A334`, as the program's data starts


def message(b, a):
    """The pstr built in `36E5`: B's name, the text, A's name (the names are `string[15]`: nothing is cut)."""
    return b + TEXT + a


def row25(b, a):
    """Row 25 while the message waits (`0702`, `0637`, `05C8`): centred, the smaller share of the blanks on the left."""
    line = message(b, a) + PROMPT
    return (' ' * ((WIDTH - len(line)) // 2) + line).ljust(WIDTH)


def told(club_b, humans):
    """Whether a message is shown: the club B is a human manager's (the kind is not asked here)."""
    return club_b in humans


def run(club_b, humans, keys):
    """(key reads, keys taken, returned): one read for a human B, answered by the first key, whatever it is."""
    if not told(club_b, humans):
        return 0, 0, True
    if not keys:
        return 1, 0, False
    return 1, 1, True
