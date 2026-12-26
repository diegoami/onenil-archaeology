#!/usr/bin/env python3
"""T672 (F667): the week's questions answered the other way, as runs of the original (needs the private cache; takes the
capture lock).

    python3 runs/T672/observe.py SCRATCH STEM SCENARIO ...    write STEM-rNNNN.json (append-only)

A scenario is a start image, an optional visit at the main menu (keys through the program's own queue, as
`runs/T657/observe.py`) and weeks. In a week the keys of the routines under study (`06E8:3B6B`, `06E8:30CB`, the offer
`01EF:3A21`) come from the scenario, given at the program's key reader `24BC:0C17`; every other key is the oracle's
(`runtime/emul/match.py`, unchanged). Watch match is off. Images are written to SCRATCH (private); the record holds digests,
differing bytes as decoded values and screen digests only; a change
inside a name (`TEXT_BLOCKS`, `is_text`) is recorded as place, length and digest, never as values (rule 14)."""
import fcntl
import hashlib
import importlib.util
import json
import os
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
sys.dont_write_bytecode = True
import save  # noqa: E402

_spec = importlib.util.spec_from_file_location('t672_t657', ROOT / 'runs/T657/observe.py')
T657 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T657)

POLICY = 'first-eligible-remaining-v2'
QUEUE_COUNT, QUEUE = 0xDE8E, 0xDE90
ESC, RETURN, LEFT, RIGHT, UP, DOWN, SPACE = 1, 2, 7, 8, 5, 6, 0x20
H, Y, NO = ord('H'), ord('y'), ord('n')

STARTS = {
    'shipped': ('.cache/One-Nil96/SAVE1.1-0', '6ef61bcf78af17a78cbbdc50b68839be169552464b4f2ee9eec5ea9b3740bc36'),
    'post-league30': ('.cache/saves/post-league30/SAVE1.1-0', 'b246c62ff3b39c1e0bec42b30eb192a712bea01f8ee38035699424e1c2b7aa12'),
    'offer-week13': ('.cache/oracle/T166/abad4b6945c6c9b6/week-04-13.1-0', '4a98e38402aa55124d4d1c737f0bbba3cb2d213c3e32263297bc2538aa79bc3f'),
}
# the squad list, H (a youth on trial), Return (goalkeeper), Return (the first trial period), Esc (F652)
HIRE = [SPACE, H, RETURN, RETURN, ESC]

# A question is answered by its plan: the keys, one for each key wait while the routine runs.
# `3B6B`: the wage box. `30CB`: the keep question and the contract dialog. `3A21`: the job question.
# (`post-league30`: the youth there asks more than the wage shown: refused, the message's key, four up, accepted)
SIGN = {'3B6B': [RETURN, SPACE] + [UP] * 4 + [RETURN, SPACE]}
SCENARIOS = {}


def scenario(name, start, visit, weeks, control=None):
    SCENARIOS[name] = {'start': start, 'visit': visit, 'weeks': weeks, 'control': control}


# Each list entry is one week: {routine: keys}.
scenario('trial-escape', 'shipped', HIRE, [{'3B6B': [ESC]}, {}])
scenario('trial-proposed', 'shipped', HIRE, [{'3B6B': [RETURN, SPACE]}, {}], 'trial-escape')
scenario('trial-other', 'shipped', HIRE, [{'3B6B': [UP] * 10 + [RETURN, SPACE]}, {}], 'trial-escape')
scenario('trial-low', 'shipped', HIRE, [{'3B6B': [DOWN] * 10 + [RETURN, SPACE] + [UP] * 10 + [RETURN, SPACE]}, {}], 'trial-escape')
scenario('keep-no', 'post-league30', HIRE, [dict(SIGN), {'30CB': [NO]}, {}])
scenario('keep-yes', 'post-league30', HIRE, [dict(SIGN), {'30CB': [Y] + [RETURN] * 5 + [SPACE]}, {}], 'keep-no')
scenario('offer-no', 'offer-week13', [], [{'3A21': [NO]}, {}])
scenario('offer-yes', 'offer-week13', [], [{'3A21': [Y]}, {}], 'offer-no')
DEFAULT_SCENARIOS = tuple(SCENARIOS)
STARTS['t704-week8-after-hire'] = (
    '.cache/oracle/T704/after-action-12.1-0',
    'd32e5175cd217f363171fd346dd5fc1363b9d7f7d1501272eb41b3f7f97a6e80',
)
scenario('t704-trial-retry', 't704-week8-after-hire', [], [{'3B6B': [9, RETURN, SPACE, 10, RETURN, SPACE]}])


# routine: (entry, the instructions at which the run is snapshotted after entry, the one that ends it)
HOOKS = {
    '3B6B': ('06E8:3B6B', {'returned': '01EF:0146', 'slot-done': '01EF:01A5'}, '01EF:01A5'),
    '30CB': ('06E8:30CB', {'asked': '06E8:30DF', 'contract-opened': '0AB9:C0A3', 'contract-returned': '06E8:310C', 'returned': '06E8:311F'}, '06E8:311F'),
    '3A21': ('01EF:3AA3', {'answered': '01EF:3AA6', 'moved': '01EF:3AC0', 'returned': '01EF:3ACD'}, '01EF:3ACD'),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


# The saved blocks, or places in them, that hold the game's names: their bytes are never recorded as values (rule 14).
# `[DS:DCCC]` surnames (11 bytes a person), `[DS:DCD4]` their initials, `[DS:D7AA]` the players' initials, the initial
# of each best-player entry of `[DS:DCC0]` (46 bytes a club, F191) and of each transfer-log entry of `[DS:DCE2]`
# (18 bytes an entry, 0x233A a manager, F551).
TEXT_BLOCKS = {'[DS:DCCC]': 11, '[DS:DCD4]': 1, '[DS:D7AA]': 1}
OFFSETS = {}
_at = 0
for _destination, _size in save.BLOCKS:
    OFFSETS[_destination] = (_at, _size)
    _at += _size


def is_text(destination, offset):
    if destination in TEXT_BLOCKS:
        return True
    if destination == '[DS:DCC0]':
        return offset % 46 in (32, 38, 44)
    if destination == '[DS:DCE2]':
        return offset % 0x233A % 18 == 0
    return False


def split(a, b):
    """(the differing bytes outside the names, as `T657.differing` lists them; the changes inside the names: place,
    length, count of differing bytes and sha256 digests, never a value). A surname is digested as its 11-byte entry; a
    one-byte place (a digest of one byte would give it away) by the digest of its whole block."""
    rows, text = [], {}
    for destination, (start, size) in OFFSETS.items():
        name, width = T657.TABLES.get(destination, (destination, 0))
        for i in range(size):
            x, y = a[start + i], b[start + i]
            if x == y:
                continue
            if not is_text(destination, i):
                rows.append([name, i // width if width else 0, i % width if width else i, x, y])
                continue
            length = TEXT_BLOCKS.get(destination, 1)
            offset = i - i % length
            entry = text.setdefault((destination, offset), {'block': destination, 'offset': offset, 'length': length,
                                                            'changed': 0})
            entry['changed'] += 1
    for (destination, offset), entry in text.items():
        start, size = OFFSETS[destination]
        span = slice(start + offset, start + offset + entry['length']) if entry['length'] > 1 else slice(start, start + size)
        key = 'sha256' if entry['length'] > 1 else 'block_sha256'
        entry[f'{key}_before'], entry[f'{key}_after'] = sha(a[span]), sha(b[span])
    return rows, list(text.values())


def exchanged(a, b, text):
    """Pairs of changed places of one block whose contents changed places."""
    out = []
    for i, one in enumerate(text):
        for two in text[i + 1:]:
            if one['block'] != two['block']:
                continue
            start = OFFSETS[one['block']][0]
            p, q, n = start + one['offset'], start + two['offset'], one['length']
            if a[p:p + n] == b[q:q + n] and a[q:q + n] == b[p:p + n]:
                out.append([one['block'], one['offset'], two['offset']])
    return out


def clean_selection(selection):
    """The oracle's team repair, without the screen line it answered (it names the club)."""
    out = dict(selection)
    line = out.pop('refusal')
    out['refusal_kind'] = 'ineligible player' if 'ineligible' in line else 'insufficient players'
    out['refusal_sha256'], out['refusal_length'] = sha(line.encode('cp437')), len(line)
    return out


def question_changes(q, images):
    """The changes between each snapshot of a question and the next."""
    order = list(images)
    q['written'], q['written_text'], q['exchanged'] = {}, {}, []
    for a, b in zip(order, order[1:]):
        rows, text = split(images[a], images[b])
        q['written'][f'{a} to {b}'] = rows
        if text:
            q['written_text'][f'{a} to {b}'] = text
            q['exchanged'] += exchanged(images[a], images[b], text)
    q['image_sha256'] = {k: sha(v) for k, v in images.items()}


def blocks(image):
    out, at = {}, 0
    for destination, size in save.BLOCKS:
        out[destination] = sha(image[at:at + size])[:16]
        at += size
    return out


def counts(a, b):
    out = {}
    for table, *_ in T657.differing(a, b):
        out[table] = out.get(table, 0) + 1
    return out


def watch_values(g, o):
    """The decoded words of a question."""
    ds = g.DS * 16
    return {'week': o.image()[144042], 'clubs_held': list(g.mem(ds + 0xDCBA, 2))}


def run(name, out):
    import oracle
    import configuration
    s = SCENARIOS[name]
    path, digest = STARTS[s['start']]
    raw = (ROOT / path).read_bytes()
    assert sha(raw) == digest, 'not the declared start image'
    o = oracle.Oracle(raw, team_policy=POLICY)
    g = o.w.g
    if name == 't704-trial-retry':
        # T704 ends timed delays at once.
        g.code_hook('24BC:19A6', lambda g: g.put(g.reg('ss') * 16 + ((g.reg('sp') + 4) & 0xFFFF), b'\0\0'))
    watch_was_on = bool(o.image()[T657.WATCH])
    if watch_was_on:
        configuration.set_watch(o, 0)
    assert o.image()[T657.WATCH] == 0
    ds = g.DS * 16
    result = {'start': s['start'], 'start_file': path, 'start_file_sha256': digest, 'start_image_sha256': sha(o.image()),
              'watch_set_off': watch_was_on, 'control': s['control']}
    state = {'menu': list(s['visit']), 'plan': {}, 'armed': None, 'base': 0}
    log = {'keys': [], 'questions': [], 'values': []}

    def give(code):
        g.put(ds + QUEUE_COUNT, (1).to_bytes(2, 'little'))
        g.put(ds + QUEUE, code.to_bytes(2, 'little'))

    def waits(g):
        if g.word_at(ds + QUEUE_COUNT):
            return
        if state['menu']:
            log['keys'].append(['menu', state['menu'][0], o.w.draws - state['base'], g.screen().digest()])
            give(state['menu'].pop(0))
        elif state['armed']:
            routine = state['armed']
            question = log['questions'][-1]
            if 'first-wait' not in question['_images']:
                question['_images']['first-wait'] = o.image()
                question['draws']['first-wait'] = o.w.draws - state['base']
            todo = state['plan'].get(routine)
            if todo:
                log['keys'].append([routine, todo[0], o.w.draws - state['base'], g.screen().digest()])
                give(todo.pop(0))

    g.code_hook('24BC:0C17', waits)

    def entry(routine):
        def hook(g):
            state['armed'] = routine
            q = {'routine': routine, 'draws': {'entry': o.w.draws - state['base']}, '_images': {'entry': o.image()}, 'values': {}}
            if routine in ('3B6B', '30CB'):
                pid = g.stack_word(4) if routine == '3B6B' else g.stack_word(8)
                p8 = g.far(0xD7BA) + 8 * pid
                p15 = g.far(0xD7BE) + 15 * pid
                q['values'] = {'player': pid, 'age': g.mem(p8 + 1, 1)[0], 'code': g.mem(p8 + 4, 1)[0],
                               'status': g.mem(p15 + 13, 1)[0], 'weeks': g.mem(p15 + 12, 1)[0], 'wage_code': g.mem(p15 + 9, 1)[0]}
            log['questions'].append(q)
        return hook

    def later(routine, label, last):
        def hook(g):
            if state['armed'] != routine:
                return
            q = log['questions'][-1]
            q['_images'].setdefault(label, o.image())
            q['draws'].setdefault(label, o.w.draws - state['base'])
            if routine == '30CB' and label == 'contract-returned':
                q['values']['contract_answer'] = g.reg('ax') & 0xFF
            if routine == '30CB' and label == 'asked':
                q['values']['keep_answer'] = g.reg('ax') & 0xFF
            if routine == '3A21' and label == 'answered':
                q['values']['answer'] = g.reg('ax') & 0xFF
            if routine == '3B6B' and label == 'returned':
                q['values']['answer'] = g.reg('ax') & 0xFF
            if last:
                state['armed'] = None
        return hook

    for routine, (first, after, last) in HOOKS.items():
        g.code_hook(first, entry(routine))
        for label, address in after.items():
            g.code_hook(address, later(routine, label, address == last))

    def demanded(g):
        log['questions'][-1]['values']['demand_code'] = g.reg('ax') & 0xFF

    def entered(g):
        bp = g.reg('ss') * 16 + g.reg('bp')
        offered, demand = g.mem(bp - 2, 1)[0], g.mem(bp - 3, 1)[0]
        log['questions'][-1]['values'].setdefault('return_pressed', []).append([offered, demand])

    def wage(g):
        log['questions'][-1]['values'].setdefault('wage_shown', []).append(g.reg('ax') | g.reg('dx') << 16)

    g.code_hook('06E8:3BB0', demanded)
    g.code_hook('06E8:3CB5', entered)
    g.code_hook('06E8:3C36', wage)

    # the visit
    if state['menu']:
        o.draws_before = state['base'] = o.w.draws
        start = o.w.draws
        key = state['menu'].pop(0)
        log['keys'].append(['menu', key, 0, g.screen().digest()])
        give(key)
        assert g.run(max_steps=600_000_000), 'no key wait at the end of the visit'
        assert not state['menu'] and 'PLAY NEXT GAME' in g.screen().text(), 'the visit does not end at the main menu'
        image = o.image()
        changes, text = split(raw, image)
        result['visit'] = {'draws': o.w.draws - start, 'image_sha256': sha(image), 'changes': changes, 'changes_text': text}
        (out / f'{name}.visit').write_bytes(image)
    result['weeks'] = []
    for n, plan in enumerate(s['weeks'], 1):
        state['plan'] = {k: list(v) for k, v in plan.items()}
        state['base'] = o.draws_before = o.w.draws
        log['keys_before'], log['q_before'] = len(log['keys']), len(log['questions'])
        seen = len(o.w.events)
        week0 = o.image()
        img, info = o.week()
        (out / f'{name}.week{n}').write_bytes(img)
        screens = [[e['action'], e['draws'] - state['base'], e['digest']] for e in o.w.events[seen:] if e['kind'] == 'screen']
        delays = sum(e['kind'] == 'delay' for e in o.w.events[seen:])
        questions = []
        for q in log['questions'][log['q_before']:]:
            images = q.pop('_images')
            order = list(images)
            question_changes(q, images)
            first, last = state['base'] + q['draws']['entry'], state['base'] + list(q['draws'].values())[-1]
            q['draw_calls'] = [[e['n'], e['callers'][:4]] for e in o.w.events if e['kind'] == 'draw' and first <= e['i'] < last]
            questions.append(q)
            for k, v in images.items():
                (out / f'{name}.week{n}.q{len(questions)}.{k}').write_bytes(v)
        unused = {k: v for k, v in state['plan'].items() if v}
        first = next((e for e in o.w.events[seen:] if e['kind'] == 'draw'), None)
        result['weeks'].append({'week_byte_before': week0[144042], 'week_byte_after': img[144042], 'draws': info['draws'],
                                'image_sha256': info['image_sha256'], 'block_sha256': blocks(img), 'keys': log['keys'][log['keys_before']:],
                                'oracle_keys': screens, 'delay_stops': delays, 'unused_keys': unused, 'questions': questions,
                                'team_selections': [clean_selection(t) for t in info['team_selections']], 'unsupported': info['unsupported'],
                                'first_draw': first and {'seed_before': first['seed_before'], 'n': first['n']}})
        (out / f'{name}.json').write_text(json.dumps(result))
        print(name, 'week', n, info['week'], info['draws'], info['image_sha256'][:8], flush=True)
    result['menu_keys'] = [k for k in log['keys'] if k[0] == 'menu']
    result['done'] = True
    (out / f'{name}.json').write_text(json.dumps(result))


def main():
    out, stem, names = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3:] or DEFAULT_SCENARIOS
    out.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    running = []
    for name in names:
        while len(running) >= 4:
            running.remove(os.wait()[0])
        pid = os.fork()
        if pid == 0:
            try:
                run(name, out)
            except BaseException:  # noqa: BLE001
                traceback.print_exc()
                sys.stdout.flush()
                os._exit(1)
            sys.stdout.flush()
            os._exit(0)
        running.append(pid)
    while running:
        running.remove(os.wait()[0])
    record = {'schema': 'onenil-arch/t672-week-answers/1', 'policy': POLICY, 'starts': {k: {'file': v[0], 'sha256': v[1]} for k, v in STARTS.items()},
              'scenarios': {}}
    for name in names:
        visit = json.loads((out / f'{name}.json').read_text()) if (out / f'{name}.json').exists() else {'failed': True}
        control = SCENARIOS[name]['control']
        visit['plan'] = {'visit': SCENARIOS[name]['visit'], 'weeks': SCENARIOS[name]['weeks']}
        if control and visit.get('done'):
            for n, week in enumerate(visit['weeks'], 1):
                mine, other = out / f'{name}.week{n}', out / f'{control}.week{n}'
                if other.exists():
                    week['unlike_control'] = counts(other.read_bytes(), mine.read_bytes())
        record['scenarios'][name] = visit
    n = 1
    while (HERE / f'{stem}-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'{stem}-r{n:04d}.json', 'x') as handle:
        json.dump(record, handle, separators=(',', ':'))
        handle.write('\n')


if __name__ == '__main__':
    main()
