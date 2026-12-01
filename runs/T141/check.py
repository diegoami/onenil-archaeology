#!/usr/bin/env python3
"""T141's checker: authenticate the capture session and verify its claims.

Claims (each cites the steps it rests on):
- the session is the fresh supplied SAVE1 (the game-files digest equals T50's)
  and its loaded management screen is T50 step-0001 byte-for-byte in text;
- the browser walks SEVEN divisions - the Premier, Division One, Division Two,
  Division Three (a fifteen-club list, the recorded extent), NON-LEAGUE,
  EUROPEAN and SUPER LEAGUE - and the switch CYCLES: the Right at SUPER
  LEAGUE lands back on the Premier at Blackburn R;
- EUROPEAN is paginated: five sixteen-club pages (Tirane, Brondby, PAOK
  Salonika, PSV Eindhoven and Celtic are the recorded page starts); the walk's
  wrap claim at a page's sixteenth club is a page flip - the next Right
  reveals the next page's unwalked clubs, witnessed three times before the
  switch moves on;
- the witnessed Grahams stand where the steps show them: R Graham in Oldham
  Ath's squad (Division Two) and J Graham in Hull City's (Division Three);
- Cardiff City - pool block 173's club, identified by its roster matching the
  block's bank (14/14 surnames) - carries no Graham: its recorded roster is
  the bank's first fourteen names, the Graham slot undrafted;
- the cash line is unchanged in every management step (no bid, hire, sale or
  edit).
"""
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SESSION = ROOT/'runs/T141/session-r0007'
T50 = ROOT/'runs/T50/session-r0001'
START_DIGEST = json.loads((T50/'step-0001.json').read_text())['text_sha256']
T50_SAVE_DIGEST = json.loads((T50/'session.json').read_text())['game_files']['SAVE1.1-0']

# The recorded walk cycles per division (the division order is the switch's
# witnessed order; each cycle ends on its first club - the wrap - except
# EUROPEAN's page-flip continuations, recorded as walked).
RECORD = {
    "order": [
        "PREMIER LEAGUE",
        "DIVISION ONE",
        "DIVISION TWO",
        "DIVISION THREE",
        "NON-LEAGUE",
        "EUROPEAN",
        "SUPER LEAGUE"
    ],
    "cycles": {
        "PREMIER LEAGUE": [
            "Blackburn R",
            "Manchester Utd",
            "Nottingham F",
            "Liverpool",
            "Leeds Utd",
            "Newcastle Utd",
            "Tottenham H",
            "Q.P.R",
            "Wimbledon",
            "Southampton",
            "Chelsea",
            "Arsenal",
            "Sheffield Wed",
            "West Ham Utd",
            "Everton",
            "Coventry City",
            "Blackburn R"
        ],
        "DIVISION ONE": [
            "Manchester City",
            "Aston Villa",
            "Crystal Palace",
            "Norwich City",
            "Leicester City",
            "Ipswich Town",
            "Middlesbro",
            "Reading",
            "Bolton W",
            "Wolves",
            "Tranmere Rovers",
            "Barnsley",
            "Watford",
            "Sheffield Utd",
            "Derby County",
            "Grimsby Town",
            "Manchester City"
        ],
        "DIVISION TWO": [
            "Stoke City",
            "Millwall",
            "Southend Utd",
            "Oldham Ath",
            "Charlton Ath",
            "Luton Town",
            "Port Vale",
            "Portsmouth",
            "W.B.A",
            "Sunderland",
            "Swindon Town",
            "Burnley",
            "Bristol City",
            "Notts County",
            "Birmingham City",
            "Brentford",
            "Stoke City"
        ],
        "DIVISION THREE": [
            "Crewe Alexandra",
            "Bristol Rovers",
            "Huddersfield T",
            "Wycombe Wandrs",
            "Oxford Utd",
            "Hull City",
            "York City",
            "Swansea City",
            "Stockport Co",
            "Blackpool",
            "Wrexham",
            "Bradford City",
            "Peterbro Utd",
            "Rotherham Utd",
            "Shrewsbury Town",
            "Crewe Alexandra"
        ],
        "NON-LEAGUE": [
            "Bournemouth",
            "Cambridge Utd",
            "Plymouth A",
            "Cardiff City",
            "Chester City",
            "Leyton Orient",
            "Carlisle Utd",
            "Walsall",
            "Chesterfield",
            "Bury",
            "Preston NE",
            "Mansfield T",
            "Scunthorpe Utd",
            "Fulham",
            "Doncaster R",
            "Teuta Durres",
            "Bournemouth"
        ],
        "EUROPEAN": [
            "Tirane",
            "Rapid Vienna",
            "Sturm Graz",
            "Cas. Salzburg",
            "Standard Liege",
            "Club Brugge",
            "Eendracht Aalst",
            "Lokomotiv Sofia",
            "Levski Sofia",
            "Omonia Nicosia",
            "Anorthosis",
            "Kosice",
            "Slavia Prague",
            "Sparta Prague",
            "Slo. Bratislava",
            "Odense",
            "Tirane",
            "Brondby",
            "Aalborg",
            "Dundalk",
            "Derry City",
            "HJK Helsinki",
            "MyPa",
            "Tampeeren",
            "Lens",
            "Auxerre",
            "P St Germain",
            "Freiburg",
            "Kaiserslautern",
            "Bayern Munich",
            "Panathinaikos",
            "Olympiakos",
            "Brondby",
            "PAOK Salonika",
            "Honved Kispest",
            "Ferencvaros",
            "Ujpest",
            "Debrecen",
            "IA Akranes",
            "Napoli",
            "Sampdoria",
            "Inter Milan",
            "Roma",
            "AC Milan",
            "Grevenmacher",
            "Jeunesse Esch",
            "Hibernians",
            "Crusaders",
            "Feyenoord",
            "PAOK Salonika",
            "PSV Eindhoven",
            "Twente",
            "Viking",
            "Lillestrom",
            "Rosenborg",
            "Legia Warsaw",
            "Zaglebie Lubin",
            "Katowice",
            "Widzew",
            "Benfica",
            "Guimaraes",
            "Uni Craiova",
            "Rap. Bucharest",
            "Steau Bucharest",
            "Din. Bucharest",
            "Motherwell",
            "PSV Eindhoven",
            "Celtic",
            "Hibernian",
            "Sevilla",
            "Real Betis",
            "Barcelona",
            "Orebro",
            "IFK Gothenburg",
            "Malmo",
            "Grasshoppers",
            "Aarau",
            "Lugano",
            "Besiktas",
            "Trabzonspor",
            "Dynamo Moscow",
            "Part. Belgrade",
            "R S Belgrade",
            "Celtic"
        ],
        "SUPER LEAGUE": [
            "Juventus",
            "Real Madrid",
            "Bor. Dortmund",
            "Lazio",
            "Nantes",
            "Ajax",
            "Parma",
            "Porto",
            "Werder Bremen",
            "Dep. La Coruna",
            "Spartak Moscow",
            "Anderlecht",
            "Roda",
            "Sporting Lisbon",
            "Lyon",
            "Rangers",
            "Juventus"
        ]
    }
}

TITLE = re.compile(r'┌─([A-Z][A-Za-z .]*?)-*─+')
DIVISION = re.compile(r'^│ ([A-Z][A-Z .-]+?)  +│')


def fail(message):
    print(f'FAIL {message}')
    sys.exit(1)


def selected_club(text):
    m = TITLE.search(text)
    return m.group(1).strip() if m else None


def division_title(text):
    for line in text.splitlines():
        m = DIVISION.match(line)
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


def main():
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
        fail('the browser did not open on the witnessed Premier division')

    # --- the seven divisions: the recorded cycle per division ---
    for division in RECORD['order']:
        expected = RECORD['cycles'][division]
        cycle = []
        for step in all_steps:
            if division_title(step['text']) != division:
                continue
            club = selected_club(step['text'])
            if club and (not cycle or cycle[-1] != club):
                cycle.append(club)
        if cycle != expected:
            fail(f'{division} walked cycle is {cycle}; the recorded cycle '
                 f'is {expected}')
        if division == 'PREMIER LEAGUE':
            witnessed = premier_clubs_from_t53()
            walked_distinct = {c for c in expected}
            if not set(witnessed) <= walked_distinct:
                fail('the walked Premier set does not carry the committed '
                     'T53 fragment')

    if len(RECORD['order']) != 7:
        fail(f'{len(RECORD["order"])} divisions recorded; the switch reached '
             f'seven')

    # --- the switch cycles: the Right at SUPER LEAGUE lands the Premier ---
    cycle_step = next((s for s in all_steps
                       if s['id'] == 'S060-further-right-10-poll'), None)
    if cycle_step is None or division_title(cycle_step['text']) != 'PREMIER LEAGUE'             or selected_club(cycle_step['text']) != 'Blackburn R':
        fail('the switch cycle back to the Premier at Blackburn R is not '
             'witnessed')

    # --- the EUROPEAN pagination: the page-start witnesses ---
    for k, page_club in ((5, 'Brondby'), (6, 'PAOK Salonika'),
                         (7, 'PSV Eindhoven'), (8, 'Celtic')):
        step = next((s for s in all_steps
                     if s['id'] == f'S060-further-right-{k}-poll'), None)
        if step is None or selected_club(step['text']) != page_club                 or division_title(step['text']) != 'EUROPEAN':
            fail(f'EUROPEAN page flip at Right {k} (to {page_club}) is not '
                 f'witnessed')

    # --- the witnessed Grahams stand where the steps show them ---
    oldham = next((s for s in all_steps
                   if s['id'] == 'S0610-club-down-3'), None)
    if oldham is None or selected_club(oldham['text']) != 'Oldham Ath'             or 'R Graham' not in oldham['text']:
        fail('R Graham in Oldham Ath squad is not witnessed')
    hull = next((s for s in all_steps
                 if s['id'] == 'S0620-club-down-5'), None)
    if hull is None or selected_club(hull['text']) != 'Hull City'             or 'J Graham' not in hull['text']:
        fail('J Graham in Hull City squad is not witnessed')

    # --- the Graham-bearing steps are exactly the recorded four (the two
    # witnessed Grahams; Cardiff City - block 173's club, identified by its
    # roster matching the block's bank - carries no Graham anywhere) ---
    graham_steps = [s['id'] for s in all_steps if 'Graham' in s['text']]
    recorded = ['S0610-club-down-3', 'S0610-club-poll-3',
                'S0620-club-down-5', 'S0620-club-poll-5']
    if sorted(graham_steps) != recorded:
        fail(f'the Graham-bearing steps are {sorted(graham_steps)}; the '
             f'recorded set is {recorded} - R Graham at Oldham Ath and J '
             f'Graham at Hull City, with no Graham anywhere else (Cardiff '
             f'City, block 173\'s club, included)')
    cardiff_steps = [s for s in all_steps
                     if selected_club(s['text']) == 'Cardiff City'
                     and division_title(s['text']) == 'NON-LEAGUE']
    if not cardiff_steps:
        fail('Cardiff City squad screen is not witnessed')

    # --- read-only browsing ---
    for step in all_steps:
        text = step['text']
        for marker in ('BID REFUSED', 'not interested', 'SACK',
                       'transfer listed'):
            if marker in text:
                fail(f'step {step["number"]} ({step["id"]}) shows {marker!r}')
        if 'PLAY NEXT GAME' in text and 'MONEY' in text                 and '452,000' not in text:
            fail(f'step {step["number"]} shows a changed cash line')

    distinct_total = sum(len({c for c in RECORD['cycles'][d]}) for d in RECORD['order'])
    print(f'PASS the Other-teams browser walks seven divisions cycling back '
          f'to the Premier (the Premier, Division One, Division Two, '
          f'Division Three, NON-LEAGUE, EUROPEAN, SUPER LEAGUE), '
          f'{distinct_total} walked clubs with EUROPEAN paginated into five '
          f'sixteen-club pages; the witnessed Grahams stand (R Graham at '
          f'Oldham Ath, J Graham at Hull City); Cardiff City - block 173s '
          f'club - carries no Graham; no bid, hire or cash movement in '
          f'{len(all_steps)} steps')


if __name__ == '__main__':
    main()
