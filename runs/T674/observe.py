#!/usr/bin/env python3
"""T674 (F669): does a reload matter for play at a club abroad? (needs the private cache; takes the capture lock)

    python3 runs/T674/observe.py SCRATCH STEM SCENARIO ...     write STEM-rNNNN.json (append-only)

It uses T673's runner (`runs/T673/observe.py`). Until that is on the branch, `T673_ROOT` names a checkout that has it.
`same-...` and `inter-...` take a job abroad and hire a youth through the menu, then play one week either going on in
the session, or after `F7` and a fresh start that loads the save, or after that reload with the youth's nationality
byte put back (a declared poke, the control for everything else a reload changes). `offer-...` declares the week's job
offer and answers it."""
import fcntl
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
T673_ROOT = Path(os.environ.get('T673_ROOT', ROOT))
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t674_t673', T673_ROOT / 'runs/T673/observe.py')
T673 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T673)
T657, save, sha, split = T673.T657, T673.save, T673.sha, T673.split
ESC, RETURN, UP, SPACE, H = T673.ESC, T673.RETURN, T673.UP, T673.SPACE, T673.H
QUEUE_COUNT, QUEUE = T657.QUEUE_COUNT, T657.QUEUE
YES, NO = ord('y'), ord('n')
# the return address of `6D04`'s one draw (`call far 232A:076D` at 6D8D)
INTERNATIONALS = '1B55:6D92'
GAME_OFFER = 0x19                                   # the game record's byte +18h + manager 1: the club offering

# the same week: T673's `job-youth` (from `new-season`: the job at place 5, then a youth on the first trial period)
SAME = ('new-season', T673.SCENARIOS['job-youth'][1])
# the internationals pass runs every sixth week: from week 5, the job at place 12 and a youth on a trial of 4 games
# (Up on the length wraps from 1 to 4), so he is still in the manager's list when week 6 comes
INTER = ('league-one-verified', T673.apply_job(12) + [YES, SPACE, ESC, SPACE, H, RETURN, UP, RETURN, ESC])
# name: (flow, start, how)
SCENARIOS = {f'{flow}-{how}': (flow, start, how) for flow, start in (('same', SAME), ('inter', INTER))
             for how in ('session', 'reload', 'reload-set')}
# the week's offer declared: club 30 (place 5 of `new-season`, +36h 5, abroad) in the game record's offer byte
OFFER = {'club': 30, 'offset': GAME_OFFER}
SCENARIOS.update({'offer-yes': ('offer', ('new-season', []), YES), 'offer-no': ('offer', ('new-season', []), NO)})


def start_machine(start):
    import configuration
    import oracle
    raw = (ROOT / '.cache/saves' / start / 'SAVE1.1-0').read_bytes()
    o = oracle.Oracle(raw, team_policy=T657.POLICY)
    if o.image()[T657.WATCH]:
        configuration.set_watch(o, 0)
    return o, sha(raw)


def give(g, code):
    g.put(g.DS * 16 + QUEUE_COUNT, (1).to_bytes(2, 'little'))
    g.put(g.DS * 16 + QUEUE, code.to_bytes(2, 'little'))


def keys_at_waits(g, todo, enabled):
    def waits(g):
        if enabled() and todo and not g.word_at(g.DS * 16 + QUEUE_COUNT):
            give(g, todo.pop(0))
    g.code_hook('24BC:0C17', waits)


def reloaded(o):
    """`F7`, then a fresh start from the title screen that loads the save; the new machine as an oracle."""
    import oracle
    g = o.w.g
    give(g, T673.SAVE_KEY)
    assert g.run(max_steps=600_000_000), 'no key wait after the save'
    saved = bytes(g.files['SAVE1.1-0'])
    assert saved == o.image(), 'the save is not the image'
    T323, declared = T673.new_game()
    fresh = T323.NewGame(declared)
    h = fresh.g
    h.files['SAVE1.1-0'] = saved
    assert h.run(max_steps=400_000_000)
    h.press('y')
    assert h.run(max_steps=400_000_000), 'the load does not reach a key wait'
    again = oracle.Oracle.__new__(oracle.Oracle)
    again.team_policy, again.w, again.g, again.draws_before = o.team_policy, fresh.w, h, fresh.w.draws
    assert again.image() == saved, 'the loaded state does not read back as the save'
    return again


def play(o, pid=None):
    """One week; with `pid`, every read of that player's nationality byte by address, and every write of the block."""
    from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
    g = o.w.g
    base = g.far(0xD7AE)
    reads, writes = {}, []

    def read(uc, access, address, size, value, data):
        if address - base <= pid < address - base + size:
            where = g.where()
            reads[where] = reads.get(where, 0) + 1

    def written(uc, access, address, size, value, data):
        writes.append([address - base, size, value, g.where()])

    if pid is not None:
        g.mu.hook_add(UC_HOOK_MEM_READ, read, None, base, base + T673.BLOCK - 1)
    g.mu.hook_add(UC_HOOK_MEM_WRITE, written, None, base, base + T673.BLOCK - 1)
    seen = len(o.w.events)
    o.draws_before = o.w.draws
    image, info = o.week()
    draws = [e for e in o.w.events[seen:] if e['kind'] == 'draw']
    inter = [e['n'] for e in draws if INTERNATIONALS in e['callers']]
    chain = [[e['n'], e['callers'][:4]] for e in draws]
    out = {'week': info['week'], 'draws': info['draws'], 'unsupported': info['unsupported'],
           'image_sha256': info['image_sha256'], 'result': info['result']['goals'] if info['result'] else None,
           'draw_sequence_sha256': sha(json.dumps(chain).encode()), 'internationals_draws': inter,
           'nationality_writes': writes}
    if pid is not None:
        out['nationality_reads'] = reads
    return image, out


def menu_flow(name, out):
    flow, (start, keys), how = SCENARIOS[name]
    o, save_sha = start_machine(start)
    g = o.w.g
    first = o.w.draws
    before = o.image()
    listed = T673.own_list(g, T673.manager(g)['manager'])
    todo = list(keys)
    keys_at_waits(g, todo, lambda: True)
    give(g, todo.pop(0))
    assert g.run(max_steps=600_000_000), 'no key wait at the end of the keys'
    assert not todo and 'PLAY NEXT GAME' in g.screen().text(), 'the keys do not end at the main menu'
    menu = o.image()
    pid = [w for w, v in zip(T673.own_list(g, T673.manager(g)['manager']), listed) if w and w != v][0]
    record = g.mem(g.far(0xD7BA) + 8 * pid, 8)
    p15 = g.mem(g.far(0xD7BE) + 15 * pid, 15)
    result = {'start': start, 'save_sha256': save_sha, 'start_image_sha256': sha(before), 'keys_draws': o.w.draws - first,
              'menu_image_sha256': sha(menu), 'at_menu': T673.manager(g),
              'youth': {'player': pid, 'byte': g.mem(g.far(0xD7AE) + pid, 1)[0], 'rating': record[4], 'age': record[1],
                        'trial': p15[0xC], 'status': p15[0xD]}}
    machine = o
    if how != 'session':
        machine = reloaded(o)
        h = machine.w.g
        result['youth']['byte_after_reload'] = h.mem(h.far(0xD7AE) + pid, 1)[0]
        if how == 'reload-set':
            h.put(h.far(0xD7AE) + pid, bytes([result['youth']['byte']]))
            result['poked'] = result['youth']['byte']
    image, result['week'] = play(machine, pid)
    (out / f'{name}.week').write_bytes(image)
    (out / f'{name}.json').write_text(json.dumps(result))


def offer_flow(name, out):
    _, (start, _), answer = SCENARIOS[name]
    o, save_sha = start_machine(start)
    g = o.w.g
    address = g.far(0xD7D2) + OFFER['offset']
    was = g.mem(address, 1)[0]
    before = o.image()
    g.put(address, bytes([OFFER['club']]))
    result = {'start': start, 'save_sha256': save_sha, 'start_image_sha256': sha(before),
              'declared': dict(OFFER, was=was), 'answer': answer, 'at_start': T673.manager(g), 'asked': []}
    todo, state = [answer], {'on': False}

    def asked(g):
        if not result['asked']:
            state['on'] = True
        result['asked'].append(o.w.draws)

    g.code_hook('01EF:3A21', asked)
    keys_at_waits(g, todo, lambda: state['on'])
    weeks = []
    for number in (1, 2):
        image, found = play(o)
        (out / f'{name}.week{number}').write_bytes(image)
        found['at_end'] = T673.manager(g)
        found['offer_byte'] = g.mem(address, 1)[0]
        weeks.append(found)
    result['weeks'], result['answer_given'] = weeks, not todo
    (out / f'{name}.json').write_text(json.dumps(result))


def against(a, b, pid):
    rows, hidden = split(a, b)
    tables = {}
    for table, *_ in rows:
        tables[table] = tables.get(table, 0) + 1
    return {'tables': tables, 'names': len(hidden),
            'youth': [r for r in rows if r[0] in ('players8', 'players15') and r[1] == pid]}


def main():
    out, stem, names = Path(sys.argv[1]), sys.argv[2], sys.argv[3:]
    out.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    running = []
    for name in names:
        while len(running) >= 4:
            running.remove(os.wait()[0])
        pid = os.fork()
        if pid == 0:
            (offer_flow if SCENARIOS[name][0] == 'offer' else menu_flow)(name, out)
            sys.stdout.flush()
            os._exit(0)
        running.append(pid)
    while running:
        running.remove(os.wait()[0])
    record = {'schema': 'onenil-arch/t674-reload/1', 'scenarios': {}}
    for name in names:
        found = json.loads((out / f'{name}.json').read_text()) if (out / f'{name}.json').exists() else {'failed': True}
        flow, _, how = SCENARIOS[name]
        base = out / f'{flow}-session.week'
        if flow != 'offer' and how != 'session' and base.exists() and (out / f'{name}.week').exists():
            found['against_session'] = against(base.read_bytes(), (out / f'{name}.week').read_bytes(),
                                               found['youth']['player'])
        record['scenarios'][name] = found
    n = 1
    while (HERE / f'{stem}-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'{stem}-r{n:04d}.json', 'x') as handle:
        json.dump(record, handle, separators=(',', ':'))
        handle.write('\n')


if __name__ == '__main__':
    main()
