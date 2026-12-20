"""T388: the rule of the match set-up's screen routine `1998:045C(head, end)` (a model, checked against the routine's machine code).

`rule(name, args, st, script)`: `args` = (end, head) in the order pushed (`[bp+8]`, `[bp+6]`), `st` {'ds': the 64 KiB data segment, 'regions': players, plist, rec16, clubs, game, 'frame', 'ax'}, `script` {'0273': [AL], '724A': [AX], '5C6E': [AX]}: the answers of the helpers.
Every callee is a stub; a call is (its name, the words it reads, in the order pushed; a far pointer is (segment, offset) with the data segment 0x2864, the stack segment 0x9000, the code segment 0x1998).
The routine's own writes are two: `DS:DD64` := 4 (a word) and `DS:DE88` := 0. It returns (None, the calls made in order, the state after).
"""
DS = 0x2864
SS = 0x9000
CS = 0x1998
BP = 0xFFE6                 # the routine's frame pointer in the harness (two words of arguments, a far call, `enter`)
SCREEN = 0xDD5C             # DS:DD5C, the far pointer of the working screen; DS:DD58 the shown one
SIZE = 0xFA0                # 80 * 25 * 2
HALF_FLAG = 0xD18           # DS:D18, which copy of the screen is restored
COPY_A, COPY_B, TARGET = 0xD096, 0xD092, 0xD08E      # the far pointers (DS:D096, D092 and D08E)
SHOWN = 0xDD58
NO_HEAD = 0xD075            # DS:D075, a flag that skips the line-ups
FIXTURE = 0xD6E4            # DS:D6E4 and D6E6: the clubs of the two sides
LINEUP = 0xD142             # DS:D142, a player id (a word) to show first
TABLE_A, TABLE_B = 0xD66, 0xD64                      # DS:0D66 + j and 0D64 + k
COLUMN = 0xD62              # DS:0D62 + k
ROW = 0xD60                 # DS:0D60 + k
NUMBERS = 0xD0D2            # DS:D0D2 + 10 k + j
GROUPS = 0xD0C8             # DS:D0C8 + k
SLOTS = 0xD0E3              # DS:D0E3 + 33 k + 3 m, the 11 lines of each side
KINDS = 0x8708              # DS:8708 + the byte +6 of a player's 8-byte record
WRITE_WORD, WRITE_BYTE = 0xDD64, 0xDE88
REGION_SEG = {'rec16': 0x5C00, 'clubs': 0x5400}      # the segments the pointers of the two regions that are only pushed hold
OFFSETS = {'players': 0x20, 'plist': 0x10, 'rec16': 0x30, 'clubs': 0x40, 'game': 0x14}      # the offsets the far pointers hold
CLUB_SIZE = 0x3E


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    players = st['regions']['players']
    plist = st['regions']['plist']
    game = st['regions']['game']
    queue = {k: list(v) for k, v in script.items()}
    end, head = args
    calls = []

    def byte(at):
        return ds[at & 0xFFFF]

    def word(at):
        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8

    def far(at):
        return word(at + 2), word(at)          # (segment, offset)

    def helper(stub, *words):
        calls.append((stub, *words))
        return (queue.get(stub) or [0]).pop(0)

    def move(source):
        helper('0A12', *far(source), *far(TARGET), SIZE)

    def text(source):
        helper('052F', DS, source, DS, SCREEN)

    if name != '045C':
        raise KeyError(name)
    move(COPY_A if byte(HALF_FLAG) else COPY_B)
    text(0x66B4 if head & 0xFF else 0x4EDA)
    text(0x35AC)
    helper('02DF', DS, SCREEN)
    if byte(NO_HEAD):
        text(0x6188)
    else:
        helper('0338')
        if helper('0273', word(FIXTURE + 2), game[OFFSETS['game']]) & 0xFF:
            helper('039A')
        if word(LINEUP):
            text(0x1B30)
            number = word(LINEUP)
            shown = helper('724A', number, players[OFFSETS['players'] + number * 8 + 6])
            helper('0C6F', shown, SS, BP - 0x104, number & 0xFF00 | plist[OFFSETS['plist'] + number])
            helper('041B', shown, SS, BP - 0x104, 0x16, 0x2B, DS, SCREEN)
            helper('44DC', SS, BP - 0x104, number)
            helper('039D', SS, BP - 0x104, 0x16, 0x2D, DS, SCREEN)
        for k in range(2):
            for j in range(9):
                helper('07C9', SS, BP - 0x104, 0, byte(NUMBERS + 10 * k + j))
                helper('030C', byte(TABLE_A + j), SS, BP - 0x104, j + 9, byte(TABLE_B + k), DS, SCREEN)
        helper('03DB', DS, 0xD1C0, 0x13, 'BP')
        helper('03DB', DS, 0xD1C4, 0x14, 'BP')
    for k in range(2):
        club = word(FIXTURE + 2 * k)
        helper('041B', byte(GROUPS + k), REGION_SEG['rec16'], (OFFSETS['rec16'] + 16 * club - 16) & 0xFFFF, 7, byte(ROW + k), DS, SCREEN)
        for m in range(1, 12):
            line = SLOTS + 33 * k + 3 * m
            player = word(line)
            if not player:
                continue
            helper('0C6F', byte(KINDS + players[OFFSETS['players'] + player * 8 + 6]), SS, BP - 0x108, player & 0xFF00 | plist[OFFSETS['plist'] + player])
            helper('0BD2', CS, 0x455)
            helper('44DC', SS, BP - 0x208, player)
            helper('0BD2', SS, BP - 0x208)
            helper('041B', byte(KINDS + players[OFFSETS['players'] + player * 8 + 6]), SS, BP - 0x108, m + 0xB, byte(COLUMN + k), DS, SCREEN)
            ds[WRITE_WORD], ds[WRITE_WORD + 1] = 4, 0
            quantity = byte(line + 2)
            if quantity <= 0x80:
                helper('07C9', SS, BP - 0x108, 0, quantity)
            else:
                club_pointer = (REGION_SEG['clubs'], (OFFSETS['clubs'] + CLUB_SIZE * club - CLUB_SIZE) & 0xFFFF)
                if helper('5C6E', player, *club_pointer):
                    helper('039D', CS, 0x457, m + 0xB, byte(COLUMN + k) + 0xE, DS, SCREEN)
                else:
                    helper('039D', CS, 0x459, m + 0xB, byte(COLUMN + k) + 0xD, DS, SCREEN)
                helper('07C9', SS, BP - 0x108, 0, quantity - 0x80)
            helper('0283', SS, BP - 0x108, m + 0xB, byte(COLUMN + k) + 0x12, DS, SCREEN)
    helper('0A12', *far(SCREEN), *far(SHOWN), SIZE)
    if end & 0xFF:
        helper('099B')
    ds[WRITE_BYTE] = 0
    return None, calls, {'ds': ds, 'regions': {k: bytes(v) for k, v in st['regions'].items()}, 'frame': bytearray(st['frame'])}
