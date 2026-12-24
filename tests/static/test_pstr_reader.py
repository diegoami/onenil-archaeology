"""T516 (F511): the listings' `pstr` lines are read in both quote forms. The generator (tools/static/listing.py) writes a Pascal string with `%r`: single quotes, or double quotes when the text holds an
apostrophe (12 lines of the 96 listings). The oracle's loader (`runs/T256/oracle.py: listing_bytes`) matched only the single-quoted form, so such a string was zeros in the image.

- every `pstr` line of every listing is the `%r` of the string it holds (the parse is exact; no escapes occur, the double-quoted form is the apostrophe's);
- the loader gives each line's length byte and text at its address, for every listing;
- the old pattern fails the double-quoted lines (the test fails on the old reader);
- with the original in `.cache`, the unpacked image holds the same bytes at every `pstr` address (digest-pinned by the listing's header).
"""
import ast
import hashlib
import importlib.util
import re
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t516_t256_oracle', ROOT / 'runs/T256/oracle.py')
ORACLE = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = ORACLE
spec.loader.exec_module(ORACLE)
LINE = re.compile(r'^([0-9A-F]{4}) +pstr (.*)$')
OLD = re.compile(r"^([0-9A-F]{4}) +pstr '(.*)'")
LISTINGS = sorted((ROOT / 'static/1-0-exe/code').glob('seg_*.asm'))


def pstr_lines(path):
    return [(int(m.group(1), 16), m.group(2)) for m in map(LINE.match, path.read_text().splitlines()) if m]


def seg_of(path):
    return int(path.name.split('_')[1], 16)


def test_every_pstr_line_is_the_repr_of_its_string():
    n = 0
    for path in LISTINGS:
        for off, rest in pstr_lines(path):
            text = ast.literal_eval(rest)
            assert isinstance(text, str) and repr(text) == rest, (path.name, off, rest)
            assert text.isascii() and '\\' not in rest, (path.name, off)
            n += 1
    assert n == 158


def double_quoted():
    return [(p, off, rest) for p in LISTINGS for off, rest in pstr_lines(p) if rest.startswith('"')]


def test_the_double_quoted_lines_are_the_known_twelve():
    found = double_quoted()
    assert len(found) == 12
    assert sorted({p.name for p, _, _ in found}) == ['seg_0006_01.asm', 'seg_01EF_01.asm', 'seg_01EF_02.asm', 'seg_0AB9_01.asm', 'seg_0AB9_15.asm', 'seg_0AB9_18.asm', 'seg_1B55_05.asm', 'seg_1B55_06.asm',
                                                     'seg_1B55_07.asm', 'seg_1B55_10.asm', 'seg_232A_01.asm']
    assert all("'" in ast.literal_eval(rest) for _, _, rest in found)


@pytest.mark.parametrize('path', LISTINGS, ids=[p.name for p in LISTINGS])
def test_the_loader_gives_every_pstr_line_its_bytes(path):
    got = ORACLE.listing_bytes(seg_of(path), [path.name])
    for off, rest in pstr_lines(path):
        text = ast.literal_eval(rest).encode('latin-1')
        want = bytes([len(text)]) + text
        base = seg_of(path) * 16 + off
        assert bytes(got[base + i] for i in range(len(want))) == want, (path.name, f'{off:04X}', rest)


def test_the_old_pattern_misses_the_double_quoted_lines(monkeypatch):
    for path, off, rest in double_quoted():
        assert OLD.match(f'{off:04X}                  pstr {rest}') is None
    monkeypatch.setattr(ORACLE, '_PSTR', OLD)
    monkeypatch.setattr(ORACLE, 'ast', types.SimpleNamespace(literal_eval=lambda text: text))          # the old reader took the text between the single quotes as it stood
    path, off, rest = next(t for t in double_quoted() if t[0].name == 'seg_0006_01.asm')
    got = ORACLE.listing_bytes(seg_of(path), [path.name])
    text = ast.literal_eval(rest).encode('latin-1')
    base = seg_of(path) * 16 + off
    assert bytes(got.get(base + i, 0) for i in range(1 + len(text))) != bytes([len(text)]) + text      # the old reader leaves the string out


@pytest.mark.skipif(not (ROOT / '.cache/One-Nil96/1-0.EXE').exists(), reason='the original is not in .cache')
def test_the_unpacked_image_holds_the_same_bytes():
    sys.path.insert(0, str(ROOT / 'tools/static'))
    import onilexe
    import unlzexe
    exe = unlzexe.unpack((ROOT / '.cache/One-Nil96/1-0.EXE').read_bytes())
    head = (LISTINGS[0]).read_text().splitlines()[2]
    assert hashlib.sha256(exe).hexdigest() in head          # the listing's header pins the unpacked file
    img = onilexe.Image(exe)
    for path in LISTINGS:
        for off, rest in pstr_lines(path):
            text = ast.literal_eval(rest).encode('latin-1')
            base = seg_of(path) * 16 + off
            assert bytes(img.data[base:base + 1 + len(text)]) == bytes([len(text)]) + text, (path.name, f'{off:04X}')
