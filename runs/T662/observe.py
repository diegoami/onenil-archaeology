#!/usr/bin/env python3
"""T662 (F657): the cases F652 names as not run (needs the private cache; takes the capture lock).

    python3 runs/T662/observe.py --menu SCRATCH STEM VISIT ...   visits at the main menu (the runner of T657)
    python3 runs/T662/observe.py --mark SCRATCH                  the panel's Mark row in a watched match (T652's forks)

Both write STEM-rNNNN.json / mark-rNNNN.json, append-only. A visit named `debt-...` starts from a copy of the shipped
save with one declared change: the manager's funds (the finance record's word R+0x52) from 452,000 to -10,000,000."""
import fcntl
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


T657 = module('t662_t657', 'runs/T657/observe.py')
ESC, RETURN, RIGHT, UP, DOWN, SPACE = T657.ESC, T657.RETURN, T657.RIGHT, T657.UP, T657.DOWN, T657.SPACE
F, N, S, T, U, Y, NO = T657.F, T657.N, T657.S, T657.T, T657.U, T657.Y, T657.NO
HOME = 9
at, staff = T657.at, T657.staff

FUNDS = {'table': 'finance', 'row': 0, 'offset': 0x52, 'from': 452000, 'to': -10000000}

# a round of the contract screen with the offer as it stands: from the length field, four Returns to `OFFER CONTRACT`,
# Return, and a key at the answer
ROUND = [RETURN] * 5 + [SPACE]
# the length stepped three times (from 1 year: 2, F666) and the wage down 30 steps, then the offer
LOW = [N, UP, UP, UP, RETURN] + [DOWN] * 30 + [RETURN] * 4 + [SPACE]


def role(rights):
    """The staff screen, `rights` roles on from the assistants (1 the physios, 2 the scouts)."""
    return staff(0) + [RIGHT] * rights


def people(rights, name):
    lead = role(rights) + [DOWN] * 37
    return {f'{name}-look': (role(rights) + [ESC], 'none'),
            f'{name}-sack': (lead + [RETURN, Y, ESC], f'{name}-look'),
            f'{name}-sack-then-hire': (lead + [RETURN, Y, DOWN, RETURN, Y, ESC], f'{name}-sack'),
            f'{name}-hire-from-club': (lead + [DOWN, RETURN, Y, ESC], f'{name}-look')}


VISITS = {
    'none': ([], None),
    'squad-look': ([SPACE, ESC], 'none'),
    # 1. the refusals, with the declared debt
    'debt-none': ([], None),
    'debt-look': ([SPACE, ESC], 'debt-none'),
    'debt-list-15': (at(15) + [S, Y, RETURN, ESC], 'debt-look'),
    'debt-release-15': (at(15) + [F, Y, Y, SPACE, ESC], 'debt-look'),
    'debt-unlist-10': (at(10) + [U, SPACE, ESC], 'debt-look'),
    'debt-contract-look': (at(15) + [N, ESC, ESC], 'debt-look'),
    'debt-contract-15': (at(15) + [N] + ROUND + [ESC, ESC], 'debt-contract-look'),
    'debt-staff-look': (staff(0) + [ESC], 'debt-none'),
    'debt-hire-from-club': (staff(38) + [RETURN, Y, ESC], 'debt-staff-look'),
    # 2. changed terms
    'contract-look': (at(15) + [N, ESC, ESC], 'squad-look'),
    'contract-more': (at(15) + [N, RETURN] + [UP] * 10 + [RETURN, RETURN] + [HOME] * 5 + [RETURN, RETURN, SPACE, ESC,
                                                                                          ESC], 'contract-look'),
    'contract-low-once': (at(15) + LOW + [ESC, ESC], 'contract-look'),
    'contract-low-ends': (at(15) + LOW + ROUND + ROUND + [RETURN, ESC], 'contract-look'),
    'contract-no-internationals': (at(15) + [N, RETURN, RETURN, UP, RETURN, RETURN, RETURN, SPACE, ESC, ESC],
                                   'contract-look'),
    # 3. the physios and the scouts
    **people(1, 'physio'),
    **people(2, 'scout'),
    # 5. a player's own rows 2 ... 4; four Downs from row 1 (where the fifth row, Mark, would be)
    'own-look': (at(15) + [T, ESC, ESC], 'squad-look'),
    **{f'own-row{n}': (at(15) + [T] + [DOWN] * (n - 1) + [RETURN, ESC, ESC], 'own-look') for n in (2, 3, 4)},
    'own-four-downs': (at(15) + [T] + [DOWN] * 4 + [RETURN, ESC, ESC], 'own-look'),
}


def image(name):
    raw = T657.shipped()
    if not name.startswith('debt-'):
        return raw
    at_byte = 0
    for destination, size in T657.save.BLOCKS:
        if destination == '[DS:DCC4]':
            break
        at_byte += size
    at_byte += 94 * FUNDS['row'] + FUNDS['offset']
    assert int.from_bytes(raw[at_byte:at_byte + 4], 'little', signed=True) == FUNDS['from']
    return raw[:at_byte] + FUNDS['to'].to_bytes(4, 'little', signed=True) + raw[at_byte + 4:]


T657.VISITS, T657.image = VISITS, image

# what a waiting screen says, as tags of this task (no text of the original is recorded): (tag, words looked for)
SAYS = (('chairman', "chairman won't"), ('rejected', 'REJECTED'), ('money', 'not enough money'),
        ('internationals', 'internationals :'), ('disagreement', 'DISAGREEMENT'), ('agreement', 'IN AGREEMENT'),
        ('accepted', 'CONTRACT ACCEPTED'), ('listed', 'on the transfer market'), ('not-interested', 'not interested'),
        ('agrees', 'agrees to join'), ('sack-question', 'Sack '), ('cost-question', 'It will cost you'))


def tagged(name, out):
    """One visit by T657's runner, with the tags of each screen a key was given at."""
    import savestate
    said, plain = {}, savestate.Screen.digest

    def digest(screen):
        found, text = plain(screen), screen.text()
        said[found] = [tag for tag, words in SAYS if words in text]
        return found

    savestate.Screen.digest = digest
    T657.run(name, out)
    visit = json.loads((out / f'{name}.json').read_text())
    visit['said'] = [[at_key, said[key[2]]] for at_key, key in enumerate(visit['keys']) if said[key[2]]]
    (out / f'{name}.json').write_text(json.dumps(visit))


def menu(scratch, stem, names):
    out = Path(scratch)
    out.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    running = []
    for name in names:
        while len(running) >= 4:
            running.remove(os.wait()[0])
        pid = os.fork()
        if pid == 0:
            tagged(name, out)
            sys.stdout.flush()
            os._exit(0)
        running.append(pid)
    while running:
        running.remove(os.wait()[0])
    record = {'schema': 'onenil-arch/t662-visits/1', 'image': 'the shipped SAVE1.1-0, or a declared copy of it',
              'image_sha256': T657.sha(T657.shipped()), 'policy': T657.POLICY, 'visits': {}}
    for name in names:
        visit = json.loads((out / f'{name}.json').read_text()) if (out / f'{name}.json').exists() else {'failed': True}
        control = VISITS[name][1]
        if control:
            visit['control'] = control
        for label, suffix in (('against_control_after_visit', 'after'), ('against_control_after_week', 'week')):
            mine, other = out / f'{name}.{suffix}', out / f'{control}.{suffix}'
            if control and mine.exists() and other.exists():
                found = T657.differing(other.read_bytes(), mine.read_bytes())
                if suffix == 'week':
                    tables = {}
                    for table, *_ in found:
                        tables[table] = tables.get(table, 0) + 1
                    found = tables
                visit[label] = found
        visit['declared_keys'] = VISITS[name][0]
        if name.startswith('debt-'):
            visit['image_change'] = dict(FUNDS, save_sha256=T657.sha(image(name)))
        record['visits'][name] = visit
    write(stem, record)


def write(stem, data):
    n = 1
    while (HERE / f'{stem}-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'{stem}-r{n:04d}.json', 'x') as handle:
        json.dump(data, handle, separators=(',', ':'))
        handle.write('\n')


def mark(scratch):
    """T652's forks from its two states in league8's watched match: no key; the panel of the player in place 2 opened
    and left; Mark taken once and twice (four Downs, then Return)."""
    T652 = module('t662_t652', 'runs/T652/observe.py')
    lead = [SPACE, DOWN, T, DOWN, DOWN, DOWN, DOWN]
    table = {'none': {'polls': [], 'waits': []},
             'look': {'polls': [ESC], 'waits': lead + [ESC, ESC, RETURN]},
             'mark-once': {'polls': [ESC], 'waits': lead + [RETURN, ESC, ESC, RETURN]},
             'mark-twice': {'polls': [ESC], 'waits': lead + [RETURN, RETURN, ESC, ESC, RETURN]}}
    machine, proxy, guest = T652.T639.machine, type('Os', (), {})(), {}

    def remembered():
        o, digest = machine()
        guest['g'] = o.w.g
        return o, digest

    def leave(code):
        """A child is about to leave: note the bytes +0xA and +0xB of the shown club's first eleven."""
        directory, name = guest.get('note', (None, None))
        if directory:
            g = guest['g']
            record = g.far(0xD7C2) + 62 * (g.rd(0xD6E6, 1) - 1)
            found = [list(g.mem(g.far(0xD7BE) + 15 * g.word_at(record + 2 * k) + 0xA, 2)) for k in range(11)]
            (directory / f'{name}.own').write_text(json.dumps(found))
        os._exit(code)

    def fork():
        pid = os.fork()
        if pid == 0 and guest.get('directory'):
            guest['note'] = (guest['directory'], guest['names'].pop(0))
        elif guest.get('directory') and guest['names']:
            guest['names'].pop(0)
        return pid

    proxy.fork, proxy.wait, proxy.waitpid, proxy._exit = fork, os.wait, os.waitpid, leave
    T652.T639.machine, run_state = remembered, T652.run_state

    def noted(tick_at, player_at, human, script, directory, after):
        guest['directory'], guest['names'] = directory, list(script)
        T652.os = proxy
        run_state(tick_at, player_at, human, script, directory, after)

    T652.run_state = noted
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    data = T652.record(scratch, table, T652.STATES, T652.AFTER)
    data['schema'] = 'onenil-arch/t662-mark/1'
    for state, found in data['states'].items():
        for name, run in found['runs'].items():
            run['own_bytes_at_end'] = json.loads((Path(scratch) / state / f'{name}.own').read_text())
    write('mark', data)


if __name__ == '__main__':
    if sys.argv[1] == '--mark':
        mark(sys.argv[2])
    else:
        menu(sys.argv[2], sys.argv[3], sys.argv[4:])
