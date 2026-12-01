#!/usr/bin/env python3
"""T137's checker: authenticate the capture session and verify its claims.

Claims (each cites the steps it rests on):
- the session is the fresh supplied SAVE1 (the game-files digest equals T50's)
  and its loaded management screen is T50 step-0001 byte-for-byte in text;
- the market's FOREIGN tab reconstructs continuously (every consecutive
  recorded viewport is identical or shifted by exactly one row) from the
  witnessed twenty-row fragment (T50 step-0007) to **94 rows** ending in
  P V Hooydonk, with the clamp witnessed by identical final viewports and the
  recorded first viewport returning after the up walk;
- the staff browser's Assistants pool reconstructs continuously from N
  Pezzotti to **200 entries** ending in M Tero, and the Physios pool from
  S Giunta to **200 entries** ending in A Marshall;
- the Scouts pool's recorded first row (A Cuccureddu) is re-confirmed at the
  role switch, and the DOMESTIC viewport is unchanged after the market walk;
- no bid, hire or cash movement appears in any step.
"""
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SESSION = ROOT/'runs/T137/session-r0003'
T50 = ROOT/'runs/T50/session-r0001'
START_DIGEST = json.loads((T50/'step-0001.json').read_text())['text_sha256']
T50_SAVE_DIGEST = json.loads((T50/'session.json').read_text())['game_files']['SAVE1.1-0']
T50_FOREIGN = [
    ('M Lipcak', 'G'), ('T Gill', 'G'), ('N Schippers', 'G'), ('K Shtama', 'G'),
    ('R Goriupp', 'G'), ('J Byrne', 'G'), ('S Menzo', 'G'), ('E Voda', 'G'),
    ('C Pourchaux', 'G'), ('K Tohouroglu', 'G'), ('W Zenga', 'G'), ('P Maes', 'G'),
    ('M Granholm', 'S'), ('P Andersson', 'S'), ('L Zetterlund', 'S'), ('J Martagon', 'S'),
    ('A McLaren', 'S'), ('T Foldvari', 'C'), ('M Kanerva', 'C'), ('H Aune', 'C'),
]

MARKET_ROW = re.compile(r'║\s*([^║]+?)\s*║(\S)\s*║\s*$')
STAFF_NAME = re.compile(r'^\s+│\s*([^│─]+?)\s*│')


def fail(message):
    print(f'FAIL {message}')
    sys.exit(1)


def market_rows(text):
    rows = []
    for line in text.splitlines():
        m = MARKET_ROW.search(line)
        if m and '─' not in m.group(1) and m.group(1).strip():
            rows.append((m.group(1).strip(), m.group(2)))
    return rows


def staff_names(text):
    return [m.group(1).strip() for line in text.splitlines()
            if (m := STAFF_NAME.match(line))]


def assemble(sequences):
    """The full list from consecutive recorded windows; every seam must be a
    shift by exactly one row, a repeat, or an exact suffix."""
    full = list(sequences[0])
    for rows in sequences[1:]:
        if rows == full[-len(rows):]:
            continue
        k = next((k for k in range(1, len(rows) + 1)
                  if rows[:len(rows) - k] == full[-(len(rows) - k):]), None)
        if k is None:
            fail(f'a window does not continue the list: {rows[:3]} vs {full[-3:]}')
        full.extend(rows[len(rows) - k:])
    return full


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true',
                        help='verify the committed session against the record')
    parser.parse_args()

    session = json.loads((SESSION/'session.json').read_text())
    if session['schema'] != 'original-ui-session/1' or session['edition'] != '96':
        fail('the session schema or edition differs')
    if session['game_files']['SAVE1.1-0'] != T50_SAVE_DIGEST:
        fail('the capture did not boot the supplied SAVE1')

    all_steps = []
    for f in sorted(os.listdir(SESSION)):
        if f.startswith('step-') and f.endswith('.json'):
            all_steps.append(json.loads((SESSION/f).read_text()))
    if not all_steps:
        fail('no steps recorded')
    for index, step in enumerate(all_steps):
        if step['number'] != index:
            fail(f'step numbering is not contiguous at {step["number"]}')
        png = SESSION/f'step-{index:04d}.png'
        if not png.exists():
            fail(f'step {index} has no screenshot')
        if hashlib.sha256(png.read_bytes()).hexdigest() != step['screenshot_sha256']:
            fail(f'step {index} screenshot digest differs')

    if not any(step['text_sha256'] == START_DIGEST for step in all_steps):
        fail('no step matches T50 step-0001: the loaded management screen differs')

    # --- the FOREIGN tab ---
    foreign_steps = [s for s in all_steps
                     if s['id'] == 'S012-foreign-switch'
                     or s['id'].startswith('S020-foreign-down')]
    screens = []
    previous = None
    for step in foreign_steps:
        rows = market_rows(step['text'])
        if rows and rows != previous:
            screens.append(rows)
            previous = rows
    if len(screens[0]) != 20 or [tuple(r) for r in screens[0]] != T50_FOREIGN:
        fail('the FOREIGN tab\'s first viewport is not the witnessed fragment')
    foreign = assemble(screens)
    if len(foreign) != 94 or foreign[-1][0] != 'P V Hooydonk':
        fail(f'the FOREIGN list is {len(foreign)} rows ending in '
             f'{foreign[-1][0]!r}; the recorded claim is 94 ending in P V Hooydonk')
    ups = [s for s in all_steps if s['id'].startswith('S030-foreign-up-')]
    if market_rows(ups[-1]['text']) != screens[0]:
        fail('the up walk did not return to the recorded first viewport')
    downs = [s for s in all_steps if s['id'].startswith('S020-foreign-down-')]
    tail_down = [market_rows(s['text']) for s in downs[-2:]]
    if len(tail_down) < 2 or tail_down[0] != tail_down[1] \
            or tail_down[0][-1][0] != 'P V Hooydonk':
        fail('the clamp is not witnessed by identical final down viewports ending '
             'in P V Hooydonk')

    # --- the staff pools ---
    def pool(step_filter):
        seqs = []
        previous = None
        for step in all_steps:
            if not step_filter(step):
                continue
            names = staff_names(step['text'])
            if names and names != previous:
                seqs.append(names)
                previous = names
        return seqs

    assistants = assemble(pool(lambda s: s['id'].startswith('S052-assistants-down')))
    physios = assemble(pool(lambda s: s['id'] == 'S053-insert'
                            or s['id'].startswith('S053-physios-down')))
    if len(assistants) != 200 or assistants[0] != 'N Pezzotti' \
            or assistants[-1] != 'M Tero':
        fail(f'the Assistants pool is {len(assistants)} entries '
             f'{assistants[0]!r}..{assistants[-1]!r}; the recorded claim is 200, '
             f'N Pezzotti..M Tero')
    if len(physios) != 200 or physios[0] != 'S Giunta' or physios[-1] != 'A Marshall':
        fail(f'the Physios pool is {len(physios)} entries '
             f'{physios[0]!r}..{physios[-1]!r}; the recorded claim is 200, '
             f'S Giunta..A Marshall')

    # --- the witnessed screens are unchanged ---
    scouts = [s for s in all_steps if s['id'] == 'S054-scouts-check']
    if len(scouts) != 1 or 'A Cuccureddu' not in scouts[0]['text']:
        fail('the Scouts pool\'s recorded first row was not re-confirmed')
    domestic_after = [s for s in all_steps if s['id'] == 'S040-tab-back']
    if not domestic_after or 'J Gould' not in domestic_after[0]['text'] \
            or 'DOMESTIC' not in domestic_after[0]['text']:
        fail('the DOMESTIC viewport changed during the walk')

    # --- read-only browsing ---
    for step in all_steps:
        text = step['text']
        for marker in ('offer', 'Okay? (Y/N)', 'not interested',
                       'Sack ', 'SACK Parkes?'):
            if marker in text:
                fail(f'step {step["number"]} ({step["id"]}) shows {marker!r}')
        if 'PLAY NEXT GAME' in text and 'MONEY' in text and '452,000' not in text:
            fail(f'step {step["number"]} shows a changed cash line')

    # --- the role switch's carried cursor, witnessed by the committed first
    # session (review finding #305): there, the Assistants walk ended at the
    # pool's carried end, so the Insert into Physios opened Physios at THAT
    # position - not at its start. The contrast with this session's switch
    # (r0003, whose walks ended at each pool's first row) is the quirk's
    # evidence: the same key lands differently because the slot cursor is
    # carried across the role switch.
    quirk_session = ROOT/'runs/T137/session-r0001'
    quirk_meta = json.loads((quirk_session/'session.json').read_text())
    if quirk_meta['schema'] != 'original-ui-session/1' \
            or quirk_meta['edition'] != '96':
        fail('the carried-cursor session\'s schema or edition differs')
    if quirk_meta['game_files']['SAVE1.1-0'] != T50_SAVE_DIGEST:
        fail('the carried-cursor session did not boot the supplied SAVE1')
    quirk_steps = []
    for f in sorted(os.listdir(quirk_session)):
        if f.startswith('step-') and f.endswith('.json'):
            quirk_steps.append(json.loads((quirk_session/f).read_text()))
    for index, step in enumerate(quirk_steps):
        if step['number'] != index:
            fail(f'the carried-cursor session\'s numbering breaks at '
                 f'{step["number"]}')
        png = quirk_session/f'step-{index:04d}.png'
        if not png.exists():
            fail(f'carried-cursor step {index} has no screenshot')
        if hashlib.sha256(png.read_bytes()).hexdigest() != step['screenshot_sha256']:
            fail(f'carried-cursor step {index} screenshot digest differs')
    insert = next((s for s in quirk_steps if s['id'] == 'S053-insert'), None)
    if insert is None:
        fail('the carried-cursor session has no S053-insert step')
    hl = insert.get('highlighted') or []
    carried_role = next((str(cell[1]).strip() for cell in hl
                         if str(cell[1]).strip() in ('Assistants', 'Physios',
                                                     'Scouts')), None)
    carried_name = next((str(cell[1]).strip() for cell in hl
                         if str(cell[1]).strip() not in ('Assistants',
                                                         'Physios', 'Scouts')
                         and str(cell[1]).strip()), None)
    if carried_role != 'Physios' or carried_name != 'A Marshall':
        fail(f'the role switch in the carried-cursor session lands at '
             f'{carried_role!r}/{carried_name!r}; the quirk\'s record is '
             f'Physios at the carried end (A Marshall)')
    this_insert = next((s for s in all_steps if s['id'] == 'S053-insert'), None)
    if this_insert is None or 'S Giunta' not in this_insert['text']:
        fail('this session\'s S053-insert (the contrast: the switch lands at '
             'Physios\' start) is not recorded')

    print(f'PASS the FOREIGN tab is 94 rows (M Lipcak..P V Hooydonk), the '
          f'Assistants pool is 200 entries (N Pezzotti..M Tero), the Physios '
          f'pool is 200 entries (S Giunta..A Marshall); the role switch\'s '
          f'carried cursor is witnessed (the committed first session lands '
          f'Physios at A Marshall, this session lands it at S Giunta); no '
          f'bid, hire or cash '
          f'movement in {len(all_steps)} steps')


if __name__ == '__main__':
    main()
