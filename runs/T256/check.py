#!/usr/bin/env python3
"""T256: the path splitter `24BC:14EE`: the listing it is run from, the rule the finding states (`model.py`) and the routine's own machine code run by Unicorn (`oracle.py`) on the same paths.

    python3 runs/T256/check.py --check       the listing (digests of the routines, the decisive instructions, the tables), the rule against the machine code on the named
                                             cases, on the committed record and on seeded random paths
    python3 runs/T256/check.py --record      write splitter-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code, data/), as rule 14 allows. Records hold paths and the strings the routine stores.
"""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't256_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'splitter-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('24BC', '005A'): ('seg_24BC_01.asm', '682f54083a303066b56b98fd41bfcec0fca577351cbe470f3f03d917787314f0', 36),     # the upper-case copy of a string
    ('24BC', '04FA'): ('seg_24BC_01.asm', '6d5be79953645419b716ebf2761e211287daa64b5673e1aa4c8985fd1bb48cde', 25),     # the signed minimum of two longs
    ('24BC', '082F'): ('seg_24BC_01.asm', '5c5fba4e30b5a9cc0dd40348abda1554c2e34ec6b1f5e2bdd9bd8463acd04fb0', 33),     # the last position of a character
    ('24BC', '087E'): ('seg_24BC_02.asm', '4e8e6cbbb2c6064e9c3e5b902adf308a36fab2975541cbb3b4eb516760bc0a5d', 29),     # every occurrence of a character deleted
    ('24BC', '14EE'): ('seg_24BC_03.asm', 'cfea36f30f9bb7f7a360a63b00e529c6beb7ff81a173d0579e674dfb18c19632', 469),    # the splitter
    ('26C9', '0B53'): ('seg_26C9_02.asm', 'ded06905e65fb7e3b080b0103a84eef2e4b8586fc7accea19204524756f4d191', 13),     # a string loaded as a temporary
    ('26C9', '0B6D'): ('seg_26C9_02.asm', 'bdd4c4329c47440d084d23df54e6fe57bea3636f2d59f009125c5d8432b9ff5c', 18),     # a string stored with a limit
    ('26C9', '0B91'): ('seg_26C9_02.asm', '757fe86ee002235cb014022fe132b8ff26d77564e4cd872c825c1c2ca760ad31', 34),     # Copy(s, index, count)
    ('26C9', '0BD2'): ('seg_26C9_02.asm', 'f99613e1967fff508407b186cd128d169edd22a64e92d35a3c8440b2e501793f', 21),     # concatenation
    ('26C9', '0BFE'): ('seg_26C9_02.asm', '999c347b1f0858275eea453fc310aa89bb8f8a79cd61c3809d4c73f56d05473e', 43),     # Pos(pattern, s)
    ('26C9', '0C44'): ('seg_26C9_02.asm', '2dc59cbd0c202df8d246eb34c772a74ffe1b633355349da8e7d25494face00fe', 24),     # string comparison
    ('26C9', '0C6F'): ('seg_26C9_02.asm', 'b3e8697086031abf291296a9ffbe60bbb0f62f1c59b72596b66abf605bbd57b4', 9),      # a character as a string
    ('26C9', '0C9C'): ('seg_26C9_02.asm', 'a688123bb832d95656c40317d840eb72c2331cf1a005201b7f503bf63d5d5acf', 48),     # Insert(source, s, limit, index)
    ('26C9', '0CFB'): ('seg_26C9_02.asm', '60ad0a86c107d23817f8bb94c5d9978efeaf532613af85d986bfaffc461e6e5a', 57),     # Delete(s, index, count)
    ('26C9', '0E1F'): ('seg_26C9_02.asm', 'b2193e0f7b945046a756e3ed43c4b9863208c0f99e08eefd5e10ee778f69a431', 45),     # the byte and the bit of an element of a set
}
CITED = [   # (file, address, the listing's text): the sites the finding's rule rests on
    ('seg_24BC_03.asm', '14FC', 'lds si, ptr [bp + 0xa]'),
    ('seg_24BC_03.asm', '1500', 'cmp al, 0x50'),
    ('seg_24BC_03.asm', '1504', 'mov al, 0x50'),
    ('seg_24BC_03.asm', '150A', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_03.asm', '1514', 'mov di, 0x14df'),
    ('seg_24BC_03.asm', '1520', 'call far 26C9:0B6D'),
    ('seg_24BC_03.asm', '1531', 'call 0x5a'),
    ('seg_24BC_03.asm', '1539', 'push 0x50'),
    ('seg_24BC_03.asm', '1543', 'mov byte ptr [bp - 0xa7], al'),
    ('seg_24BC_03.asm', '1566', 'call far 26C9:0E1F'),
    ('seg_24BC_03.asm', '156D', 'test byte ptr [di - 0x5b54], al'),
    ('seg_24BC_03.asm', '1571', 'jne 0x157e'),
    ('seg_24BC_03.asm', '157A', 'mov byte ptr [bp + di - 0x52], 0x20'),
    ('seg_24BC_03.asm', '158F', 'call 0x87e'),
    ('seg_24BC_03.asm', '159A', 'call 0x82f'),
    ('seg_24BC_03.asm', '15A6', 'mov di, 0x14e1'),
    ('seg_24BC_03.asm', '15B0', 'call far 26C9:0BFE'),
    ('seg_24BC_03.asm', '15BE', 'jmp 0x1756'),
    ('seg_24BC_03.asm', '15D4', 'call far 26C9:0B91'),
    ('seg_24BC_03.asm', '15F3', 'call far 26C9:0CFB'),
    ('seg_24BC_03.asm', '15F8', 'cmp byte ptr [bp - 0xa4], 0x3a'),
    ('seg_24BC_03.asm', '15FD', 'je 0x162b'),
    ('seg_24BC_03.asm', '160E', 'call far 26C9:0B91'),
    ('seg_24BC_03.asm', '1619', 'call far 26C9:0BD2'),
    ('seg_24BC_03.asm', '162B', 'cmp byte ptr [bp - 0xa3], 0x5c'),
    ('seg_24BC_03.asm', '1630', 'je 0x1690'),
    ('seg_24BC_03.asm', '1636', 'cmp al, byte ptr [0xe081]'),
    ('seg_24BC_03.asm', '163A', 'jne 0x167c'),
    ('seg_24BC_03.asm', '1647', 'call far 26C9:0B53'),
    ('seg_24BC_03.asm', '1663', 'call far 26C9:0B91'),
    ('seg_24BC_03.asm', '1668', 'call far 26C9:0BD2'),
    ('seg_24BC_03.asm', '1675', 'call far 26C9:0B6D'),
    ('seg_24BC_03.asm', '167C', 'mov di, 0x14e3'),
    ('seg_24BC_03.asm', '168B', 'call far 26C9:0C9C'),
    ('seg_24BC_03.asm', '1690', 'push 0x3a'),
    ('seg_24BC_03.asm', '1699', 'call 0x87e'),
    ('seg_24BC_03.asm', '169C', 'mov di, 0x14e1'),
    ('seg_24BC_03.asm', '16AB', 'call far 26C9:0C9C'),
    ('seg_24BC_03.asm', '16BB', 'call far 26C9:0BFE'),
    ('seg_24BC_03.asm', '16C7', 'jbe 0x170f'),
    ('seg_24BC_03.asm', '16E0', 'call far 26C9:0B91'),
    ('seg_24BC_03.asm', '1708', 'call far 26C9:0CFB'),
    ('seg_24BC_03.asm', '170F', 'cmp byte ptr [bp - 0x53], 3'),
    ('seg_24BC_03.asm', '1713', 'jne 0x1724'),
    ('seg_24BC_03.asm', '171F', 'call far 26C9:0CFB'),
    ('seg_24BC_03.asm', '1724', 'cmp byte ptr [bp - 0x53], 0'),
    ('seg_24BC_03.asm', '1728', 'jne 0x16b0'),
    ('seg_24BC_03.asm', '1733', 'call 0x87e'),
    ('seg_24BC_03.asm', '173F', 'call 0x87e'),
    ('seg_24BC_03.asm', '1742', 'lea di, [bp - 0xa6]'),
    ('seg_24BC_03.asm', '174F', 'call far 26C9:0B6D'),
    ('seg_24BC_03.asm', '1756', 'mov di, 0xe080'),
    ('seg_24BC_03.asm', '1762', 'call far 26C9:0B6D'),
    ('seg_24BC_03.asm', '176F', 'call 0x87e'),
    ('seg_24BC_03.asm', '1772', 'cmp byte ptr [bp - 0x52], 0'),
    ('seg_24BC_03.asm', '1784', 'call far 26C9:0B6D'),
    ('seg_24BC_03.asm', '1796', 'call far 26C9:0BFE'),
    ('seg_24BC_03.asm', '179F', 'cmp byte ptr [0xa3f2], 0'),
    ('seg_24BC_03.asm', '17A4', 'je 0x17d6'),
    ('seg_24BC_03.asm', '17B1', 'call far 26C9:0B53'),
    ('seg_24BC_03.asm', '17BB', 'call far 26C9:0BD2'),
    ('seg_24BC_03.asm', '17C5', 'call far 26C9:0BD2'),
    ('seg_24BC_03.asm', '17E0', 'call far 26C9:0C44'),
    ('seg_24BC_03.asm', '17E5', 'jne 0x17f8'),
    ('seg_24BC_03.asm', '17F3', 'call far 26C9:0B6D'),
    ('seg_24BC_03.asm', '17F8', 'cmp byte ptr [bp - 0x51], 0x2e'),
    ('seg_24BC_03.asm', '17FC', 'jne 0x1824'),
    ('seg_24BC_03.asm', '1809', 'call far 26C9:0B53'),
    ('seg_24BC_03.asm', '1813', 'call far 26C9:0BD2'),
    ('seg_24BC_03.asm', '1824', 'mov al, byte ptr [bp - 0x52]'),
    ('seg_24BC_03.asm', '182B', 'cmp byte ptr [bp + di - 0x52], 0x2e'),
    ('seg_24BC_03.asm', '182F', 'jne 0x185e'),
    ('seg_24BC_03.asm', '1831', 'cmp byte ptr [0xa3f2], 0'),
    ('seg_24BC_03.asm', '1843', 'call far 26C9:0B53'),
    ('seg_24BC_03.asm', '184D', 'call far 26C9:0BD2'),
    ('seg_24BC_03.asm', '1859', 'call far 26C9:0B6D'),
    ('seg_24BC_03.asm', '1868', 'call far 26C9:0BFE'),
    ('seg_24BC_03.asm', '1870', 'cmp byte ptr [bp - 0x53], 0'),
    ('seg_24BC_03.asm', '1876', 'cmp byte ptr [bp - 0x52], 8'),
    ('seg_24BC_03.asm', '187C', 'mov byte ptr [bp - 0x52], 8'),
    ('seg_24BC_03.asm', '1882', 'cmp byte ptr [bp - 0x53], 8'),
    ('seg_24BC_03.asm', '1886', 'jbe 0x18de'),
    ('seg_24BC_03.asm', '1897', 'call far 26C9:0B91'),
    ('seg_24BC_03.asm', '18C4', 'call 0x4fa'),
    ('seg_24BC_03.asm', '18CD', 'call far 26C9:0BD2'),
    ('seg_24BC_03.asm', '18E6', 'add di, 0x45'),
    ('seg_24BC_03.asm', '18EE', 'call far 26C9:0B6D'),
    ('seg_24BC_03.asm', '18F4', 'retf 8'),
    ('seg_24BC_03.asm', '141F', 'enter 0x146, 0'),
    ('seg_24BC_03.asm', '1438', 'cmp byte ptr [bp + di - 0x46], 0x5c'),
    ('seg_24BC_03.asm', '1453', 'call far 26C9:0BD2'),
    ('seg_24BC_04.asm', '1F3A', 'mov di, 0xe080'),
    ('seg_24BC_04.asm', '1F41', 'call far 26C9:0B6D'),
    ('seg_24BC_04.asm', '1F4B', 'mov di, 0xe0c5'),
    ('seg_24BC_04.asm', '1F52', 'call far 26C9:0B6D'),
]
STRINGS = {     # cs:14DF..14ED: the constants of the routine (pstrs), by address
    0x14DF: '*', 0x14E1: ':', 0x14E3: '\\', 0x14E5: '\\\\', 0x14E8: '.', 0x14EA: '*.*',
}
SET_SHA = '08071047fecf3f4596625f4684fd95e10d95f1ac8e8e0599840914107aded85d'      # DS:A4AC..A4CB
CWDS = ['C:\\ONENIL\\', 'D:\\GAMES\\ONE\\NIL\\', 'C:\\']
FUZZ = [(1, 400), (2, 400), (3, 400)]       # (seed, cases) of the random paths
ALPHABET = list('abcXYZ019.\\\\\\:::*?-_ /~#$') + ['.1-0', 'sav', '\\\\', '\xdf', '\xe9']
LENGTHS = [0, 1, 2, 3, 4, 6, 10, 20, 40, 90]
CLAIMS = [  # (the path, the directory part and the name part with the current directory C:\ONENIL\; None: the routine never returns)
    ('SAVE1.1-0', 'C:\\ONENIL\\', 'SAVE1.1-0'),         # no separator: the current directory, the name as it is
    ('save1.95', 'C:\\ONENIL\\', 'SAVE1.95'),           # lower case becomes upper case
    ('', 'C:\\ONENIL\\', '*.*'),                         # the empty path is `*`: the current directory, every name
    ('c:\\foo\\bar.dat', 'C:\\FOO\\', 'BAR.DAT'),       # a full path
    ('d:x', 'D:\\', 'X'),                                # another drive: its root (the byte after `D:` is not a backslash: see below)
    ('sub\\x.1-0', 'C:\\ONENIL\\SUB\\', 'X.1-0'),        # relative: the current directory and the part
    ('\\x', 'C:\\', 'X'),                                # rooted: the current drive's root
    ('..\\x', 'C:\\ONENIL\\..\\', 'X'),                  # the dots stay: no parent resolution
    ('a\\b\\\\c', 'C:\\ONENIL\\A\\', 'C'),               # a doubled backslash takes the directory before it away
    ('\\\\z', 'C:\\', 'Z'),                              # at the root a doubled backslash is one
    ('x/y', 'C:\\ONENIL\\', 'XY'),                       # `/` is not in the set: it becomes a blank, blanks go
    ('a b.c', 'C:\\ONENIL\\', 'AB.C'),
    ('a:b', 'A:\\', 'B'),
    ('*di?r\\x', 'C:\\ONENIL\\DIR\\', 'X'),                 # the directory's wildcards are deleted
    ('dir\\*.?', 'C:\\ONENIL\\DIR\\', '*.?'),            # the name's stay
    ('*', 'C:\\ONENIL\\', '*.*'),
    ('.exe', 'C:\\ONENIL\\', '*.EXE'),
    ('name.', 'C:\\ONENIL\\', 'NAME.*'),
    ('.', 'C:\\ONENIL\\', '*.*'),
    ('abcdefghij', 'C:\\ONENIL\\', 'ABCDEFGH'),         # a name without a dot: 8 characters
    ('abcdefghijk.lmnop', 'C:\\ONENIL\\', 'ABCDEFGH.LMN'),   # the stem is cut to 8 and the extension to its dot and 3 characters
    ('a.bcdef', 'C:\\ONENIL\\', 'A.BCDEF'),             # a dot within 8: the extension is kept whole (to 12 characters)
    ('a.bcdefghijklmn', 'C:\\ONENIL\\', 'A.BCDEFGHIJK'),
    ('abcdefghi.jkl', 'C:\\ONENIL\\', 'ABCDEFGH.JKL'),     # the dot after the 8th character
    ('ababq\\\\\\ababqab\\qxabxqxababab\\\\c:qabq\\\\\\qx\\\\\\\\c:\\\\x\\\\abc:\\\\abc:abqxqab\\abc:c:ab', 'C:\\ABCABQXQAB', 'ABCCAB'),     # a 79-character path: the string after the cwd is cut to 80 before the doubled backslashes go
    ('\\\\\\\\\\\\\\\\\\c:\\\\\\\\x\\\\\\\\abxx\\abc:c:c:qqab\\c:abababxc:ab\\\\\\xq\\\\\\\\\\ab\\c:\\\\abab\\\\c:\\\\\\\\q', 'C:\\AB\\', '*.*'),     # an 81-character path: cut to 80 first, and the drive put in front is cut to 80 again
    ('x:::c:c:\\\\\\\\::::::xababq\\x\\\\xabab\\\\::ab\\c:\\\\::ab\\\\xc:\\\\q\\c:c:\\\\c:ab\\\\\\qc:ababx\\\\', 'X:\\XABABQ\\AB\\QCABABX\\', '*.*'),     # an 80-character path to another drive: the root's backslash put in is cut to 80 too
    ('::a\\\\\\', None, None),                           # the loop at 16B0 never ends
]


def read_listing(name):
    return (CODE / name).read_text()


def routine_lines(text, address):
    """The lines of the routine `address` in a listing text: from its header to the next routine's, blank lines left out."""
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if line.startswith('; ---- routine')]
    for k, i in enumerate(heads):
        if re.match(rf'; ---- routine \w+:{address}\b', lines[i]):
            end = heads[k + 1] if k + 1 < len(heads) else len(lines)
            return [line for line in lines[i + 1:end] if line.strip()]
    return None


def listing_problems(pins=None, cited=None, read=read_listing):
    """The listing's problems: a routine whose lines changed, a cited instruction whose text changed."""
    problems = []
    for (seg, address), (name, sha, count) in (PINS if pins is None else pins).items():
        body = routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
        elif len(body) != count or hashlib.sha256('\n'.join(body).encode()).hexdigest() != sha:
            problems.append(f'{seg}:{address} in {name} changed')
    for name, address, text in (CITED if cited is None else cited):
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip()
                 for line in read(name).splitlines() if line.startswith(address + '  ')]
        if found != [text]:
            problems.append(f'{name} {address}: {found} is not {text!r}')
    return problems


def data_problems(set_bytes=None, strings=None, ext_row=None):
    """The tables: the set of the characters of a file name, the routine's constant strings, the default extension's length byte."""
    problems = []
    got = ORACLE.data_bytes(ORACLE.SET_AT, ORACLE.SET_AT + 32) if set_bytes is None else set_bytes
    if hashlib.sha256(got).hexdigest() != SET_SHA:
        problems.append('the set at DS:A4AC changed')
    chars = ''.join(chr(8 * i + b) for i in range(32) for b in range(8) if got[i] >> b & 1)
    if chars != '!#$%&\'()*-.0123456789:?@ABCDEFGHIJKLMNOPQRSTUVWXYZ\\^_`abcdefghijklmnopqrstuvwxyz{}~':
        problems.append(f'the set holds {chars!r}')
    image = ORACLE.image()
    for address, text in (STRINGS if strings is None else strings).items():
        base = 0x24BC * 16 + address
        raw = bytes(image.get(base + i, 0) for i in range(len(text) + 1))
        if raw != bytes([len(text)]) + text.encode():
            problems.append(f'the string at cs:{address:04X} is {raw!r}')
    row = ORACLE.data_bytes(ORACLE.EXT_AT, ORACLE.EXT_AT + 1) if ext_row is None else ext_row
    if row != b'\x00':
        problems.append('the default extension (DS:A3F2) is not empty in the image')
    return problems


def machine(path, cwd, fill=0, ext='', cache={}):
    key = (cwd, fill, ext)
    if key not in cache:
        cache[key] = ORACLE.Splitter(cwd=cwd, fill=fill, ext=ext)
    r = cache[key].split(path)
    return None if 'error' in r else (r['dir'], r['name'])


def rule(model, path, cwd, fill=0, ext=''):
    try:
        return model.split_path(path, cwd, ext=ext, stale=fill)
    except model.Hang:
        return None


def random_paths(seed, count):
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        path = ''.join(rng.choice(ALPHABET) for _ in range(rng.choice(LENGTHS)))
        out.append((path, rng.choice(CWDS), rng.choice([0, 0x5C, 0x3A, 0x41]), rng.choice(['', 'DAT'])))
    return out


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on the cases (path, cwd, stack fill, default extension)."""
    if cases is None:
        cases = [(p, cwd, 0, '') for p, d, n in CLAIMS for cwd in CWDS]
        for seed, count in FUZZ:
            cases += random_paths(seed, count)
    problems = []
    for path, cwd, fill, ext in cases:
        want, got = machine(path, cwd, fill, ext), rule(model, path, cwd, fill, ext)
        if want != got:
            problems.append(f'{path!r} cwd {cwd!r} fill {fill:#x} ext {ext!r}: the routine gives {want}, the rule {got}')
    return problems


def claim_problems(claims=None, model=MODEL):
    problems = []
    for path, directory, name in (CLAIMS if claims is None else claims):
        want = None if directory is None else (directory, name)
        for who, got in (('machine code', machine(path, 'C:\\ONENIL\\')), ('rule', rule(model, path, 'C:\\ONENIL\\'))):
            if got != want:
                problems.append(f'{path!r}: {who} gives {got}, the claim {want}')
    return problems


def stale_problems():
    """`X:name` is the case where the answer depends on a byte the routine never wrote: the third character of a two-character string."""
    problems = []
    for fill, want in ((0, 'D:\\'), (0x41, 'D:\\'), (0x5C, 'D:')):
        got = machine('d:x', 'C:\\ONENIL\\', fill)
        if got != (want, 'X'):
            problems.append(f'd:x with the stale byte {fill:#x}: {got}')
    for fill, want in ((0, 'C:\\ONENIL\\'), (0x5C, 'C:')):
        got = machine('c:x', 'C:\\ONENIL\\', fill)
        if got != (want, 'X'):
            problems.append(f'c:x with the stale byte {fill:#x}: {got}')
    return problems


def record_cases():
    cases = [(p, cwd, 0, '') for p, d, n in CLAIMS for cwd in CWDS[:2]]
    cases += [(p, 'C:\\ONENIL\\', 0, 'DAT') for p in ('save', 'save.', 'a.b', '', '*', 'abcdefghijkl')]
    cases += [(p, 'C:\\ONENIL\\', fill, '') for p in ('d:x', 'c:x', 'x:') for fill in (0, 0x5C)]
    cases += [('a' * 90, 'C:\\ONENIL\\', 0, ''), ('\\'.join(['abcdefghi'] * 12), 'C:\\ONENIL\\', 0, '')]
    return cases


def build_record():
    rows = []
    for path, cwd, fill, ext in record_cases():
        got = machine(path, cwd, fill, ext)
        rows.append({'path': path, 'cwd': cwd, 'stale_byte': fill, 'default_extension': ext,
                     'result': 'never returns' if got is None else {'dir': got[0], 'name': got[1]}})
    return {'task': 'T256', 'what': 'the strings 24BC:14EE stores, run as machine code from the listing bytes', 'cases': rows}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = build_record()
    problems = []
    if record.get('cases') != want['cases']:
        for old, new in zip(record.get('cases', []), want['cases']):
            if old != new:
                problems.append(f'the record holds {old}, the routine gives {new}')
        if len(record.get('cases', [])) != len(want['cases']):
            problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + data_problems() + claim_problems() + stale_problems() + comparison_problems() + record_problems()
    for p in problems:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T256 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the tables, {len(CLAIMS)} claims, '
          f'{sum(c for _, c in FUZZ)} random paths, {len(json.loads(RECORD.read_text())["cases"])} recorded cases')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    args = ap.parse_args()
    if args.record:
        if RECORD.exists():
            print(f'{RECORD.name} exists: records are never overwritten (rule 13)')
            return 1
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
