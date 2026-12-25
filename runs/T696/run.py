#!/usr/bin/env python3
"""T696 (F691), part 2: a youth hired abroad before the scout's nationality test (01EF:1043) and the buyer search (06E8:2BA1), in the session and after a reload.

    python3 runs/T696/run.py      needs the private cache; the caller holds .cache/capture.lock; writes `youth-r0001.json`, never over one

The youth is T674's (`same`: the corpus save `new-season`, the job at place 5, a youth on the first trial period, by the menu's keys). At the main menu each routine is
CALLED on the game's own memory (declared: a harness call, not a week): `1043` with the manager's conditions byte set to "domestic" only and then "foreign" only;
`2BA1(youth)` once for every club 1..176 as the buyer, by setting AX to that club as its first draw returns (06E8:2BC4). The seed word and the two condition bytes are
put back after each call. Then `F7`, a fresh start that loads the save (T674), and the same calls."""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t696_t674', ROOT / 'runs/T674/observe.py')
T674 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T674)
T673, sha = T674.T673, T674.sha


def call(o, segment, offset, words, sentinel, force=None):
    """A near routine of `segment` called with `words` pushed in order; (AX, draws)."""
    from unicorn import x86_const as X
    g, mu = o.w.g, o.w.g.mu
    context = mu.context_save()
    seed = g.far(0xDE84)
    kept = g.mem(seed, 2)
    base = (g.load + segment) & 0xFFFF
    ss, sp = g.reg('ss'), g.reg('sp')
    for word in [*words, sentinel]:
        sp = (sp - 2) & 0xFFFF
        g.put(ss * 16 + sp, word.to_bytes(2, 'little'))
    mu.reg_write(X.UC_X86_REG_SP, sp)
    mu.reg_write(X.UC_X86_REG_DS, g.DS)
    mu.reg_write(X.UC_X86_REG_CS, base)
    state.update(done=None, force=force)
    draws = o.w.draws
    mu.emu_start(base * 16 + offset, 0x110000, count=5_000_000)
    assert state['done'] is not None, f'{segment:04X}:{offset:04X} did not return'
    ax = state['done']
    g.put(seed, kept)
    mu.context_restore(context)
    return ax, o.w.draws - draws


state = {'done': None, 'force': None}


def hooks(o):
    g = o.w.g

    def stop(g_):
        state['done'] = g.reg('ax')
        g.mu.emu_stop()

    def drawn(g_):
        if state['force'] is not None:
            from unicorn import x86_const as X
            g.mu.reg_write(X.UC_X86_REG_AX, state['force'])
    for address, fn in (('01EF:1040', stop), ('06E8:3AA0', stop), ('06E8:2BC4', drawn)):
        g.code_hook(address, fn)


def measure(o, pid):
    g = o.w.g
    state.update(done=None, force=None)
    hooks(o)
    manager = g.mem(g.far(0xD7D2) + 4, 1)[0]
    conditions = g.far(0xD7D2) + 0x83 + 0x25 * manager
    kept = g.mem(conditions + 0x23, 2)
    ss = g.reg('ss')
    frame = (g.reg('sp') - 0x800) & 0xFFFF
    g.put(ss * 16 + ((frame + 6) & 0xFFFF), pid.to_bytes(2, 'little'))
    test = {}
    for name, pair in (('domestic', b'\1\0'), ('foreign', b'\0\1')):
        g.put(conditions + 0x23, pair)
        ax, draws = call(o, 0x01EF, 0x1043, [frame], 0x1040)
        test[name] = {'passes': ax & 0xFF, 'draws': draws}
    g.put(conditions + 0x23, kept)
    countries = g.far(0xD7B6)
    buyers = []
    for club in range(1, 177):
        ax, draws = call(o, 0x06E8, 0x2BA1, [pid], 0x3AA0, force=club)
        buyers.append([club, g.mem(countries + club - 1, 1)[0], ax, draws])
    record = g.mem(g.far(0xD7BA) + 8 * pid, 8)
    return {'youth_byte': g.mem(g.far(0xD7AE) + pid, 1)[0], 'youth_club': record[0], 'youth_club_country': g.mem(countries + record[0] - 1, 1)[0],
            'league_country': g.rd(0xDCD8, 1), 'scout_test': test, 'buyers_club_country_ax_draws': buyers, 'seed_word': g.mem(g.far(0xDE84), 2).hex()}


def main():
    flow, (start, keys), _ = T674.SCENARIOS['same-session']
    o, save_sha = T674.start_machine(start)
    g = o.w.g
    before = o.image()
    listed = T673.own_list(g, T673.manager(g)['manager'])
    todo = list(keys)
    T674.keys_at_waits(g, todo, lambda: True)
    T674.give(g, todo.pop(0))
    assert g.run(max_steps=600_000_000)
    assert not todo and 'PLAY NEXT GAME' in g.screen().text()
    pid = [w for w, v in zip(T673.own_list(g, T673.manager(g)['manager']), listed) if w and w != v][0]
    record = {'schema': 'onenil-arch/t696-youth/1', 'start': start, 'save_sha256': save_sha, 'start_image_sha256': sha(before), 'menu_image_sha256': sha(o.image()),
              'youth': pid, 'session': measure(o, pid)}
    assert sha(o.image()) == record['menu_image_sha256'], 'the calls changed the game'
    again = T674.reloaded(o)
    record['reload'] = measure(again, pid)
    with open(HERE / 'youth-r0001.json', 'x') as handle:
        handle.write(json.dumps(record, separators=(',', ':')) + '\n')
    print('done')


if __name__ == '__main__':
    main()
