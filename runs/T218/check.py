#!/usr/bin/env python3
"""T218: the PLAYER SKILLS view (1B55:478C): the template and the 22 bars, measured on the committed screenshots (F215).

    python3 runs/T218/check.py --check       the listing and the tables (committed); the committed screens of the view: the template text, the empty view, the bars' geometry and the rule's triples; then (with .cache) the saves
    python3 runs/T218/check.py --record      write skills-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F215 cites are present, and the tables DS:957D, DS:96B1 and the template DS:1D5E are the bytes F215 reads.
2. The screens (committed step records with their PNG, 720 x 400, cells of 9 x 16): the first 54 columns of rows 1 ... 24 are the decoded template DS:1D5E; a bar is the run of cells from column 22 whose background is not the panel's,
   its attribute 0x70; a screen whose cursor stands on no player has no bar.
3. The rule: bar k (k = 1 ... 22, row k + 1) is DS:96B1[22 * p8[5] + DS:957D[22 * p8[7] + k]] * (p8[4] + 1) >> 8 cells; every committed screen's 22 bars are explained by some (curve p8[5], order p8[7], level p8[4]).
4. The saves (private, .cache; rule 14): the player under the cursor (the name of its row of the list) in each save: the model's 22 bars against the measured ones.
Records hold measured lengths, decoded numbers and digests (rule 13, 14).
"""
import argparse
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(task):
    spec = importlib.util.spec_from_file_location(f't{task}_check', ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T217 = _load(217)
T216 = T217.T216
T215 = T216.T215
DS = T216.DS
RECORD = HERE / 'skills-r0001.json'
SUPPLIED, LEAGUE = T217.SUPPLIED, T217.LEAGUE
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x957D, 309): '49cf0d6f0c2e98bfe68288789102cfd2efb38a63e135c7fc9f2189a48bf74edc',      # 14 orders of 22 skills (p8[7] = 0 ... 13), the last byte is DS:96B1
    (0x96B1, 375): 'a848d001ea0ecbd18431fb34d7ad50c28bd49670b051aba14f721283ef51f96e',      # 17 curves of 22 values (p8[5] = 0 ... 16)
    (0x1D5E, 678): '280ff43f26a014b867632c019cb2993f788051327ade6d35dabd683e42c186d4',      # the stored screen of the view
}
CITED = [   # (file, address, the listing's text)
    ('seg_1B55_07.asm', '4790', 'mov di, 0x1d5e'),
    ('seg_1B55_07.asm', '4793', 'push ds'),
    ('seg_1B55_07.asm', '4794', 'push di'),
    ('seg_1B55_07.asm', '4795', 'mov di, 0xdd5c'),
    ('seg_1B55_07.asm', '4798', 'push ds'),
    ('seg_1B55_07.asm', '4799', 'push di'),
    ('seg_1B55_07.asm', '479A', 'call far 232A:052F'),
    ('seg_1B55_07.asm', '479F', 'cmp word ptr [bp + 6], 0'),
    ('seg_1B55_07.asm', '47A3', 'jne 0x47a8'),
    ('seg_1B55_07.asm', '47A5', 'jmp 0x4838'),
    ('seg_1B55_07.asm', '47A8', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '47AB', 'shl ax, 3'),
    ('seg_1B55_07.asm', '47AE', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_07.asm', '47B2', 'add di, ax'),
    ('seg_1B55_07.asm', '47B4', 'mov word ptr [bp - 0xa], di'),
    ('seg_1B55_07.asm', '47B7', 'mov word ptr [bp - 8], es'),
    ('seg_1B55_07.asm', '47BA', 'mov word ptr [0xdd64], 0x70'),
    ('seg_1B55_07.asm', '47C0', 'mov al, byte ptr es:[di + 4]'),
    ('seg_1B55_07.asm', '47C4', 'xor ah, ah'),
    ('seg_1B55_07.asm', '47C6', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_07.asm', '47C9', 'inc word ptr [bp - 2]'),
    ('seg_1B55_07.asm', '47CC', 'mov word ptr [bp - 6], 1'),
    ('seg_1B55_07.asm', '47D1', 'jmp 0x47d6'),
    ('seg_1B55_07.asm', '47D3', 'inc word ptr [bp - 6]'),
    ('seg_1B55_07.asm', '47D6', 'mov dx, word ptr [bp - 6]'),
    ('seg_1B55_07.asm', '47D9', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_07.asm', '47DC', 'mov al, byte ptr es:[di + 7]'),
    ('seg_1B55_07.asm', '47E0', 'xor ah, ah'),
    ('seg_1B55_07.asm', '47E2', 'imul di, ax, 0x16'),
    ('seg_1B55_07.asm', '47E5', 'add di, dx'),
    ('seg_1B55_07.asm', '47E7', 'mov al, byte ptr [di - 0x6a83]'),
    ('seg_1B55_07.asm', '47EB', 'xor ah, ah'),
    ('seg_1B55_07.asm', '47ED', 'mov dx, ax'),
    ('seg_1B55_07.asm', '47EF', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_07.asm', '47F2', 'mov al, byte ptr es:[di + 5]'),
    ('seg_1B55_07.asm', '47F6', 'xor ah, ah'),
    ('seg_1B55_07.asm', '47F8', 'imul di, ax, 0x16'),
    ('seg_1B55_07.asm', '47FB', 'add di, dx'),
    ('seg_1B55_07.asm', '47FD', 'mov al, byte ptr [di - 0x694f]'),
    ('seg_1B55_07.asm', '4801', 'xor ah, ah'),
    ('seg_1B55_07.asm', '4803', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_07.asm', '4806', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_07.asm', '4809', 'mul word ptr [bp - 2]'),
    ('seg_1B55_07.asm', '480C', 'shr ax, 8'),
    ('seg_1B55_07.asm', '480F', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_07.asm', '4812', 'mov ax, word ptr [bp - 6]'),
    ('seg_1B55_07.asm', '4815', 'inc ax'),
    ('seg_1B55_07.asm', '4816', 'imul ax, ax, 0xa0'),
    ('seg_1B55_07.asm', '481A', 'les di, ptr [0xdd5c]'),
    ('seg_1B55_07.asm', '481E', 'add di, ax'),
    ('seg_1B55_07.asm', '4820', 'add di, 0xff8a'),
    ('seg_1B55_07.asm', '4824', 'push es'),
    ('seg_1B55_07.asm', '4825', 'push di'),
    ('seg_1B55_07.asm', '4826', 'mov al, byte ptr [0xdd64]'),
    ('seg_1B55_07.asm', '4829', 'push ax'),
    ('seg_1B55_07.asm', '482A', 'push word ptr [bp - 4]'),
    ('seg_1B55_07.asm', '482D', 'call far 24BC:034B'),
    ('seg_1B55_07.asm', '4832', 'cmp word ptr [bp - 6], 0x16'),
    ('seg_1B55_07.asm', '4836', 'jne 0x47d3'),
    ('seg_1B55_07.asm', '4838', 'leave'),
    ('seg_1B55_07.asm', '4839', 'retf 2'),
    ('seg_24BC_01.asm', '034B', 'push bp'),
    ('seg_24BC_01.asm', '034C', 'mov bp, sp'),
    ('seg_24BC_01.asm', '034E', 'cmp word ptr [bp + 6], 0'),
    ('seg_24BC_01.asm', '0352', 'jbe 0x369'),
    ('seg_24BC_01.asm', '0354', 'push ds'),
    ('seg_24BC_01.asm', '0355', 'les di, ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0359', 'mov al, byte ptr [bp + 8]'),
    ('seg_24BC_01.asm', '035D', 'mov cx, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0361', 'cld'),
    ('seg_24BC_01.asm', '0362', 'jcxz 0x368'),
    ('seg_24BC_01.asm', '0364', 'inc di'),
    ('seg_24BC_01.asm', '0365', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '0366', 'loop 0x364'),
    ('seg_24BC_01.asm', '0368', 'pop ds'),
    ('seg_24BC_01.asm', '0369', 'leave'),
    ('seg_24BC_01.asm', '036A', 'retf 8'),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T216.T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def table_errors():
    return [f'DS:{a:X}' for (a, n), want in TABLE_SHAS.items() if hashlib.sha256(bytes(DS[a + i] for i in range(n))).hexdigest() != want]


# ---------------------------------------------------------------- the model: 1B55:478C

COL, TRACK, SKILLS = 22, 32, 22         # the first column of the bars, the cells of a bar's track, the bars


def curve_value(p5, p7, k):
    """DS:96B1[22 * p8[5] + DS:957D[22 * p8[7] + k]] (47D6 ... 47FD)."""
    return DS[0x96B1 + 22 * p5 + DS[0x957D + 22 * p7 + k]]


def bars(p8):
    """The 22 bars (n, attribute) of the player p8 (the 8 bytes of the record), or of no player (id 0): bar k is curve * (p8[4] + 1) >> 8 cells of 0x70 at row k + 1 (4803 ... 482D)."""
    if p8 is None:
        return [(0, None)] * SKILLS
    out = []
    for k in range(1, SKILLS + 1):
        n = (curve_value(p8[5], p8[7], k) * (p8[4] + 1)) >> 8
        out.append((n, 0x70 if n else None))
    return out


def template_rows():
    """The rows 1 ... 24, columns 1 ... 54, of the stored screen DS:1D5E decoded by 232A:052F (479A)."""
    buf = bytearray(T216.CELLS)
    T216.decode_block(0x1D5E, buf)
    return T216.screen_text(buf)


# ---------------------------------------------------------------- the screenshots

def measured(im):
    """The 22 bars as (n, attribute, ok) from the committed screenshot: the run of coloured cells from column 22 of row k + 1."""
    if im.size != T217.SIZE:
        raise ValueError(f'a screenshot is {T217.SIZE}, not {im.size}')
    return [T217.bar_of(im, k + 1, COL, TRACK) for k in range(1, SKILLS + 1)]


def corpus_screens():
    """Every distinct screen of the view in the committed records: ((the text, the rows with a cursor, the measured bars), the number of committed screens)."""
    seen, total, cache = {}, 0, {}
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'PLAYER SKILLS' not in raw:
            continue
        d = json.loads(raw)
        if not isinstance(d, dict) or 'PLAYER SKILLS' not in d.get('text', '') or not d.get('screenshot'):
            continue
        png = f.parent / d['screenshot']
        if not png.exists():
            continue
        total += 1
        sha = d.get('screenshot_sha256') or str(png)
        if sha not in cache:
            cache[sha] = tuple(measured(Image.open(png).convert('RGB')))
        seen.setdefault((d['text'], tuple(r for r, _ in d.get('highlighted') or []), cache[sha]), 1)
    return sorted(seen), total


def cursor_name(text, row):
    """The name on the list's row (the cell run between the frames after column 54), None when the row is not a list row."""
    m = re.search(r'║ ([^║]*?) *║', text.split('\n')[row].ljust(80)[54:])
    return m.group(1).strip() if m else None


# ---------------------------------------------------------------- the oracle: the committed screens

def explanations(got):
    """The (curve p8[5], order p8[7], lowest level p8[4], highest level p8[4]) that reproduce the 22 lengths: each bar is floor(v * (level + 1) / 256) with v the curve's value."""
    out = []
    for p5 in range(17):
        for p7 in range(14):
            lo, hi = 1, 256
            for k, n in enumerate(got, 1):
                v = curve_value(p5, p7, k)
                if v == 0:
                    if n:
                        lo, hi = 1, 0
                        break
                    continue
                lo, hi = max(lo, -(-256 * n // v)), min(hi, -(-256 * (n + 1) // v) - 1)
            if lo <= hi:
                out.append((p5, p7, lo - 1, hi - 1))
    return out


def invariants(screens):
    """The rules over the committed screens, with no save. Returns (counts, violations)."""
    counts, bad = {}, []
    want = template_rows()

    def count(k):
        counts[k] = counts.get(k, 0) + 1

    for text, hl, got in screens:
        count('screens')
        lines = [ln.ljust(80)[:54] for ln in text.split('\n')[:24]]
        if lines != want:
            bad.append(('the template', text.split('\n')[0]))
        if any(not ok or n > TRACK or attr not in (None, 0x70) for n, attr, ok in got):
            bad.append(('a bar is not a run of at most 32 cells of 0x70', text.split('\n')[0]))
        if not any(n for n, _, _ in got):
            count('empty')
            continue
        count('with_bars')
        if not explanations([n for n, _, _ in got]):
            bad.append(('no (curve, order, level) gives the 22 bars', [n for n, _, _ in got]))
        if hl:
            count('cursor')
    return counts, bad


# ---------------------------------------------------------------- the oracle: the saves (private)

def survey(screens, saves, league):
    """The player under each screen's cursor, by its name, in every save where that name is one player: the model's 22 bars against the measured ones."""
    byname = {}
    for name, img in saves.items():
        d = {}
        for (nm, _age, _club), ids in T215.index_of(img, league).items():
            d.setdefault(nm, []).extend(ids)
        byname[name] = d
    out = {'screens': len(screens), 'no_cursor_name': 0, 'unresolved': 0, 'resolved': 0, 'exact': 0, 'exact_supplied': 0, 'level_other': 0, 'curves': set(), 'orders': set()}
    for text, hl, got in screens:
        nm = cursor_name(text, hl[0]) if hl else None
        if not nm:
            out['no_cursor_name'] += 1
            continue
        want = [(n, a) for n, a, _ in got]
        verdicts = {}
        for name, img in saves.items():
            ids = byname[name].get(nm, [])
            if len(ids) == 1:
                p8 = T215.T193.p8(img, ids[0])
                verdicts[name] = (bars(p8) == want, p8)
        if not verdicts:
            out['unresolved'] += 1
            continue
        out['resolved'] += 1
        if any(v[0] for v in verdicts.values()):
            out['exact'] += 1
            for ok, p8 in verdicts.values():
                if ok:
                    out['curves'].add(p8[5])
                    out['orders'].add(p8[7])
        elif any((p8[5], p8[7]) in {(a, b) for a, b, _, _ in explanations([n for n, _ in want])} for _, p8 in verdicts.values()):
            out['level_other'] += 1
        out['exact_supplied'] += verdicts.get('supplied', (False,))[0]
    out['curves'], out['orders'] = sorted(out['curves']), sorted(out['orders'])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T218 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T218 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables')
    screens, total = corpus_screens()
    counts, bad = invariants(screens)
    if bad:
        raise SystemExit(f'T218 FAILED: the committed screens contradict the rules: {bad[:5]} ({len(bad)})')
    counts['committed'] = total
    print(f'T218 screens ok: {total} committed screens, {len(screens)} distinct; template, bars and rule agree on all; {counts}')
    out = {'screens': counts}
    if RECORD.exists():
        want = json.loads(RECORD.read_text())['counts']
        if want['screens'] != counts:
            raise SystemExit('T218 FAILED: differs from the record')
    if not SUPPLIED.exists():
        print('T218 saves skipped: no .cache (rule 14)')
    else:
        save, league = SUPPLIED.read_bytes(), LEAGUE.read_bytes()
        saves, _ = T215.load_saves()
        sv = survey(screens, saves, league)
        out['survey'] = sv
        print(f"T218 corpus ok: {sv['screens']} distinct screens, {sv['resolved']} resolved in the ten saves, {sv['exact']} agree on all 22 bars ({sv['exact_supplied']} in the supplied save), {sv['level_other']} agree for another level of the same player; curves {sv['curves']}, orders {sv['orders']}")
        out['save'] = hashlib.sha256(save).hexdigest()
        if RECORD.exists() and any(want[k] != out[k] for k in out):
            raise SystemExit('T218 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        if 'survey' not in out:
            raise SystemExit('--record needs .cache')
        RECORD.write_text(json.dumps({'task': 'T218', 'counts': out}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
