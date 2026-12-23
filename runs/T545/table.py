"""T545 (F540): the per-match and per-position table of watched matches, from T478/T494's observe-only records.

A source record (`runs/T494/match-*.json` or `runs/T478/prefix-shots-*.json`) has `rows` (the hooks at `2CCD`,
`2D4B`, `54E2`, `55EF`, `537C`, `53D7`, `54BB`, `5083`) and `range_215D` (counts per side and player). `extract`
keeps the numbers the tables need, so that this task's record stands alone; `table` derives the tables from them.
"""
import collections

SHOT, MARK, GOAL, BACK = 'setup-entry', 'mark', 'goal', 'goal-not-counted'


def extract(source):
    """The compact form of one source record: identifiers, positions, counts (no names, no bytes of the game)."""
    players = {}
    for entry in source['range_215D'].values():
        players[entry['id']] = player = {'side': entry['side'], 'slots': entry['slots'], 'p8_6': entry['p8_6'],
                                'calls': entry['calls'], 'yes': entry['yes']}
    events = []
    for row in source['rows']:
        if row['kind'] not in (SHOT, MARK, GOAL, BACK):
            continue
        who = row.get('scorer') or row.get('shooter') or row['d09f']
        events.append({'kind': row['kind'], 'id': who['id'], 'side': who['side'], 'slot': who['slot'],
                       'p8_6': who['p8_6'], 'p8_7': who['p8_7'], 'type': row.get('type'),
                       'mark': row.get('mark_al'), 'draw': row['draw']})
    eleven = [{'place': e['place'], 'id': e['id'], 'p8_6': e['position_p8_6'], 'p8_7': e['first_position_p8_7']}
              for e in source.get('eleven', [])]
    for entry in source['range_215D'].values():
        players[entry['id']].update(asked_and_held(entry))
    return {'club': source['club'], 'players': players, 'events': events, 'eleven': eleven,
            'marked_shots': marked_shots(source['rows']), 'human_side': human_side(source)}


def human_side(source):
    """The side (scene slots 1-11 are side 1) whose club is the human's, read from the hook rows."""
    sides = {who['side'] for row in source['rows'] for who in (row.get('shooter'), row.get('scorer'), row.get('d09f'))
             if who and who.get('club') == source['club']}
    if len(sides) != 1:
        raise ValueError(f'the human club is on sides {sorted(sides)}')
    return sides.pop()


def asked_and_held(entry):
    """`215D`'s callers, and the match-loop ticks (caller `7C76`) as actor: all of them, and those with `CF53` clear
    (the ball not in flight). A source without these hooks gets neither key: not recorded, which is not 0."""
    out = {}
    if 'by_caller' in entry:
        out['by_caller'] = entry['by_caller']
    if 'ticks' in entry:
        loop = {k.split(':')[1]: 0 for k in entry['ticks']}
        for key, count in entry['ticks'].items():
            if key.split(':')[0] == '7C76':
                loop[key.split(':')[1]] += count
        out['ticks'] = {'all': sum(loop.values()), 'held': loop.get('0', 0)}
    return out


def marked_shots(rows):
    """For each marked shot (`2D4B` with AL not 0): the side, and whether the ball reached the goal line (`54E2`)
    before the next kick of any player."""
    out = []
    for i, row in enumerate(rows):
        if row['kind'] != MARK or not row.get('mark_al'):
            continue
        after = next((x['kind'] for x in rows[i + 1:] if x['kind'] in ('shot', 'kick55EF', SHOT)), None)
        goal = False
        for x in rows[i + 1:]:      # this shot's own goal: none counts once another kick has begun
            if x['kind'] == SHOT:
                break
            if x['kind'] in (GOAL, 'not-goal'):
                goal = x['kind'] == GOAL
                break
        out.append({'side': row['shooter']['side'], 'id': row['shooter']['id'], 'p8_6': row['shooter']['p8_6'],
                    'type': row['type'], 'reached': after in ('shot', 'kick55EF'), 'goal': goal})
    return out


def arrivals(matches):
    """Marked shots, those that reached the line, and the goals among them, for the human side and the other."""
    total = collections.defaultdict(collections.Counter)
    for match in matches:
        for shot in match.get('marked_shots', []):
            total['human' if shot['side'] == match.get('human_side', 1) else 'computer'].update(
                {'marked': 1, 'reached': int(shot['reached']), 'goals': int(shot['goal'])})
    return {k: dict(sorted(v.items())) for k, v in sorted(total.items())}


def arrivals_by_side(matches):
    """The same counts by side number: side 1 (scene slots 1-11) and side 0."""
    total = collections.defaultdict(collections.Counter)
    for match in matches:
        for shot in match.get('marked_shots', []):
            total[f"side {shot['side']}"].update(
                {'marked': 1, 'reached': int(shot['reached']), 'goals': int(shot['goal'])})
    return {k: dict(sorted(v.items())) for k, v in sorted(total.items())}


def reorderings(match):
    """The human eleven's players whose slot in the match is not their place in the squad list (`164F`)."""
    out = []
    for e in match['eleven']:
        player = match['players'].get(e['id']) or match['players'].get(str(e['id']))
        if player and e['place'] not in player['slots']:
            out.append({'id': e['id'], 'place': e['place'], 'slots': player['slots']})
    return out


def rows_of(match):
    """One row per player seen: side, positions, `215D` calls and answers, shots, marks, goals."""
    out = {}
    for ident, player in match['players'].items():
        out[int(ident)] = {'id': int(ident), 'side': player['side'], 'p8_6': player['p8_6'][0], 'p8_7': None,
                           'calls': player['calls'], 'yes': player['yes'], 'shots': 0, 'marks': 0, 'goals': 0}
    for event in match['events']:
        row = out.setdefault(event['id'], {'id': event['id'], 'side': event['side'], 'p8_6': event['p8_6'],
                                           'p8_7': None, 'calls': 0, 'yes': 0, 'shots': 0, 'marks': 0, 'goals': 0})
        row['p8_7'] = event['p8_7']
        if event['kind'] == SHOT:
            row['shots'] += 1
        elif event['kind'] == MARK:
            row['marks'] += 1 if event['mark'] else 0
        elif event['kind'] == GOAL:
            row['goals'] += 1
        else:
            row['goals'] -= 1
    for e in match['eleven']:
        if e['id'] in out:
            out[e['id']]['p8_7'] = e['p8_7']
    return sorted(out.values(), key=lambda r: (r['side'], r['p8_6'], r['id']))


def by_position(matches):
    """Sums over matches by (side, current position): player-matches, calls, yes, shots, marks, goals."""
    total = collections.defaultdict(lambda: collections.Counter())
    for match in matches:
        for row in rows_of(match):
            side = 'human' if row['side'] == match.get('human_side', 1) else 'computer'
            total[(side, row['p8_6'])].update({'players': 1, 'calls': row['calls'], 'yes': row['yes'],
                                               'shots': row['shots'], 'marks': row['marks'], 'goals': row['goals']})
    return {f'{side}:{position}': dict(sorted(total[(side, position)].items()))
            for side, position in sorted(total)}
