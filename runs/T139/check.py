#!/usr/bin/env python3
"""T139's checker: authenticate the capture session and verify its claims.

Claims (each cites the steps it rests on):
- the session is the fresh supplied SAVE1 (the game-files digest equals T50's)
  and its loaded management screen is T50 step-0001 byte-for-byte in text;
- the Other-teams browser opened on the witnessed Premier division (the
  division panel and Blackburn's squad, T53 step-0026's anchors);
- the Premier division's club list reconstructs the league tables' sixteen
  clubs in order, cycling back to Blackburn at Down 16 (the wrap witnessed);
  the order is seam-checked against T53 step-0026, the committed fragment;
- the witnessed Right switches to Division One, whose club list cycles back
  to Manchester City at Down 16. No prior committed fragment holds Division
  One's sixteen clubs (T53's browser stayed on the Premier tab; T103's
  receipt is the Premier table only) - the walk itself is the record: the
  checker derives the roster from the session's own left-panel windows and
  asserts the recorded cycle against that derivation;
- the sampled skills/squad routes and the details toggle are recorded as the
  steps show;
- the squad of the walked clubs contains no real Graham anywhere (the
  generated refill's name is the pool's by index, F130), and the cash line is
  unchanged in every management step (no bid, hire, sale or edit).
"""
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SESSION = ROOT/'runs/T139/session-r0008'
T50 = ROOT/'runs/T50/session-r0001'
START_DIGEST = json.loads((T50/'step-0001.json').read_text())['text_sha256']
T50_SAVE_DIGEST = json.loads((T50/'session.json').read_text())['game_files']['SAVE1.1-0']

TITLE = re.compile(r'┌─([A-Z][A-Za-z .]*?)-*─+')
CLUB_LINE = re.compile(r'^│ ([^│]+?) │')


def fail(message):
    print(f'FAIL {message}')
    sys.exit(1)


def selected_club(text):
    for line in text.splitlines():
        m = TITLE.search(line)
        if m:
            return m.group(1).strip()
    return None


def premier_clubs_from_t53():
    """The committed T53 fragment: the Premier division's sixteen clubs."""
    t53 = ROOT/'runs/T53/session-r0001'
    step = json.loads((t53/'step-0026.json').read_text())
    clubs = []
    for line in step['text'].splitlines():
        m = re.match(r'^│ ([A-Z][^│]*?) │', line)
        if not m:
            continue
        name = m.group(1).strip(' -')
        if name == 'PREMIER LEAGUE' or name in clubs:
            continue
        clubs.append(name)
    return clubs


def division_one_roster_from_session(all_steps):
    """Division One's sixteen clubs, derived from the capture's own left
    panels: the union of the names columns across the Division One walk's
    steps, minus the division titles. No prior committed fragment holds this
    list, so the derivation is the session's, not an external source's."""
    names = set()
    for step in all_steps:
        text = step.get('text') or ''
        if 'DIVISION ONE' not in text or 'FIRST TEAM' not in text:
            continue
        for line in text.splitlines():
            m = CLUB_LINE.match(line)
            if m:
                name = m.group(1).strip().strip(' -')
                if name not in ('PREMIER LEAGUE', 'DIVISION ONE'):
                    names.add(name)
    return sorted(names)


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

    open_step = next((s for s in all_steps if s['id'] == 'S010-enter'), None)
    if open_step is None or 'PREMIER LEAGUE' not in open_step['text'] \
            or 'T Flowers' not in open_step['text']:
        fail('the browser did not open on the witnessed Premier division with '
             'Blackburn\'s squad')

    # --- the Premier club list: the sixteen clubs, cycling at Down 16 ---
    premier = []
    for step in all_steps:
        if not (step['id'] == 'S010-enter'
                or step['id'].startswith('S010-wait-poll')
                or step['id'].startswith('S020-club-down')
                or step['id'].startswith('S020-club-poll')
                or step['id'].startswith('S020-club-wrap')):
            continue
        club = selected_club(step['text'])
        if club and (not premier or premier[-1] != club):
            premier.append(club)
    expected = premier_clubs_from_t53()
    walked_clubs = premier[:-1] if premier[-1] == expected[0] else premier
    if walked_clubs != expected or premier.count(expected[0]) < 2:
        fail(f'the Premier club list is {premier}; the witnessed list is '
             f'{expected}, cycling back to {expected[0]}')
    if expected[0] not in premier or premier[-1] != expected[0] \
            or premier.count(expected[0]) < 2:
        fail('the wrap back to Blackburn is not witnessed')

    # --- the Division One club list ---
    div_steps = [s for s in all_steps
                 if s['id'] == 'S030-division-switch'
                 or s['id'].startswith('S030-division-poll')
                 or s['id'].startswith('S031-club-down')
                 or s['id'].startswith('S031-club-poll')
                 or s['id'].startswith('S031-club-wrap')]
    div_one = []
    for step in div_steps:
        club = selected_club(step['text'])
        if club and (not div_one or div_one[-1] != club):
            div_one.append(club)
    if 'Manchester City' not in div_one:
        fail('Manchester City (the switch\'s landing club) is not reached in '
             'the Division One walk')
    if 'Aston Villa' not in div_one:
        fail('Aston Villa (the witnessed displayed club, T53 W046) is not '
             'reached in the Division One walk')
    walked_clubs = div_one[:-1] if div_one[-1] == div_one[0] else div_one
    if len(walked_clubs) != 16 or walked_clubs[-1] != 'Grimsby Town':
        fail(f'the Division One list is {len(walked_clubs)} clubs ending in '
             f'{walked_clubs[-1]!r}; the recorded claim is 16 ending in '
             f'Grimsby Town')
    # the recorded cycle must equal the roster derived from the session's own
    # panels: the walked order is the recorded claim, the membership and the
    # count are the session's derivation, not bare literals
    roster = division_one_roster_from_session(all_steps)
    if len(roster) != 16 or set(roster) != set(walked_clubs):
        fail(f'the session\'s own Division One panels derive {len(roster)} '
             f'clubs {roster}; the walked cycle is {walked_clubs}')
    downs = [s for s in all_steps if s['id'].startswith('S031-club-down-')]
    last_down = selected_club(downs[-1]['text']) if downs else None
    if last_down != 'Manchester City':
        fail(f'the Division One wrap back to Manchester City is not witnessed '
             f'(the last down shows {last_down!r})')

    # --- Graham's absence from the walked squads ---
    graham = [s for s in all_steps if 'Graham' in (s.get('text') or '')]
    if graham:
        fail(f'"Graham" appears in {len(graham)} steps; the walked squads '
             f'contain no real Graham')

    # --- read-only browsing ---
    for step in all_steps:
        text = step['text']
        for marker in ('BID REFUSED', 'not interested', 'SACK',
                       'transfer listed'):
            if marker in text:
                fail(f'step {step["number"]} ({step["id"]}) shows {marker!r}')
        if 'PLAY NEXT GAME' in text and 'MONEY' in text \
                and '452,000' not in text:
            fail(f'step {step["number"]} shows a changed cash line')

    print(f'PASS the Other-teams browser: the Premier list is its sixteen '
          f'clubs cycling at Down 16, Division One\'s list is sixteen clubs '
          f'(Manchester City..Grimsby Town) cycling at Down 16, and no real '
          f'Graham appears in any walked squad; no bid, hire or cash movement '
          f'in {len(all_steps)} steps')


if __name__ == '__main__':
    main()
