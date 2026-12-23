"""T653 (F648): what each key does at the week's boxes and questions, stated as a rule and compared with the machine code.

`run(box, keys, page, debt, code, demand)` -> (reads, outcome, page, nested). `nested`: F5 was pressed inside its own question; `reads` holds one (phase, page, code) for
every key taken and one for the box left waiting when the keys run out; `outcome` is None while it waits."""

ESC, RETURN, INSERT, PRINT = 1, 2, 13, 205
YES = (ord('Y'), ord('y'))
NO = (ord('N'), ord('n'), ESC)                  # the set `DS:A2CA` is `Y`, `y` and these


def step(code, key):
    """The wage code of the young player's screen after a key: Up and Right raise, Down and Left lower, wrapping 1..255."""
    if key in (5, 8):
        return 1 if code == 255 else code + 1
    if key in (6, 7):
        return 255 if code == 1 else code - 1
    if key in (9, 11):
        return 1
    if key in (10, 12):
        return 255
    return code


def takes_print(phase):
    """The boxes read through `232A:099B`, which keeps the key F5 for itself. The two "hit any key" messages do not."""
    return phase not in ('overrules', 'not enough')


def press(box, phase, key, page, code, demand, debt):
    """One key at the box in `phase`: (next phase or None, outcome, page, code)."""
    if phase == 'overrules':
        return None, 'sold', page, code
    if phase == 'not enough':
        return 'youth', None, page, code
    if phase == 'signed':
        return None, 'signed', page, code
    if phase == 'debt':
        return (None, 'closed', page, code) if key == ESC else (phase, None, page, code)
    if phase == 'youth':
        if key == ESC:
            return None, 'refused', page, code
        if key == INSERT:
            page = 1 - page
        code = step(code, key)
        if key == RETURN:
            return ('not enough' if code < demand else 'signed'), None, page, code
        return phase, None, page, code
    if key == INSERT:
        return phase, None, 1 - page, code
    if phase in ('retiring', 'retired'):
        return None, 'closed', page, code
    if phase == 'offer, free':
        return None, 'sold', page, code
    if phase == 'offer':
        if key in YES:
            return None, 'sold', page, code
        if key in NO:
            return ('overrules', None, page, code) if debt else (None, 'kept', page, code)
        return phase, None, page, code
    if key in YES:                                  # 'keep him?'
        return 'contract', None, page, code
    if key in NO:
        return None, 'released', page, code
    return phase, None, 0, code                     # the box is drawn again from its start: the first page


FIRST = {'offer': 'offer', 'offer, free': 'offer, free', 'youth': 'youth', 'keep': 'keep', 'retiring': 'retiring', 'retired': 'retired', 'debt': 'debt'}


def run(box, keys, page, debt, code, demand):
    phase, outcome, asking, nested = FIRST[box], None, 0, False     # `asking`: how many print questions are open, one over another
    if box in ('keep', 'retiring', 'retired'):
        page = 0                                    # `2FB1` starts on the first page
    reads = [(phase, page, code)]
    for key in keys:
        if asking:                                  # the print question on row 25
            if key == PRINT:                     # F5 asks over the question
                asking, nested = asking + 1, True
                reads.append(('print?', page, code))
                continue
            if key in YES:                          # printed; what was under it waits for another key
                asking -= 1
                reads.append(('print?' if asking else phase, page, code))
                continue
            if key not in NO:
                reads.append(('print?', page, code))
                continue
            asking -= 1
            if asking:                              # the question under it takes the key 0 and waits
                reads.append(('print?', page, code))
                continue
            key = 0                                 # no: the box gets the key 0
        elif key == PRINT and takes_print(phase):
            asking = 1
            reads.append(('print?', page, code))
            continue
        phase, outcome, page, code = press(box, phase, key, page, code, demand, debt)
        if phase is None or phase == 'contract':
            if phase == 'contract':                 # the dialog starts on the first page
                reads.append((phase, 0, code))
                outcome = 'contract'
            break
        reads.append((phase, page, code))
    return reads, outcome, page, nested
