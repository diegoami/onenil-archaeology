#!/usr/bin/env python3
"""T703 (F696): a manager who accepts the job. Two careers from T692's images, the first job question answered `y`, everything else as T692 (Watch match off, the team
policy v2, timed delays ended at once, later questions `n`).

    python3 runs/T703/run.py --career c1|c2|c1b    one career, records not committed
    python3 runs/T703/run.py                   now c1b alone, with commits and pushes (`--supervise` names others)

c1: from T692 career a's step 70 (season two, week 48; the offer of Sheffield Utd at the end of that call) to week 10 of season three. c2: from step 23 (T619's call 3):
the offer of Derby County in the next call, then ten calls more. One record a call, `runs/T703/<career>/step-NNN.json`, append-only, numbered as T692's steps; images under
`.cache/oracle/T703/` and on the owner's Drive (`oracle/T703/`), from which the command goes on. Needs the private cache."""
import argparse
import fcntl
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
import guest  # noqa: E402
OUT = ROOT / '.cache/oracle/T703'
DRIVE = 'onenildrive:'
POLICY = 'first-eligible-remaining-v2'
WEEK, SEASON = 144042, 144043
TRAILER = 'Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01DzM9LQF5qA8oMhRWPuT6j5'
CAREERS = {'c1': {'step': 70, 'start': 'acb69695601f26680f0a1b7490b1ea0e5e4e66142500065dbde9245fe4f71531', 'rollovers': 1, 'until_week': 10},
           # c1's way on after the stop at step 77 (PLAY GAME: too many centre backs): the same career from step 76, one key of this
           # run, not of the policy, in step 77 only (see `scripted`); any other refusal stops the run
           'c1b': {'step': 76, 'start': 'e58dee603f6f27f41f902939662281a06363e034d17207b43654244db2851173', 'from': 'c1', 'rollovers': 1,
                   'until_week': 10, 'scripted': {'step': 77, 'place': 3, 'player': 2292, 'position': [2, 3]}},
           'c2': {'step': 23, 'start': '4ccdda3915030a3f11173c3fad41b81882e87eae8408f0cf74452402c721d19d', 'rollovers': 0, 'until_step': 34}}
JOIN = 'Do you want to join'


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


def rclone(*args):
    for wait in (10, 60, 0):
        if subprocess.run(['rclone', *args], cwd=ROOT).returncode == 0:
            return True
        time.sleep(wait)
    return False


def fetch(remote, path, digest):
    if not (path.exists() and sha(path.read_bytes()) == digest):
        path.parent.mkdir(parents=True, exist_ok=True)
        if not rclone('copyto', DRIVE + remote, str(path)) or sha(path.read_bytes()) != digest:
            sys.exit(f'{remote}: not the image {digest[:8]}')
    return path.read_bytes()


def done(career, doc):
    want = CAREERS[career]
    if not doc:
        return False
    if 'until_step' in want:
        return doc['step'] >= want['until_step']
    return doc['seasons_ended'] >= want['rollovers'] and want['until_week'] <= doc['week_after'] < 40


def career_run(career):
    import oracle
    import configuration as cfg
    want, folder, private = CAREERS[career], HERE / career, OUT / career
    folder.mkdir(exist_ok=True)
    private.mkdir(parents=True, exist_ok=True)
    have = sorted(folder.glob('step-???.json'))
    last = json.loads(have[-1].read_text()) if have else None
    if done(career, last):
        return
    if last:
        name = f'step-{last["step"]:03d}.1-0'
        raw = fetch(f'oracle/T703/{career}/{name}', private / name, last['image_sha256'])
    elif 'from' in want:
        name = f'step-{want["step"]:03d}.1-0'
        raw = fetch(f'oracle/T703/{want["from"]}/{name}', OUT / want['from'] / name, want['start'])
    else:
        raw = fetch(f'oracle/T692/a/step-{want["step"]:03d}.1-0', ROOT / f'.cache/oracle/T692/a/step-{want["step"]:03d}.1-0', want['start'])
    o = oracle.Oracle(raw, team_policy=POLICY)
    g = o.w.g
    g.code_hook('24BC:19A6', lambda g: g.put(g.reg('ss') * 16 + ((g.reg('sp') + 4) & 0xFFFF), b'\0\0'))
    accepted = [bool(last) or 'from' in want]     # the one `y` belongs to the career's first call
    now = {'mark': 0, 'joined': []}

    def key_wait(g):
        if accepted[0] or g.scancodes or g.image_address(g.stack_word(2), g.stack_word(0)) != guest.READKEY_LOOP:
            return
        text = g.screen().text()
        if JOIN in text:
            accepted[0] = True
            now['joined'].append([sum(e['kind'] == 'draw' for e in o.w.events[now['mark']:]), g.screen().digest()[:12], 'y'])
            g.press('y')
    g.code_hook(guest.KEYPRESSED, key_wait)
    texts, press = {}, g.press

    def pressed(*keys):
        texts[o.w.screen_i - 1] = g.screen().text()
        return press(*keys)
    g.press = pressed
    cfg.set_watch(o, 0)
    refused = []                                  # the lines of PLAY GAME's check other than the policy's two, this call
    scripted = []
    play = o.w.play

    def checked_play(max_screens, on_boundary=None):
        def boundary(week):
            on_boundary(week)
            line = next((t.strip() for t in g.screen().text().splitlines() if 'has too many ' in t or 'has no goalkeeper' in t), None)
            if line is None or not g.scancodes:
                return
            refused.append(line.split(' has ', 1)[1])
            plan = want.get('scripted')
            if plan and step == plan['step'] and not scripted and 'too many centre backs' in line:
                scripted.append(scripted_keys(o, plan))
            else:
                raise RuntimeError(f'refused: {refused[-1]}')
        return play(max_screens=max_screens, on_boundary=boundary if on_boundary else None)
    o.w.play = checked_play
    step = last['step'] if last else want['step']
    ended = last['seasons_ended'] if last else 0
    while step < want['step'] + 120:
        step += 1
        before, season, started, mark = o.image()[WEEK], o.image()[SEASON], time.time(), len(o.w.events)
        texts.clear()
        now.update(mark=mark, joined=[])
        asked = []
        refused.clear()
        scripted.clear()
        try:
            image, info = o.week()
            while '(y/n)' in g.screen().text().lower():          # a question left over the main menu (T702)
                if len(asked) == 5:
                    raise RuntimeError('a question still stands after five answers')
                asked.append([sum(e['kind'] == 'draw' for e in o.w.events[mark:]), g.screen().digest()[:12], 'n'])
                g.press('n')
                o.w.finished = False
                o.w.play(max_screens=o.w.screen_i + 40)
                image = o.image()
                info = {**info, 'image_sha256': sha(image)}
            stopped = None
        except Exception as error:  # noqa: BLE001 - an unknown screen is a find: recorded, never answered
            image, info = o.image(), None
            stopped = {'type': type(error).__name__, 'message': str(error)[:300], 'screen_digest': g.screen().digest()}
        events = o.w.events[mark:]
        screens = [e for e in events if e['kind'] == 'screen']
        answers = [[e['i'], e['draws'] - (screens[0]['draws'] if screens else 0), e['digest'][:12], e.get('action'), '(y/n)' in texts.get(e['i'], '').lower()]
                   for e in screens if e.get('action') not in ('space', None) and e.get('action') != 'main menu after the week: stop']
        record = {'career': career, 'step': step, 'week_before': before, 'week_after': image[WEEK], 'season_before': season, 'season_after': image[SEASON],
                  'seasons_ended': ended + (image[SEASON] != season), 'manager_club_byte': image_club(image), 'start_image_sha256': sha(raw),
                  'image_sha256': sha(image), 'draws': sum(e['kind'] == 'draw' for e in events), 'delays': 'ended at once', 'key_waits': len(screens), 'answers': answers,
                  'job_accepted': now['joined'], 'questions_over_the_main_menu': asked, 'team_selections': info['team_selections'] if info else [],
                  'result': info['result'] if info else None, 'stopped': stopped, 'policy': POLICY, 'seconds': round(time.time() - started),
                  'refusals': list(refused), 'scripted': scripted[0] if scripted else None,
                  'code_commit': subprocess.check_output(['git', 'log', '-1', '--format=%H', '--', 'runtime/emul'], cwd=ROOT, text=True).strip()}
        if stopped:
            n = len(list(folder.glob(f'step-{step:03d}.stop-*.json'))) + 1
            (private / f'step-{step:03d}.stop-{n}.txt').write_text(g.screen().text())
            (private / f'step-{step:03d}.stop-{n}.1-0').write_bytes(image)
            rclone('copy', str(private), f'{DRIVE}oracle/T703/{career}', '--include', f'step-{step:03d}.stop-{n}.*')
            with open(folder / f'step-{step:03d}.stop-{n}.json', 'x') as out:
                out.write(json.dumps(record, separators=(',', ':')) + '\n')
            sys.exit(3)
        name = f'step-{step:03d}.1-0'
        (private / name).write_bytes(image)
        if not rclone('copyto', str(private / name), f'{DRIVE}oracle/T703/{career}/{name}'):
            sys.exit(f'{name}: not copied to the Drive')
        with open(folder / f'step-{step:03d}.json', 'x') as out:
            out.write(json.dumps(record, separators=(',', ':')) + '\n')
        with open(private / 'progress.log', 'a') as log:
            log.write(f'step {step}: week {before}->{image[WEEK]} season {image[SEASON]} draws {record["draws"]} {record["seconds"]} s\n')
        if done(career, record):
            return
        if not record['draws'] and image[WEEK] == before:
            sys.exit(3)                              # a call that does nothing is never a week
        raw, ended = image, record['seasons_ended']


def scripted_keys(o, plan):
    """One `r` on the squad page, on the player named by the plan; nobody is exchanged. Called with the refusal on the screen and
    the loop's Return for it queued; leaves the preparation screen, where the loop presses Return on PLAY GAME."""
    import team_selection as ts
    g = o.w.g
    keys = ['Return (the loop\'s, for the line)']
    club = g.rd(0xDCBA + g.mem(g.far(0xD7D2) + 4, 1)[0] - 1, 1)

    def run():
        if not g.run(max_steps=400_000_000):
            raise RuntimeError('no key wait during the scripted keys')
        return g.screen().text()

    def press(key):
        g.press(key)
        keys.append(key)
        return run()

    def squad():
        ids = ts.roster(g, club)
        return [[i, g.mem(g.far(0xD7BA) + 8 * i + 6, 1)[0]] for i in ids]
    text = run()
    if 'PLAY GAME' not in text or 'has too many ' in text:
        raise RuntimeError('the line did not give the preparation screen')
    if 'FIRST TEAM' not in (text := press('space')) or 'SUBS' not in text:
        raise RuntimeError('space did not open the squad page')
    before = squad()
    while ts.selected(g) != plan['place']:
        press('Down' if ts.selected(g) < plan['place'] else 'Up')
    under = before[plan['place'] - 1]
    if under != [plan['player'], plan['position'][0]] or squad() != before:
        raise RuntimeError(f'the bar is not on {plan["player"]}: place {ts.selected(g)} holds {under}')
    bar = [ts.selected(g), *under]
    press('r')
    after = squad()
    selected_after = ts.selected(g)
    now = next(p for i, p in after if i == plan['player'])
    if now != plan['position'][1] or sorted(i for i, _ in after) != sorted(i for i, _ in before):
        raise RuntimeError(f'`r` gave position {now}')
    if 'PLAY GAME' not in press('Escape'):
        raise RuntimeError('Escape did not return to the preparation screen')
    keys.append('Return (the loop\'s, on PLAY GAME)')
    return {'why': 'PLAY GAME refused the eleven the policy gave; main decided one declared position key for this week only', 'keys': keys,
            'bar_at_r': bar, 'squad_before': before, 'squad_after': after, 'selected_after': selected_after}


def image_club(image):
    """The saved byte DS:DCBA, the club of the human manager (0: none)."""
    import save
    at = 0
    for dest, size in save.BLOCKS:
        if dest.strip('[]').endswith('DCBA'):
            return image[at]
        at += size
    return None


def publish():
    paths = [f'runs/T703/{c}' for c in CAREERS if (HERE / c).exists()]
    if not paths:
        return
    subprocess.run(['git', 'add', *paths], cwd=ROOT, check=True)
    if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=ROOT).returncode:
        subprocess.run(['git', 'commit', '-qm', f'T703: records of weeks played\n\n{TRAILER}'], cwd=ROOT, check=True)
    subprocess.run(['git', 'push', '-q'], cwd=ROOT)


def supervise(careers):
    OUT.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print('the capture lock is held by another run of this session: running beside it', flush=True)
    running = {c: subprocess.Popen([sys.executable, __file__, '--career', c], cwd=ROOT, stdout=open(OUT / f'{c}.out', 'a'), stderr=subprocess.STDOUT) for c in careers}
    published, state = time.time(), {}
    while running:
        time.sleep(15)
        for c, process in list(running.items()):
            if process.poll() is not None:
                state[c] = process.returncode
                del running[c]
                (OUT / 'state.json').write_text(json.dumps(state))
                publish()
        if time.time() - published > 600:
            publish()
            published = time.time()
    publish()
    print('ended', state)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--career', choices=list(CAREERS))
    ap.add_argument('--supervise', dest='alongside', nargs='+', choices=list(CAREERS), default=['c1b'], help='the careers to run and publish')
    a = ap.parse_args()
    career_run(a.career) if a.career else supervise(a.alongside)
