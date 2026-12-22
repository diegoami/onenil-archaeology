"""The shared listing reader (`runs/T256/oracle.py`) reads every `pstr` line of the listings, those in double quotes included."""
import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / 'static/1-0-exe/code'
spec = importlib.util.spec_from_file_location('t256_oracle_strings', ROOT / 'runs/T256/oracle.py')
oracle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
LINE = re.compile(r'^([0-9A-F]{4}) +pstr (.*)$')


def test_every_string_line_is_read():
    quoted = 0
    for path in sorted(CODE.glob('seg_*_*.asm')):
        segment = int(path.name.split('_')[1], 16)
        rows = [m for m in map(LINE.match, path.read_text().splitlines()) if m]
        got = oracle.listing_bytes(segment, [path.name]) if rows else {}
        for row in rows:
            text = row.group(2)
            end = text.rindex(text[0])
            quoted += text[0] == '"'
            want = bytes([end - 1]) + text[1:end].encode('latin-1')
            at = segment * 16 + int(row.group(1), 16)
            assert bytes(got.get(at + i, 0) for i in range(len(want))) == want, f'{path.name} {row.group(1)}'
    assert quoted == 12
