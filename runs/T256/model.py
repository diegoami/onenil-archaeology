"""T256: the rule of the path splitter `24BC:14EE`, as the finding states it (a model, checked against the routine's machine code).

`split_path(path, cwd, ext, stale)` -> (directory part, name part): the strings the routine stores into the 82-byte path record
(F242): the directory at the record's start (68 characters at most), the name at +0x45 (12 at most).
"""

# the set `DS:A4AC` (32 bytes, one bit per character; the checker compares it with the data listing): not the blank, `"`, `+`, `,`, `/`, `;`, `<`, `=`, `>`, `[`, `]`, `|`, DEL
VALID = {ord(c) for c in "!#$%&'()*-.:?@\\^_`{}~0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"}


class Hang(Exception):
    """The routine never returns: the loop at 16B0 finds the same string again and again."""


def split_path(path, cwd='C:\\ONENIL\\', ext='', stale=0):
    """The routine's two outputs (strings, characters as the routine stores them). `cwd` is `DS:E080` (drive, directory, a final `\\`;
    68 characters at most: `1EEE` stores it with that limit), `ext` the string at `DS:A3F2` (the default extension; empty in the image).
    `stale` is the byte the routine finds past the end of the string `d` when it reads its characters 2 and 3 (the frame's bytes that no
    store has set): `X:name` and `\\name` give a `d` of 2 and 1 characters. Raises `Hang` where the routine never returns."""
    def at(text, k):
        return text[k - 1] if k <= len(text) else chr(stale)

    p = path[:80]
    if p == '':
        p = '*'                                                    # 1514
    p = ''.join(c.upper() if 'a' <= c <= 'z' else c for c in p)    # 005A: a-z only
    p = ''.join(c if ord(c) in VALID else '' for c in p)           # 1540-1587: the characters outside the set become blanks, and the blanks go
    n = p.rfind('\\') + 1                                          # 1592: the last backslash
    if n == 0:
        n = p.find(':') + 1                                        # 15A6: else the first colon
    if n == 0:
        directory = cwd                                            # 1756: no directory part: the current directory
    else:
        d = p[:n]                                                  # 15C1: the part through the separator
        p = p[n:]                                                  # 15E6: and the rest
        if at(d, 2) != ':':                                        # 15F8
            d = (cwd[:2] + d)[:80]                                 # 15FF-1626: the current drive's `X:` in front (stored with the limit 0x50)
        if at(d, 3) != '\\':                                       # 162B
            if d[0] == cwd[0]:                                     # 1632: the current drive: the current directory
                d = (cwd + d[2:])[:80]                             # 163C-1675
            else:
                d = (d[:2] + '\\' + d[2:])[:80]                    # 167C: another drive: its root
        d = d.replace(':', '')                                     # 1690
        d = d[:1] + ':' + d[1:]                                    # 169C: one colon, at 2 (`d` held one, so it is not over 80 after this)
        while True:                                                # 16B0
            i = d.find('\\\\')
            n = i + 1                                              # the position of the pair (0 when none)
            before = d
            if n > 3:
                d = d[:i].rpartition('\\')[0] + d[i + 1:]            # 16C9-1708: the last backslash before the pair and what follows it go (Delete(d, m, n + 1 - m))
            elif n == 3:
                d = d[:2] + d[3:]                                  # 170F: `X:\\` -> `X:\`
            if i < 0:
                break
            if d == before:
                raise Hang                                         # n of 1 or 2 (16C7 -> 170F -> 1724) changes nothing: the same state again, for ever
        directory = d.replace('*', '').replace('?', '')[:68]       # 172A-174F
    p = p.replace(':', '')                                         # 1767
    if p == '':
        return directory, '*.*'                                    # 1778: the default name `DS:E0C5`
    if '.' not in p and ext:
        p = p + '.' + ext                                          # 179F-17D1: the default extension
    if p == '*':
        p = '*.*'                                                  # 17D6
    if p[0] == '.':
        p = '*' + p                                                # 17F8
    if p[-1] == '.' and not ext:
        p = p + '*'                                                # 1824
    stem = p.partition('.')[0]                                     # 185E: the stem is cut to 8 characters (1874-1880, 1882-18D9); the extension is
    return directory, (stem[:8] + p[len(stem):])[:12]              # 18DE (copied with its dot and 3 characters at most, which the limit 12 does too)
