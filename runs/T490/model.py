"""T490: plain readings of `26C9:092C` and `24BC:141F`."""


def drive_directory(path, current, drive, maxlen):
    """`26C9:092C(drive, dest, maxlen)`: the DOS calls made and the string stored. `drive` 0 asks DOS for the current drive; the
    letter is 40h plus the number; a failed AH=47h leaves the path empty; at most `maxlen` characters (0 is no limit: LOOP wraps)."""
    calls = []
    number = drive & 0xFF
    if not number:
        calls.append(('19',))
        number = (current + 1) & 0xFF
    calls.append(('47', number))
    whole = (bytes([(0x40 + number) & 0xFF]) + b':\\' + (path or b'')).split(b'\0')[0]       # the copy stops at the first NUL: drive C0h gives letter 0
    text = whole[:maxlen or len(whole)]
    return calls, text


def current_directory(path, current):
    """`24BC:141F(dest)`: the current drive's directory with a trailing backslash, cut to 68 characters."""
    calls, text = drive_directory(path, current, 0, 0x44)
    if text[-1:] != b'\\':
        text = (text + b'\\')[:0x44]
    return calls, text
