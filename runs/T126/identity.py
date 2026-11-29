#!/usr/bin/env python3
"""T126: the purchased player's original identity.

    python3 runs/T126/identity.py --build   # writes runs/T126/identity-r0001.json (once)
    python3 runs/T126/identity.py --check   # public: league data + record only

The 1995 name pool is 20 names per club, in club order, so a save id is
20*(club-1) + slot + 1. `Gould` is the only such name in the pool, at index
2117 -> id 2118 -> club 106 slot 17, and `campaign/fixtures/league-table.json`
binds club 106 to Coventry City. The baseline save puts 2118 in club 106's
roster there; after T50/T125's purchase it sits in club 130's (Blackburn)
slot 18, then empty. The private saves are re-read when they are present and
are never copied into the record.
"""
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEAGUES = ROOT/'records/T03/leagues.json'
RECORD = ROOT/'runs/T126/identity-r0001.json'
BASELINE = ROOT/'.cache/One-Nil96/SAVE1.1-0'
POST = ROOT/'.cache/saves/post-purchase-t126/SAVE1.1-0'
COVENTRY, BLACKBURN = 106, 130
NAME = 'Gould'
PER_CLUB = 20


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pool():
    """The 1995 pool: the block whose known save ids reproduce the T117 names."""
    doc = json.loads(LEAGUES.read_text())

    def blocks(o):
        if isinstance(o, dict):
            if 'player_names' in o:
                yield o
            for v in o.values():
                yield from blocks(v)
        elif isinstance(o, list):
            for v in o:
                yield from blocks(v)

    known = {2429: 'Fox', 2426: 'Howey', 2434: 'Clark', 2427: 'Venison',
             2435: 'Albert', 2423: 'Watson', 2581: 'Flowers'}
    for block in blocks(doc):
        names = block['player_names']
        if all(names[sid - 1] == surname for sid, surname in known.items()):
            return block, names
    raise SystemExit('no pool block reproduces the T117 name bindings')


def identity():
    block, names = pool()
    hits = [i for i, name in enumerate(names) if name == NAME]
    if len(hits) != 1:
        raise SystemExit(f'{NAME} is not unique in the pool: {hits}')
    index = hits[0]
    if len(names) % PER_CLUB:
        raise SystemExit('the pool is not a whole number of clubs')
    return {
        'pool_block_size': block['size'],
        'pool_players': len(names),
        'pool_clubs': len(names) // PER_CLUB,
        'names_per_club': PER_CLUB,
        'name': NAME,
        'pool_index': index,
        'save_id': index + 1,
        'club': index // PER_CLUB + 1,
        'slot': index % PER_CLUB,
        'unique_in_pool': True,
        'surname_order_rule': 'save_id = names_per_club*(club-1) + slot + 1',
    }


def _roster_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'saved_roster', ROOT/'runtime/driver/saved_roster.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _player_row(path, identifier):
    """The campaign's row fields, from the accepted 8- and 15-byte layouts:
    club/age at p8+0/+1, positions at +6/+7, condition/instructions/status at
    p15+8/+10/+11 (saved_roster.py, T80)."""
    module = _roster_module()
    data = path.read_bytes()
    off = module.block_offsets()
    p8 = off['[DS:D7BA]'][0]
    p15 = off['[DS:D7BE]'][0]
    return {
        'id': identifier,
        'club': data[p8 + 8*identifier + 0],
        'age': data[p8 + 8*identifier + 1],
        'current_position': data[p8 + 8*identifier + 6],
        'club_position': data[p8 + 8*identifier + 7],
        'condition_signed': data[p15 + 15*identifier + 8],
        'individual_instructions': data[p15 + 15*identifier + 10],
        'status_bits': data[p15 + 15*identifier + 11],
    }


def _rosters(path):
    module = _roster_module()
    data = path.read_bytes()
    at = module.block_offsets()['[DS:D7C2]'][0]
    return data, {c: list(struct.unpack_from('<20H', data, at + (c - 1) * 62))
                  for c in range(1, 177)}


def decode():
    base_data, base = _rosters(BASELINE)
    post_data, post = _rosters(POST)
    return {
        'baseline': {'sha256': sha(base_data), 'coventry': base[COVENTRY],
                     'blackburn': base[BLACKBURN]},
        'post_purchase': {'sha256': sha(post_data), 'coventry': post[COVENTRY],
                          'blackburn': post[BLACKBURN]},
        'row_before': _player_row(BASELINE, 2118),
        'row_after': _player_row(POST, 2118),
        'coventry_only_change': {
            'slot': 17,
            'before': base[COVENTRY][17],
            'after': post[COVENTRY][17],
        },
    }


def build():
    if RECORD.exists():
        raise SystemExit(f'run records are immutable (rule 13): {RECORD} exists')
    found = identity()
    observed = decode()
    refill = observed['coventry_only_change']['after']
    entry = {
        'schema': 'purchased-identity/1',
        'source': {
            'task': 'T126', 'issue': 287,
            'capture': 'runs/T126/session-r0001',
            'league_data': 'records/T03/leagues.json',
            'club_name_binding': ('onenil campaign/fixtures/league-table.json '
                                  '(T104 captured table): 106 Coventry City, '
                                  '130 Blackburn R'),
        },
        'identity': found,
        'observed': observed,
        'refill': {
            'club': COVENTRY, 'slot': 17, 'id': refill,
            'note': ('the original replaces the vacated reserve slot with this '
                     'id, which appears in no club roster of the baseline save; '
                     'the mechanism is not observed and is not modelled'),
        },
        'screen_binding': {
            'record': 'runs/T50/session-r0001/step-0015.json',
            'fields': {'name': 'J Gould', 'age': 26, 'club': 'Coventry City--',
                       'wage': 740, 'value': 370000},
        },
    }
    RECORD.write_text(json.dumps(entry, indent=1) + '\n')
    print(f'wrote {RECORD.relative_to(ROOT)}')


def check(record=None):
    if record is None:
        record = json.loads(RECORD.read_text())
    found = identity()
    for key, value in found.items():
        if record['identity'][key] != value:
            raise ValueError(f'identity {key}: {record["identity"][key]!r} != {value!r}')
    save_id = record['identity']['save_id']
    if save_id != PER_CLUB * (COVENTRY - 1) + 18:
        raise ValueError('the id does not match the Coventry slot-17 arithmetic')
    observed = record['observed']
    base, post = observed['baseline'], observed['post_purchase']
    if save_id not in base['coventry']:
        raise ValueError('the baseline roster does not hold the id')
    if save_id in base['blackburn']:
        raise ValueError('the baseline Blackburn roster already holds the id')
    if save_id in post['coventry'] or save_id not in post['blackburn']:
        raise ValueError('the post-purchase rosters do not move the id')
    slot = post['blackburn'].index(save_id)
    if slot != 18:
        raise ValueError(f'the id lands in Blackburn slot {slot}, not 18')
    # unconditional: a record whose two rows are identical must still show
    # the club move, or a mutated copy would pass whenever the private saves
    # are absent (what a shallow CI clone sees)
    before, after = observed['row_before'], observed['row_after']
    changed = {k for k in before if before[k] != after[k]}
    if changed - {'club'}:
        raise ValueError(f'the purchase changed more than the club byte: {changed}')
    if (before['club'], after['club']) != (COVENTRY, BLACKBURN):
        raise ValueError('the club byte did not move Coventry -> Blackburn')
    if after['age'] != 26 or after['current_position'] != 0:
        raise ValueError('the row is not the 26-year-old goalkeeper the screen shows')
    if post['coventry'][17] == base['coventry'][17]:
        raise ValueError('the vacated slot is unchanged: the refill was not observed')
    if BASELINE.exists() and POST.exists():
        again = decode()
        if again != observed:
            raise ValueError('the private saves no longer decode to the record')
        print('private saves re-decoded: the rosters still match')
    else:
        print('private saves absent: static identity and record consistency checked')
    print(f'{NAME}: pool {found["pool_index"]}, save id {save_id}, '
          f'club {COVENTRY} -> {BLACKBURN} slot 18')
    print('purchased identity: ready')
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.build:
        return build()
    if args.check:
        return check()
    parser.error('pass --build or --check')


if __name__ == '__main__':
    sys.exit(main())
