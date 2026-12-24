#!/usr/bin/env python3
"""T673 / F668: a human at a club abroad. `--check` needs no original: it reads the committed record, the listings and
the save's block table, and holds the claims (`CLAIMS`) against them."""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools/data'))
import save  # noqa: E402

PINS = (
    # the application test: the club's byte +36h above 3
    ('seg_1B55_10.asm', '6CA6', 'cmp byte ptr es:[di + 0x36], 3'),
    # the browser offers `apply for job` only for places below 0x51
    ('seg_0006_01.asm', '0835', 'cmp ax, 0x51'),
    # the youth's nationality is written only when the club's country is not the league's
    ('seg_1B55_09.asm', '5F54', 'call 0x1b8e'),
    ('seg_1B55_09.asm', '5F59', 'jne 0x5f7a'),
    ('seg_1B55_09.asm', '5F77', 'mov byte ptr es:[di], dl'),
    # the player panel reads it
    ('seg_0AB9_14.asm', '8E31', 'mov al, byte ptr es:[di]'),
    # the league file's read is the only other source of the block
    ('seg_1B55_01.asm', '0830', 'call far 232A:1208'),
)

WRITE = '1B55:5F77'
PANEL = '0AB9:8E31'
CLAIMS = {
    # scenario: (draws of the keys, draws of the week, the club's country after the keys, the youth's byte: before,
    # after; None with no youth)
    'scenarios': {
        'shipped-refused': (0, 23006, 9, None),
        'new-none': (0, 23052, 9, None),
        'job-no': (0, 23052, 9, None),
        'job': (37, 28505, 16, None),
        'job-youth': (48, 28513, 16, (9, 16)),
        'home-youth': (11, 23052, 9, (9, 9)),
        'newgame': (0, 22789, 16, None),
        'newgame-youth': (11, 22794, 16, (9, 16)),
    },
    'job_club': (30, 5),                        # the club taken, its byte +36h
    'byte_after_reload': 9,
    'league_country': 9,
    'clubs_abroad': 97,
    'abroad_in_places_17_80': 0,
}


def load():
    return {**json.loads((HERE / 'abroad-r0001.json').read_text()),
            'places': json.loads((HERE / 'places-r0001.json').read_text())}


def pin_problems():
    out = []
    for name, address, text in PINS:
        listing = (ROOT / 'static/1-0-exe/code' / name).read_text()
        line = re.search(rf'^{address}  (?:[0-9A-F]{{2}} )+ *(.*)$', listing, re.M)
        if not line or ' '.join(line.group(1).split(';')[0].split()) != text:
            out.append(f'{name} {address}: not `{text}`')
    return out


def problems(record, claims=CLAIMS):
    out = pin_problems()
    if any(destination == '[DS:D7AE]' for destination, _ in save.BLOCKS):
        out.append('the nationality block is a block of the save')
    found = record['scenarios']
    for name, (draws, week, country, youth) in claims['scenarios'].items():
        run = found[name]
        if run.get('failed') or run['week']['unsupported']:
            out.append(f'{name}: the run failed')
            continue
        if (run['draws'], run['week']['draws']) != (draws, week):
            out.append(f"{name}: draws {run['draws']}, week {run['week']['draws']}")
        at = run['at_menu']
        if at['country'] != country or at['league_country'] != claims['league_country']:
            out.append(f"{name}: the club's country is {at['country']}")
        hired = run.get('youth')
        if (None if hired is None else (hired['byte_before'], hired['byte_after'])) != youth:
            out.append(f'{name}: the youth {hired}')
        writes = [[w[1], w[2], w[3], w[4]] for w in run['nationality_writes']]
        expected = [[hired['player'], 1, youth[1], WRITE]] if youth and youth[0] != youth[1] else []
        if writes != expected:
            out.append(f'{name}: writes into the block {writes}')
        if youth and set(run['youth_reads']) != {f'menu {PANEL}', f'week {PANEL}'}:
            out.append(f"{name}: the youth's byte is read at {sorted(run['youth_reads'])}")
    job = found['job']['at_menu']
    if (job['club'], job['club_36h']) != claims['job_club'] or found['job']['week']['at_end']['club'] != job['club']:
        out.append(f"the job: {job}")
    for name in ('shipped-refused', 'job-no'):
        if found[name]['changes'] or found[name]['changes_in_names']:
            out.append(f'{name}: something is written')
    kept = found['newgame-youth']
    again = kept['reload']
    if not kept['save']['saved_is_the_image'] or kept['save']['files_changed'] != ['SAVE1.1-0']:
        out.append('the save is not the image, or writes another file')
    if (not again['loaded_is_the_save'] or again['byte'] != claims['byte_after_reload']
            or again['nationality_block_sha256'] != kept['nationality_block_sha256']):
        out.append(f"after the reload: {again}")
    places = record['places']
    if places['clubs_abroad'] != claims['clubs_abroad']:
        out.append(f"clubs abroad: {places['clubs_abroad']}")
    for name, found_places in places['saves'].items():
        super_league = found_places['places_1_16']
        if [level for _, level in super_league] != list(range(1, 17)) or sum(a for a, _ in super_league) < 15:
            out.append(f'{name}: places 1 to 16 are {super_league}')
        if found_places['abroad_17_80'] != claims['abroad_in_places_17_80'] or found_places['36h_81_176'] != [0]:
            out.append(f"{name}: {found_places['abroad_17_80']} abroad in places 17 to 80")
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    found = problems(load())
    for line in found:
        print(line)
    print('T673: ' + (f'{len(found)} problem(s)' if found else 'the claims hold on the record'))
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
