#!/usr/bin/env python3
"""T663: the tracked record from the private outputs: keys, draws, saved bytes by block and offset, decoded values and digests. No screen text: each message is
named by this project's own word for it.

    python3 runs/T663/record.py       writes runs/T663/endings-r0001.json (never overwritten)
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import endings  # noqa: E402

h, OUT = endings.h, endings.OUT
# name: a word or two that the message's row holds, lower case
MESSAGES = {'bid-refused': 'refused', 'chairman-money': 'release the money', 'unwilling': 'want to join', 'enough-players': 'enough players', 'full-squad': 'full squad',
            'player-rejects': 'rejected', 'contract-accepted': 'contract accepted', 'agreement': 'in agreement', 'disagreement': 'disagreement', 'sell-question': '(y/n)',
            'too-few-players': 'insufficient players', 'no-goalkeeper': 'no goalkeeper'}
BLOCKS = {d: at for d, at, _ in h.blocks()}
PID, HUMAN = 2595, 129          # the listed reserve's player row; the human club's 0-based record


def messages(text):
    low = text.lower()
    found = [name for name, part in MESSAGES.items() if part in low]
    for name, part in (('agreement', 'agreement'), ('disagreement', 'disagreement')):     # these two stand on three rows of the contract box
        if part in low and 'ended in' in low and name not in found and ('disagreement' in low) == (name == 'disagreement'):
            found.append(name)
    return found


def by_block(rows):
    out = {}
    for block, *_ in rows:
        out[block] = out.get(block, 0) + 1
    return out


def week_of(doc):
    week = doc.get('week')
    if not week:
        return None
    out = {k: week[k] for k in ('draws', 'image_sha256')}
    out['unlike_control'] = by_block(week['changes_from_control'])
    if 'control_draws' in week:
        out['control_draws'] = week['control_draws']
    return out


def scenario(name):
    doc = json.loads((OUT / f'{name}.json').read_text())
    steps = [{'key': s['key'], 'draws': s['draws'], 'changed_bytes': s['changed_bytes'], **({'messages': m} if (m := messages(s['private_text'])) else {})}
             for s in doc['steps']]
    return {'row': doc['row'], 'declared': doc['declared'], 'declared_bytes': doc['declared_bytes'], 'steps': steps, 'offers': doc['offers'], 'changes': doc['changes'],
            'on_main_menu': doc['on_main_menu'], 'week': week_of(doc), 'week_error': doc.get('week_error')}


def value(image, block, offset, size=1):
    at = BLOCKS[block] + offset
    return int.from_bytes(image[at:at + size], 'little')


def player(image):
    """The listed player and the human's money in a saved image."""
    club = [value(image, '[DS:D7C2]', HUMAN * 62 + 2 * i, 2) for i in range(20)]
    return {'in_squad': PID in club, 'count': value(image, '[DS:D7C2]', HUMAN * 62 + 0x32), 'club': value(image, '[DS:D7BA]', PID * 8),
            'mark': value(image, '[DS:D7BE]', PID * 15 + 13), 'funds': value(image, '[DS:DCC4]', 0x52, 4), 'pending_sales': value(image, '[DS:DCC4]', 0x2A, 4),
            'sold': value(image, '[DS:DCC4]', 0x2E, 4)}


def of_the_sale(rows):
    """Of the bytes that differ at the first key wait after the answer: those of the finance records, the human's club record and the player's two rows."""
    return [r for r in rows if r[0] == '[DS:DCC4]' or (r[0] == '[DS:D7C2]' and HUMAN * 62 <= r[1] < HUMAN * 62 + 62)
            or (r[0] == '[DS:D7BE]' and PID * 15 <= r[1] < PID * 15 + 15) or (r[0] == '[DS:D7BA]' and PID * 8 <= r[1] < PID * 8 + 8)]


def sale(answer):
    tag = f'sale-reserve-{answer}'
    doc = json.loads((OUT / f'{tag}.json').read_text())
    offer = doc['offers'][0]
    weeks = [{**w, **player((OUT / f"{tag}-week{w['week']:02d}.1-0").read_bytes())} for w in doc['weeks']]
    other = [{'week': q['week'], 'key': q['key']} for q in doc.get('other_questions', [])]
    return {'list_keys': doc['list_keys'], 'listing_changes': doc['listing_changes'], 'listed': player((OUT / f'{tag}-listed.1-0').read_bytes()),
            'offer': {**{k: offer[k] for k in ('week', 'draws', 'screen_sha256', 'key')}, 'messages': messages(offer['private_text']),
                      'writes': of_the_sale(offer.get('changes', []))},
            'weeks': weeks, 'other_questions': other, 'week_error': doc.get('week_error')}


def player_keeper(image):
    """The sold goalkeeper's week: the squad count and the money (his row is not the reserve's)."""
    seen = player(image)
    return {k: seen[k] for k in ('count', 'funds', 'pending_sales', 'sold')}


def keeper():
    doc = json.loads((OUT / 'sale-keeper-y.json').read_text())
    weeks = [{**w, **player_keeper((OUT / f"sale-keeper-y-week{w['week']:02d}.1-0").read_bytes())} for w in doc['weeks']]
    return {'list_keys': doc['list_keys'], 'offer': {k: doc['offers'][0][k] for k in ('week', 'draws', 'screen_sha256', 'key')}, 'weeks': weeks,
            'stopped_in_week': doc['week_error']['week'],
            'prematch': [{'digest': p['digest'], 'key': p['key'], 'messages': messages(p['last_row'])} for p in doc['prematch']]}


def main():
    path = HERE / 'endings-r0001.json'
    if path.exists():
        print(f'{path.name} exists: records are never overwritten (rule 13)')
        return 1
    control = next(w for w in json.loads((h.OUT / 'stadium-control.json').read_text())['weeks'])
    record = {'task': 'T663', 'what': 'the other endings of the transfer market',
              'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=h.ROOT, text=True).strip(),
              'start_image_sha256': h.sha((h.OUT / 'start.1-0').read_bytes()), 'watch': 0, 'team_policy': h.POLICY,
              'control_week': {k: control[k] for k in ('week', 'draws', 'image_sha256')},
              'scenarios': {name: scenario(name) for name in endings.SCENARIOS}, 'sale': {a: sale(a) for a in 'yn'}, 'keeper_sold': keeper()}
    path.write_text(json.dumps(record, separators=(',', ':')) + '\n')
    print('wrote', path.name, path.stat().st_size)
    return 0


if __name__ == '__main__':
    sys.exit(main())
