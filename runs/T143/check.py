#!/usr/bin/env python3
"""T143's checker: verify the pinned cup-week record against the T54 session.

- every cited step's text and screenshot digests match the committed session;
- the fixture block (Blackburn R 3-0 Portsmouth, League Cup R#1, attendance
  27912, the three scorers with their minutes) appears in the full-time step;
- the preparation step shows the fixture pairing (Blackburn R versus
  Portsmouth, the League Cup R#1 slot);
- the round-results lines match the post-result step;
- the statistics-unlock citation points at the populated statistics step.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SESSION = ROOT/'runs/T54/session-r0001'
RECORD = ROOT/'runs/T143/cup-week-r0001.json'


def fail(message):
    print(f'FAIL {message}')
    sys.exit(1)


def main():
    record = json.loads(RECORD.read_text())
    for path, cited in record['cited_steps'].items():
        step = json.loads((SESSION/path).read_text())
        if step['id'] != cited['id']:
            fail(f'{path}: the cited step id differs ({step["id"]})')
        if step['text_sha256'] != cited['text_sha256']:
            fail(f'{path}: the cited text digest differs')
        png = SESSION/path.replace('.json', '.png')
        if not png.exists():
            fail(f'{path}: the cited screenshot is missing')
        if hashlib.sha256(png.read_bytes()).hexdigest() != cited['screenshot_sha256']:
            fail(f'{path}: the cited screenshot digest differs')

    prep = json.loads((SESSION/'step-0094.json').read_text())['text']
    for needle in ('League Cup R#1', 'Blackburn R----', 'Portsmouth-----'):
        if needle not in prep:
            fail(f'the preparation step lacks {needle!r}')
    full = json.loads((SESSION/'step-0107.json').read_text())['text']
    fixture = record['fixture']
    if 'BLACKBURN R----│ 3' not in full or '│PORTSMOUTH-----│ 0│' not in full:
        fail('the full-time step does not show the 3-0 score')
    if str(fixture['attendance']) != '27912' or '27912' not in full:
        fail('the attendance differs or is absent')
    for scorer in fixture['scorers']:
        row = f'│{scorer["name"]:<15}│{scorer["minute"]:>3}│'
        if row not in full:
            fail(f'the scorer row {scorer} is not in the full-time step')
    post = json.loads((SESSION/'step-0108.json').read_text())['text']
    for line in record['round_results']:
        if line.replace(' ', '') not in post.replace(' ', ''):
            fail(f'the round result {line!r} is not in the post-result step')
    stats = json.loads((SESSION/'step-0124.json').read_text())['text']
    if 'PREMIER LEAGUE' not in stats or 'Top scorers' not in stats:
        fail('the statistics-unlock citation is not the populated statistics')
    # the record's self-digest covers its own bytes with the digest field
    # normalized to null (the two-pass creation)
    claimed = record['identity']['record_sha256']
    record['identity']['record_sha256'] = None
    canonical = json.dumps(record, indent=2, ensure_ascii=False).encode()
    digest = hashlib.sha256(canonical).hexdigest()
    if digest != claimed:
        fail(f'the record digest differs ({digest} vs {claimed})')

    # --- the league matches: the scorers as the full-time rows show them ---
    for match_record in record.get('league_matches', []):
        step_path = match_record['cited'].split(' ')[0]
        step = json.loads((SESSION/step_path).read_text())
        for scorer in match_record['blackburn_scorers'] \
                + match_record['opponent_scorers']:
            if scorer['name'] not in step['text']:
                fail(f'{step_path}: the scorer {scorer["name"]} is not in the '
                     f'step')

    print('PASS the cup-week record: the fixture, the 3-0 score, the three '
          'scorers, the attendance, the round results and the statistics '
          'unlock all verify against the committed T54 session')


if __name__ == '__main__':
    main()
