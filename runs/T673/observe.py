#!/usr/bin/env python3
"""T673 (F668): a human at a club abroad (needs the private cache; takes the capture lock).

    python3 runs/T673/observe.py SCRATCH STEM SCENARIO ...     write STEM-rNNNN.json (append-only)

A club is abroad when its country (`[DS:D7B6]`, one byte a club) is not the league's (`DS:DCD8`). Scenarios start
from a corpus save (Watch match switched off) or from a new game made through the original's own prompts (T323's
harness, from the title screen). Keys at the menu go into the program's queue at `24BC:0C17`. Every write into the
nationality block `[DS:D7AE]` (the league file's, one byte a player) is noted, and every read of it: by address and
phase (the keys, the save, the week), and separately the reads of the hired youth's byte. A change inside a name is recorded as place, length and digest, never as values."""
import fcntl
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    found = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(found)
    return found


T657 = module('t673_t657', 'runs/T657/observe.py')
save = T657.save
ESC, RETURN, LEFT, UP, DOWN, SPACE = 1, 2, 7, 5, 6, 0x20
PAGE_UP, SAVE_KEY, H = 0x0B, 0xCF, ord('H')
BLOCK = 0xF51                                   # `[DS:D7AE]`, one byte a player with entry 0
# the names' places (as T672): surnames 11 bytes a person, their initials, the players' initials, and the initial
# bytes of the best-player records and the transfer logs
TEXT = {'[DS:DCCC]': 11, '[DS:DCD4]': 1, '[DS:D7AA]': 1}


def apply_job(place):
    """`Other teams` (Up from the cursor's row 17, Return), one division back to the first page (the super league),
    PageUp to its first place, Down to the place, Return: apply."""
    return [UP, RETURN, LEFT, PAGE_UP] + [DOWN] * (place - 1) + [RETURN]


# the squad list, hire (goalkeeper, the first trial period), INS: the youth's details (they print the country), out
INSERT = 0x0D
YOUTH = [SPACE, H, RETURN, RETURN, INSERT, ESC]
JOB = apply_job(5) + [ord('y'), SPACE, ESC]
# name: (start, keys)
SCENARIOS = {
    'shipped-refused': ('shipped', apply_job(5) + [SPACE, ESC]),
    'new-none': ('new-season', []),
    'job-no': ('new-season', apply_job(5) + [ord('n'), ESC]),
    'job': ('new-season', JOB),
    'job-youth': ('new-season', JOB + YOUTH),
    'home-youth': ('new-season', YOUTH),
    'newgame': ('newgame', []),
    'newgame-youth': ('newgame', YOUTH),
}
NEW_GAME_CLUB = 'Juventus'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def split(a, b):
    """(the differing bytes outside the names as `T657.differing` lists them, the changes inside the names as place,
    length, sha256 before and after)."""
    rows, text, start = [], {}, 0
    for destination, size in save.BLOCKS:
        name, width = T657.TABLES.get(destination, (destination, 0))
        for i in range(size):
            x, y = a[start + i], b[start + i]
            if x == y:
                continue
            named = destination in TEXT or (destination == '[DS:DCC0]' and i % 46 in (32, 38, 44)) or (
                destination == '[DS:DCE2]' and i % 0x233A % 18 == 0)
            if not named:
                rows.append([name, i // width if width else 0, i % width if width else i, x, y])
                continue
            length = TEXT.get(destination, 1)
            at = i - i % length
            text[destination, at] = (start + at, length, size, start)
        start += size
    hidden = []
    for (destination, at), (where, length, size, begin) in text.items():
        span = slice(where, where + length) if length > 1 else slice(begin, begin + size)
        hidden.append({'block': destination, 'offset': at, 'length': length, 'digest_of': 'entry' if length > 1 else 'block',
                       'before': sha(a[span]), 'after': sha(b[span])})
    return rows, hidden


def new_game():
    T323 = module('t673_t323', 'runs/T323/run.py')
    plain = T323.division_of
    T323.division_of = lambda screen: ('SUPER LEAGUE' if any('SUPER LEAGUE' in line for line in screen.lines()[2:3])
                                       else plain(screen))
    return T323, dict(T323.SETS[0], id='abroad', division='SUPER LEAGUE', club=NEW_GAME_CLUB)


def manager(g):
    m = g.mem(g.far(0xD7D2) + 4, 1)[0]
    club = g.rd(0xDCB9 + m, 1)
    record = g.far(0xD7C2) + 62 * (club - 1)
    return {'manager': m, 'club': club, 'country': g.mem(g.far(0xD7B6) + club - 1, 1)[0], 'league_country': g.rd(0xDCD8, 1),
            'club_36h': g.mem(record + 0x36, 1)[0]}


def own_list(g, m):
    """The twenty words of the manager's own list (the game record + 28h m + 30h)."""
    return [g.word_at(g.far(0xD7D2) + 0x28 * m + 0x30 + 2 * k) for k in range(20)]


def run(name, out):
    from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
    import configuration
    import oracle
    begin, keys_declared = SCENARIOS[name]
    stages = None
    if begin == 'newgame':
        T323, declared = new_game()
        game = T323.NewGame(declared)
        screen = game.play()
        o = oracle.Oracle.__new__(oracle.Oracle)
        o.team_policy, o.w, o.g, o.draws_before = T657.POLICY, game.w, game.g, game.w.draws
        stages = [[s['key'], s['note'], s['draws'], s['screen_sha256']] for s in game.stages]
    else:
        raw = T657.shipped() if begin == 'shipped' else (ROOT / '.cache/saves' / begin / 'SAVE1.1-0').read_bytes()
        o = oracle.Oracle(raw, team_policy=T657.POLICY)
    g = o.w.g
    made = o.image()
    if made[T657.WATCH]:
        configuration.set_watch(o, 0)
    ds, base = g.DS * 16, g.far(0xD7AE)
    first = o.w.draws
    before = o.image()
    league = g.mem(base, BLOCK)
    result = {'start': begin, 'made_image_sha256': sha(made), 'start_image_sha256': sha(before),
              'at_start': manager(g), 'nationality_block_sha256': sha(league)}
    if stages:
        result['new_game_stages'] = stages
    writes, reads, state = [], {}, {'youth': None, 'phase': 'menu'}

    def written(uc, access, address, size, value, data):
        writes.append([state['phase'], address - base, size, value, g.where()])

    def read(uc, access, address, size, value, data):
        key = (state['phase'], g.where(), address - base, size)
        reads[key] = reads.get(key, 0) + 1

    g.mu.hook_add(UC_HOOK_MEM_WRITE, written, None, base, base + BLOCK - 1)
    g.mu.hook_add(UC_HOOK_MEM_READ, read, None, base, base + BLOCK - 1)
    todo, keys = list(keys_declared), []

    def give():
        keys.append([todo[0], o.w.draws - first, g.screen().digest()])
        g.put(ds + T657.QUEUE_COUNT, (1).to_bytes(2, 'little'))
        g.put(ds + T657.QUEUE, todo.pop(0).to_bytes(2, 'little'))

    def waits(g):
        if todo and not g.word_at(ds + T657.QUEUE_COUNT):
            give()

    hook = g.code_hook
    hook('24BC:0C17', waits)
    listed = own_list(g, manager(g)['manager'])
    if todo:
        give()
        assert g.run(max_steps=600_000_000), 'no key wait at the end of the keys'
    assert not todo, f'keys left: {todo}'
    assert 'PLAY NEXT GAME' in g.screen().text(), 'the keys do not end at the main menu'
    after = o.image()
    rows, hidden = split(before, after)
    result.update({'keys': keys, 'draws': o.w.draws - first, 'at_menu': manager(g), 'changes': rows,
                   'changes_in_names': hidden, 'image_sha256': sha(after)})
    hired = [w for w, v in zip(own_list(g, manager(g)['manager']), listed) if w and w != v]
    if hired:
        pid = hired[0]
        state['youth'] = pid
        p15 = g.mem(g.far(0xD7BE) + 15 * pid, 15)
        result['youth'] = {'player': pid, 'byte_before': league[pid], 'byte_after': g.mem(base + pid, 1)[0],
                           'weeks': p15[0xC], 'status': p15[0xD]}
    saved = None
    if name == 'newgame-youth':
        state['phase'] = 'save'
        g.put(ds + T657.QUEUE_COUNT, (1).to_bytes(2, 'little'))
        g.put(ds + T657.QUEUE, SAVE_KEY.to_bytes(2, 'little'))
        files = {n: sha(b) for n, b in g.files.items()}
        assert g.run(max_steps=600_000_000), 'no key wait after the save'
        saved = bytes(g.files['SAVE1.1-0'])
        result['save'] = {'key': SAVE_KEY, 'files_changed': sorted(n for n, b in g.files.items() if sha(b) != files.get(n)),
                          'saved_sha256': sha(saved), 'saved_is_the_image': saved == o.image()}
    state['phase'] = 'week'
    o.draws_before = o.w.draws
    image, info = o.week()
    result['week'] = {k: info[k] for k in ('week', 'draws', 'unsupported', 'image_sha256')}
    result['week']['result'] = info['result']['goals'] if info['result'] else None
    result['week']['at_end'] = manager(g)
    (out / f'{name}.week').write_bytes(image)
    result['nationality_writes'] = writes
    block, youth = {}, {}
    for (phase, where, offset, size), count in reads.items():
        key = f'{phase} {where}'
        block[key] = block.get(key, 0) + count
        if state['youth'] is not None and offset <= state['youth'] < offset + size:
            youth[key] = youth.get(key, 0) + count
    result['block_reads'], result['youth_reads'] = block, youth
    if saved is not None:
        T323, declared = new_game()
        fresh = T323.NewGame(declared)
        h = fresh.g
        h.files['SAVE1.1-0'] = saved
        assert h.run(max_steps=400_000_000)
        h.press('y')
        assert h.run(max_steps=400_000_000), 'the load does not reach a key wait'
        again = oracle.Oracle.__new__(oracle.Oracle)
        again.w, again.g = fresh.w, h
        loaded = again.image()
        assert 'PLAY NEXT GAME' in h.screen().text()
        pid = result['youth']['player']
        result['reload'] = {'loaded_is_the_save': loaded == saved, 'loaded_sha256': sha(loaded),
                            'byte': h.mem(h.far(0xD7AE) + pid, 1)[0], 'at_menu': manager(h),
                            'nationality_block_sha256': sha(h.mem(h.far(0xD7AE), BLOCK))}
    (out / f'{name}.json').write_text(json.dumps(result))


def main():
    out, stem, names = Path(sys.argv[1]), sys.argv[2], sys.argv[3:] or list(SCENARIOS)
    out.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    running = []
    for name in names:
        while len(running) >= 4:
            running.remove(os.wait()[0])
        pid = os.fork()
        if pid == 0:
            run(name, out)
            sys.stdout.flush()
            os._exit(0)
        running.append(pid)
    while running:
        running.remove(os.wait()[0])
    record = {'schema': 'onenil-arch/t673-abroad/1', 'scenarios': {}}
    for name in names:
        found = json.loads((out / f'{name}.json').read_text()) if (out / f'{name}.json').exists() else {'failed': True}
        found['declared_keys'] = SCENARIOS[name][1]
        record['scenarios'][name] = found
    n = 1
    while (HERE / f'{stem}-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'{stem}-r{n:04d}.json', 'x') as handle:
        json.dump(record, handle, separators=(',', ':'))
        handle.write('\n')


if __name__ == '__main__':
    main()
