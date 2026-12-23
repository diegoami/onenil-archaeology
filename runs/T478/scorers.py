#!/usr/bin/env python3
"""T478: the human club's players, centre forwards, match results and goal draws in the Watch-on weeks, read from the capture's images and documents (private, `.cache/oracle/T478`).

    python3 runs/T478/scorers.py --record     write watched-scorers-r0001.json (append-only: refuses to overwrite)
    python3 runs/T478/scorers.py --check      derive it again and compare (needs the capture)

Player ids, list places, positions (8-byte row `DS:D7BA`: +5 second code, +6 current position, +7 first position), goals (15-byte row `DS:D7BE`: word +2 and byte +5, F325), the result byte `DS:D7CE + 58 (club-1) + week-1`
(low nibble the club's goals, high nibble the opponent's) and the draws at `0AB9:5190` (the coin of the goal routine `5083`, F325) are read.
"""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'tools/data'))
import save  # noqa: E402

RECORD = HERE / 'watched-scorers-r0001.json'
CAPTURE = ROOT / '.cache/oracle/T478'
SHIPPED = ROOT / '.cache/One-Nil96/SAVE1.1-0'
WEEKS = (1, 2, 3)
CENTRE_FORWARD = 12


def offsets():
    out, at = {}, 0
    for dest, size in save.BLOCKS:
        out[dest] = (at, size)
        at += size
    return out


def block(image, name):
    at, size = offsets()[name]
    return image[at:at + size]


def player(image, ident):
    row = block(image, '[DS:D7BA]')[8 * ident:8 * ident + 8]
    stats = block(image, '[DS:D7BE]')[15 * ident:15 * ident + 15]
    return {'second_code_p8_5': row[5], 'position_p8_6': row[6], 'first_position_p8_7': row[7], 'goals_word_2': struct.unpack('<H', stats[2:4])[0], 'goals_byte_5': stats[5]}


def places(image, club):
    record = block(image, '[DS:D7C2]')[62 * (club - 1):62 * club]
    return [(place, ident) for place, ident in enumerate(struct.unpack('<31H', record)[:20], 1) if ident]


def build():
    images = {0: SHIPPED.read_bytes()}
    for week in WEEKS:
        (path,) = (CAPTURE / 'images').glob(f'week-{week:02d}-*.1-0')
        images[week] = path.read_bytes()
    club = block(images[0], 'DS:DCBA')[0]
    before_after = {}
    for week in WEEKS:
        previous, now = images[week - 1], images[week]
        changed, forwards = [], []
        listed = dict((i, p) for p, i in places(previous, club))
        listed_after = dict((i, p) for p, i in places(now, club))
        for ident in sorted(set(listed) | set(listed_after)):
            a, b = player(previous, ident), player(now, ident)
            entry = {'id': ident, 'place_before': listed.get(ident), 'place_after': listed_after.get(ident), 'before': a, 'after': b}
            if (a['goals_word_2'], a['goals_byte_5']) != (b['goals_word_2'], b['goals_byte_5']):
                changed.append(entry)
            if CENTRE_FORWARD in (a['position_p8_6'], a['first_position_p8_7'], b['position_p8_6'], b['first_position_p8_7']):
                forwards.append(entry)
        calendar = block(now, '[DS:D7CA]')[174 * (club - 1) + 3 * (week - 1):174 * (club - 1) + 3 * week]
        score = block(now, '[DS:D7CE]')[58 * (club - 1) + week - 1]
        opponent = calendar[1]
        doc = json.load(gzip.open(CAPTURE / f'week-{week:02d}.json.gz', 'rt'))
        per_chain = Counter(i for i, _ in doc['draw_chain_n'])
        goals_drawn = sum(per_chain[k] for k, chain in enumerate(doc['chains']) if '0AB9:5190' in chain)
        league = block(now, '[DS:D7C6]')[12 * (club - 1):12 * club]
        before_after[str(week)] = {
            'image_before_sha256': hashlib.sha256(previous).hexdigest(), 'image_after_sha256': hashlib.sha256(now).hexdigest(),
            'match': {'opponent_club': opponent, 'venue_nibble': calendar[2] & 0xF, 'goals_for': score & 0xF, 'goals_against': score >> 4, 'goal_draws_at_0AB9_5190': goals_drawn,
                      'league_row_played': league[0]},
            'players_whose_goals_changed': changed, 'centre_forwards': forwards}
    return {'schema': 'watched-scorers/1', 'club': club, 'weeks': before_after,
            'shot_taker': 'not recorded: the capture keeps draw call chains and screen digests only, not DS:D09F when the shot routine runs'}


def main():
    if '--record' in sys.argv:
        if RECORD.exists():
            print(f'{RECORD.name} exists: records are never overwritten (rule 13)')
            return 1
        RECORD.write_text(json.dumps(build(), separators=(',', ':')) + '\n')
        print('wrote', RECORD.name)
        return 0
    if json.loads(json.dumps(build())) != json.loads(RECORD.read_text()):
        print('the capture gives another record')
        return 1
    print('ok')
    return 0


if __name__ == '__main__':
    sys.exit(main())
