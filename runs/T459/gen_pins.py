"""Writes `pins.py`: the pins and the cited instructions of the routines T459 runs for real, from the committed listings."""
import hashlib
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE = HERE.parents[1] / 'static/1-0-exe/code'
ROUTINES = [('0AB9', 'E8F3'), ('0AB9', 'D904'), ('0AB9', 'D983'), ('1B55', '17C2'), ('1B55', '17F9'), ('1B55', '19CD'), ('1B55', '1A1C'), ('1998', '022B'), ('232A', '01C5'), ('232A', '01E3')]


def find(seg, addr):
    for p in sorted(CODE.glob(f'seg_{seg}_*.asm')):
        lines = p.read_text().splitlines()
        heads = [i for i, l in enumerate(lines) if l.startswith('; ---- routine')]
        for k, i in enumerate(heads):
            if re.match(rf'; ---- routine {seg}:{addr}\b', lines[i]):
                end = heads[k + 1] if k + 1 < len(heads) else len(lines)
                return p.name, [l for l in lines[i + 1:end] if l.strip()]


pins, cited = {}, []
for seg, addr in ROUTINES:
    name, body = find(seg, addr)
    pins[(seg, addr)] = (name, hashlib.sha256('\n'.join(body).encode()).hexdigest(), len(body))
    for l in body:
        m = re.match(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$', l)
        if m:
            cited.append((name, m.group(1), m.group(2).strip()))
out = '"""T459: the routines run for real (PINS: the sha256 of each routine\'s listing lines) and every instruction of them (CITED: file, address, text). Generated from the listings by `gen_pins.py`."""\nPINS = {\n'
out += ''.join(f'    {k!r}: {v!r},\n' for k, v in pins.items()) + '}\nCITED = [\n' + ''.join(f'    {c!r},\n' for c in cited) + ']\n'
(HERE / 'pins.py').write_text(out)
