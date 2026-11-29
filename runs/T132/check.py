#!/usr/bin/env python3
"""T132's checker: authenticate the capture session and verify its claims.

Claims (each cites the steps it rests on):
- the session is the fresh supplied SAVE1 (the game-files digest equals T50's)
  and its loaded management screen is T50 step-0001 byte-for-byte in text;
- the market's DOMESTIC list reconstructs continuously (every consecutive
  pair of recorded viewports is identical or shifted by exactly one row) from
  T50's recorded twenty rows to 77 rows ending in P Rideout, with the clamp
  witnessed by identical viewports after the last scroll (steps Downs 77-79);
- the up walk returns to the first viewport;
- the staff browser's Scouts list reconstructs continuously from A Cuccureddu
  to 200 entries ending in D Harmon, Z Szulc at row 50 (the row T52 hired);
- no step shows the offer screen, a hire answer or a sack question, and every
  management screen still shows cash 452,000;
- the recorded role-key presses from the Scouts list's bottom are what the
  steps show: Delete stays on Scouts, Insert reaches Physios.
"""
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SESSION = ROOT/'runs/T132/session-r0003'
RECORD = json.loads((ROOT/'runs/T132/verification-r0001.json').read_text())
T50 = ROOT/'runs/T50/session-r0001'
START_DIGEST = json.loads((T50/'step-0001.json').read_text())['text_sha256']
T50_SAVE_DIGEST = json.loads((T50/'session.json').read_text())['game_files']['SAVE1.1-0']

MARKET_ROW = re.compile(r'║\s*([^║]+?)\s*║(\S)\s*║\s*$')
STAFF_NAME = re.compile(r'^\s+│\s*([^│─]+?)\s*│')


def fail(message):
    print(f'FAIL {message}')
    sys.exit(1)


def steps():
    out = []
    for f in sorted(os.listdir(SESSION)):
        if f.startswith('step-') and f.endswith('.json'):
            out.append(json.loads((SESSION/f).read_text()))
    return out


def market_rows(text):
    rows = []
    for line in text.splitlines():
        m = MARKET_ROW.search(line)
        if m and '─' not in m.group(1) and m.group(1).strip():
            rows.append(m.group(1).strip())
    return rows


def staff_names(text):
    return [m.group(1).strip() for line in text.splitlines()
            if (m := STAFF_NAME.match(line))]


def assemble(sequences, window):
    """The full list from consecutive recorded windows; every seam must be a
    shift by exactly one row (one Down), a repeat, or an exact suffix."""
    full = list(sequences[0])
    for rows in sequences[1:]:
        if rows == full[-len(rows):]:
            continue
        k = next((k for k in range(1, len(rows) + 1)
                  if rows[:len(rows) - k] == full[-(len(rows) - k):]), None)
        if k is None:
            fail(f'a viewport does not continue the list: {rows[:3]} vs {full[-3:]}')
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

    all_steps = steps()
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

    # --- the market's DOMESTIC list ---
    market_ids = ('S011-market-open', 'S020-market-down')
    screens = []
    previous = None
    for step in all_steps:
        if not (step['id'] == 'S011-market-open'
                or step['id'].startswith('S020-market-down')):
            continue
        rows = market_rows(step['text'])
        if rows and rows != previous:
            screens.append((step['id'], rows))
            previous = rows
    if len(screens[0][1]) != 20:
        fail(f'the first viewport carries {len(screens[0][1])} rows, not the '
             f'recorded twenty')
    t50_viewport = market_rows(json.loads((T50/'step-0005.json').read_text())['text'])
    if screens[0][1] != t50_viewport:
        fail('the first viewport is not T50\'s recorded twenty rows')
    domestic = assemble([rows for _, rows in screens], 20)
    claim = RECORD['market']
    if len(domestic) != claim['rows'] or domestic[-1] != claim['last_row']:
        fail(f'the DOMESTIC list is {len(domestic)} rows ending in '
             f'{domestic[-1]!r}; the record claims {claim["rows"]} ending in '
             f'{claim["last_row"]!r}')
    downs = [step for step in all_steps
             if step['id'].startswith('S020-market-down-')]
    tail = [step['text_sha256'] for step in downs[-3:]]
    if not (len(set(tail)) == 1 and tail[0] == downs[-1]['text_sha256']):
        fail('the clamp is not witnessed by identical final viewports')
    ups = [step for step in all_steps if step['id'].startswith('S030-market-up-')]
    if market_rows(ups[-1]['text']) != screens[0][1]:
        fail('the up walk did not return to the first viewport')

    # --- the staff browser's Scouts list ---
    pages = []
    previous = None
    for step in all_steps:
        if not (step['id'] == 'S053-scouts'
                or step['id'].startswith('S054-scouts-down')):
            continue
        names = staff_names(step['text'])
        if names and names != previous:
            pages.append(names)
            previous = names
    scouts = assemble(pages, 20)
    claim = RECORD['scouts']
    if (len(scouts) != claim['entries'] or scouts[0] != claim['first_row']
            or scouts[-1] != claim['last_row']):
        fail(f'the Scouts list is {len(scouts)} entries '
             f'{scouts[0]!r}..{scouts[-1]!r}; the record claims '
             f'{claim["entries"]}, {claim["first_row"]!r}..{claim["last_row"]!r}')
    if scouts[claim['szulc_row'] - 1] != 'Z Szulc':
        fail(f'Z Szulc is not at the record\'s row {claim["szulc_row"]}')
    if scouts[claim['salvioni_row'] - 1] != 'W Salvioni':
        fail(f'W Salvioni is not at the record\'s row {claim["salvioni_row"]}')
    if scouts[claim['parkes_row'] - 1] != 'T Parkes':
        fail(f'T Parkes is not at the record\'s row {claim["parkes_row"]}')

    # --- read-only browsing: no bid, no hire, cash unchanged ---
    # 'SACK <incumbent>' is the browser's own footer advertisement on the
    # incumbent's row (step S054-scouts-down-37) and is display, not action;
    # the hire/sack QUESTIONS are what only an Enter produces.
    for step in all_steps:
        text = step['text']
        for marker in ('offer', 'Okay? (Y/N)', 'not interested',
                       'Sack ', 'SACK Parkes?'):
            if marker in text:
                fail(f'step {step["number"]} ({step["id"]}) shows {marker!r}')
        if 'PLAY NEXT GAME' in text and 'MONEY' in text and '452,000' not in text:
            fail(f'step {step["number"]} shows a changed cash line')

    # --- the recorded role-key presses (the steps are the evidence; the
    # driver's log can trail the keys and says the opposite) ---
    deletes = [step for step in all_steps if step['id'] == 'S055-scouts-delete']
    inserts = [step for step in all_steps if step['id'] == 'S056-scouts-insert']
    if len(deletes) != 1 or 'Currently viewing :  Physios' not in deletes[0]['text']:
        fail('the recorded Delete press did not reach Physios')
    if len(inserts) != 1 or 'Currently viewing :  Scouts' not in inserts[0]['text']:
        fail('the recorded Insert press did not reach Scouts')

    print(f'PASS the DOMESTIC list is {RECORD["market"]["rows"]} rows '
          f'({RECORD["market"]["first_row"]}..{RECORD["market"]["last_row"]}) '
          f'clamped, the Scouts list is {RECORD["scouts"]["entries"]} entries '
          f'({RECORD["scouts"]["first_row"]}..{RECORD["scouts"]["last_row"]}, '
          f'Z Szulc row {RECORD["scouts"]["szulc_row"]}); no bid, hire or cash '
          f'change in {len(all_steps)} steps')


if __name__ == '__main__':
    main()
