"""T493 (F488): the rules of nine routines of the library unit `24BC`, checked against their machine code.

Each rule takes what its routine reads and answers what it writes and what it calls. Strings are Pascal strings
(`bytes` without the length byte).
"""
LIMIT = 80                  # the runtime's copy cuts a string to 80 characters here
SPACE = b' '                # the one-character string at cs:00E2
CELLS = 0x7D0               # 2,000 words: an 80 by 25 text screen
BLANK = 0x0200              # the word the clear writes: attribute 2, character 0
GRAPHICS = 0x19             # DS:F872 above this: the drawn (graphics) paths


def cut(s, limit=LIMIT):
    return s[:limit]


def repeated(char, count):
    """`0534`: `count` copies of the byte, cut to 80."""
    return cut(bytes([char]) * count)


def centred(text, width):
    """`00E4`: the string padded on both sides to `width` (a byte)."""
    s = cut(text)
    spare = width - len(s)
    pad = repeated(0x20, spare >> 1) if spare >= 2 else b''
    joined = pad + s + pad
    result = cut(joined)
    if len(result) < width:
        result = cut(result + SPACE)
    return result


def reversed_cells(source):
    """`0294`: the writes {offset from the destination: byte}: the last character at 0, each earlier one two below."""
    return {-2 * i: source[len(source) - 1 - i] for i in range(len(source))}


def direction_after(source, before):
    """`0294`: an empty string jumps past the `std`, so the flag stays as the caller left it; else it stays set."""
    return True if source else before


def draw(text, attribute, position, mode, columns, width, height):
    """`02B2`: (the writes to the text screen {offset: byte}, the calls).

    `position` is 1-based; `mode` is `DS:F872`, `columns` `DS:E0DC`, `height` `DS:E0E8`.
    """
    if mode > GRAPHICS:
        x = position % columns
        y = ((position // columns) * height) & 0xFFFF
        return {}, [('1CEC', bytes([len(text)]) + text, attribute & 15, (attribute & 0xFFFF) >> 4, y, x)]
    start = (2 * position - 2) & 0xFFFF
    writes = {}
    for i in range(len(text)):
        writes[(start + 2 * i + 1) & 0xFFFF] = attribute & 0xFF
    for i, byte in enumerate(text):
        writes[(start + 2 * i) & 0xFFFF] = byte
    return writes, []


def clear(mode):
    """`036D`: (the words written to the screen, the calls); `DS:A33A` := 1 either way."""
    if mode > GRAPHICS:
        return 0, [('1B30', 0, mode, 0)]
    return CELLS, []


def report(text, flag):
    """`039D`: (the answer: the flag's low byte, the calls)."""
    calls = [('066F', bytes([len(cut(text))]) + cut(text))] if flag & 0xFF else []
    return flag & 0xFF, calls


def fatal(text):
    """`06BE`: the message is shown and the program ends with code 0."""
    return [('066F', bytes([len(cut(text))]) + cut(text)), ('0116', 0)]


def mouse_move(x, y):
    """`08C0`: DOS interrupt 0x33, function 4 (set the pointer to x, y)."""
    return [('00B2', 0x33, (4, x & 0xFFFF, y & 0xFFFF))]


def mouse_limits(left, right, top, bottom):
    """`08E5`: functions 7 (horizontal range, both doubled by the routine) and 8 (vertical range)."""
    return [('00B2', 0x33, (7, (2 * left) & 0xFFFF, (2 * right) & 0xFFFF)),
            ('00B2', 0x33, (8, top & 0xFFFF, bottom & 0xFFFF))]
