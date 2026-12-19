"""T337: the rule of the match engine's text builder `0AB9:03E4` (a model, checked against the routine's machine code).

`rule(name, args, ds, out, script)`: `args` [n], `ds` the 64 KiB data segment, `out` the 0x30 bytes the far pointer argument names, `script` {stub: [answers]}: the Pascal strings `1B55:44DC(dest, id)` writes (the next one at each
call). It returns (the calls made in order, ds, out). The runtime's string routines are `26C9:0B6D` (assign with a limit), `0B53` (assign) and `0BD2` (concatenation, cut at 255 characters: not observable here, every result is cut to 0x23 at once); a string is modelled by its characters.
"""
ENTRIES = 0xA52A                               # DS:A52A + 6 n: the entry of n: byte 0 the text, words at +1 and +3 the two names
ENTRY = 6
TEXTS, TEXT = 0x382, 0x15                      # DS:0382 + 0x15 a (a signed byte): the text, a Pascal string
LIMIT = 0x23                                   # the longest string kept
MARK_FIRST, MARK_LAST = 1, 2                   # a first character 1 asks for the name before the text; a last character 1 or 2 for the first or the second name after it
SPACE = b' '                                   # `cs:03E2`: the one-character separator
FIRST, SECOND = 1, 3


def s8(b):
    return b - 256 if b >= 128 else b


def rule(name, args, ds, out, script):
    if name != '03E4':
        raise ValueError(name)
    ds = bytearray(ds)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def name_of(where, at):
        """`44DC(dest, id)`: the characters of the next scripted string."""
        calls.append(('44DC', where, ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8))
        answers = queue.get('44DC', [])
        answer = bytes(answers.pop(0)) if answers else b'\0'
        return answer[1:1 + answer[0]]

    entry = (ENTRIES + ENTRY * args[0]) & 0xFFFF
    text = (TEXTS + TEXT * s8(ds[entry])) & 0xFFFF
    s = bytes(ds[(text + 1 + i) & 0xFFFF] for i in range(min(ds[text], LIMIT)))
    if s:
        if s[0] == MARK_FIRST:
            s = (name_of('tmp1', entry + FIRST) + SPACE + s[1:])[:LIMIT]
        if s[-1] == MARK_FIRST:
            s = (s[:-1] + SPACE + name_of('tmp2', entry + FIRST))[:LIMIT]
        if s[-1] == MARK_LAST:
            s = (s[:-1] + SPACE + name_of('tmp2', entry + SECOND))[:LIMIT]
    done = bytes([len(s)]) + s
    return calls, ds, done + bytes(out[len(done):])
