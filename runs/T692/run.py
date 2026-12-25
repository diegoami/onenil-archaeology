#!/usr/bin/env python3
"""T692 (F687): two whole-season careers of the original as references: T619's career carried on to week 10 of season three, and a new game at a club of the second
division (T323's set C) through one season and its end. Watch match off, O13's delay rule, `first-eligible-remaining-v2`, the loop's usual answers, as T619.

    python3 runs/T692/run.py                     both careers side by side, restarted when one dies, records committed and pushed every few minutes
    python3 runs/T692/run.py --career a|b        one career, in the foreground (the caller holds `.cache/capture.lock`)

One record a week, append-only: `runs/T692/<career>/step-NNN.json` (a step is one `Oracle.week()`; a stopped step is `step-NNN.stop-K.json`). The private image after each
step is kept under `.cache/oracle/T692/<career>/` and copied to the owner's Drive (`oracle/T692/<career>/`), from which a new container resumes. The supervisor holds the
capture lock (rule 18) for both careers. Needs the private cache."""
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
OUT = ROOT / '.cache/oracle/T692'
DRIVE = 'onenildrive:'
POLICY = 'first-eligible-remaining-v2'
WEEK, SEASON = 144042, 144043                    # R32 +0 the week byte, +1 the season counter (F248, F471)
TRAILER = 'Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01DzM9LQF5qA8oMhRWPuT6j5'
# where each career starts, and the season counter's rise after which the week named ends it
CAREERS = {'a': {'from': 'T619 week 36 (the image on the Drive)', 'drive': 'T619-week-36-c69d5448.1-0', 'record': ('runs/T619/weeks/week-36-r0001.json', ('entry', 'image_sha256')),
                 'rollovers': 2, 'until_week': 10, 'delays': 'ended at once'},
           'b': {'from': 'T323 set C, the new game at week 0', 'drive': 'oracle/T323/C/week-00-00.1-0', 'record': ('runs/T323/newgame-r0001.jsonl', ('week0', 'image_sha256')),
                 'rollovers': 1, 'until_week': 1, 'delays': 'ended at once'}}
# a2 (2026-12-24, after onenil's comparison): career a again from the end of its step 70. Its step 71 ended with the job question (`01EF:3A21`) still on row 25 over the main
# menu; the loop took that for the main menu, so the week was unfinished and steps 71 on of `a/` are not a career. Only a2 is played now.
CAREERS['a2'] = {**CAREERS['a'], 'again': ('a', 70)}
RUN = ('a2',)
MOST_STEPS = 200
# the loop's answers that are not the two ordinary keys are kept with a tag of this task saying which question it was
TAGS = (('PLAYER CONTRACT', 'contract'), ('TRIAL PERIOD IS NOW', 'trial-over'), ('(y/n)', 'yes-or-no'), ('press esc', 'press-esc'), ('PENALTY SHOOT OUT', 'kick-order'),
        ('PLAY GAME', 'team-screen'), ('GAME NAME', 'main-menu'), ('commentary', 'watched'))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def start_digest(career):
    path, keys = CAREERS[career]['record']
    text = (ROOT / path).read_text()
    if path.endswith('.jsonl'):
        doc = next(d for d in map(json.loads, text.splitlines()) if d['declared']['id'] == 'C')
    else:
        doc = json.loads(text)
    return doc[keys[0]][keys[1]]


def rclone(*args):
    for wait in (10, 60, 0):
        if subprocess.run(['rclone', *args], cwd=ROOT).returncode == 0:
            return True
        time.sleep(wait)
    return False


def fetch(remote, path, digest):
    """the private image at `path`, copied from the Drive when it is not here or is not the one named"""
    if not (path.exists() and sha(path.read_bytes()) == digest):
        path.parent.mkdir(parents=True, exist_ok=True)
        if not rclone('copyto', DRIVE + remote, str(path)) or sha(path.read_bytes()) != digest:
            sys.exit(f'{remote}: not the image {digest[:8]}')
    return path.read_bytes()


def steps(career):
    return sorted((HERE / career).glob('step-???.json'))


def reference(career, step, record):
    """T619's own record of the same week or call, where this career covers it again: does the image agree?"""
    if career not in ('a', 'a2'):
        return None
    n = 36 + step
    if n <= 56:
        entry = json.loads((ROOT / f'runs/T619/weeks/week-{n}-r0001.json').read_text())['entry']
        return {'t619_image_sha256': entry['image_sha256'], 't619_draws': entry['oracle_draws'],
                'equal': (entry['image_sha256'], entry['oracle_draws']) == (record['image_sha256'], record['draws'])}
    else:
        files = sorted((ROOT / 'runs/T619/season').glob(f'call-{n - 56:02d}-r????.json'))
        if not files:
            return None
        call = json.loads(files[-1].read_text())
    return {'t619_image_sha256': call['image_sha256'], 't619_draws': call['draws'],
            'equal': (call['image_sha256'], call['draws']) == (record['image_sha256'], record['draws'])}


def done(career, doc):
    return bool(doc) and doc['seasons_ended'] >= CAREERS[career]['rollovers'] and CAREERS[career]['until_week'] <= doc['week_after'] < 40


def tag_of(text):
    low = text.lower()
    return next((tag for key, tag in TAGS if key.lower() in low), 'other')


def career_run(career):
    import oracle
    import configuration as cfg
    folder, private = HERE / career, OUT / career
    folder.mkdir(exist_ok=True)
    private.mkdir(parents=True, exist_ok=True)
    have = steps(career)
    again = CAREERS[career].get('again')
    if again and not have:
        have = [HERE / again[0] / f'step-{again[1]:03d}.json']
    last = json.loads(have[-1].read_text()) if have else None
    if done(career, last):
        return
    if last:
        name, of = f'step-{last["step"]:03d}.1-0', last['career']
        raw = fetch(f'oracle/T692/{of}/{name}', OUT / of / name, last['image_sha256'])
    else:
        raw = fetch(CAREERS[career]['drive'], private / 'start.1-0', start_digest(career))
    o = oracle.Oracle(raw, team_policy=POLICY)
    g = o.w.g
    # the screen under each answer, for its tag: read only
    texts, press = {}, g.press
    def pressed(*keys):
        texts[o.w.screen_i - 1] = g.screen().text()
        return press(*keys)
    g.press = pressed
    # agreed with the main session on 2026-12-24, after week 37: career a ends every timed delay at once (`n` of `24BC:19A6` := 0 on the stack, as T682; no key, no
    # byte of the game's data). The proof is T619's own rows: every week to 56 must have its draws and image, or the career stops. Career b does the same from step 23
    # (week 23, its first very slow week), after career a's week 41 came out equal to T619's.
    if CAREERS[career]['delays'] == 'ended at once':
        g.code_hook('24BC:19A6', lambda g: g.put(g.reg('ss') * 16 + ((g.reg('sp') + 4) & 0xFFFF), b'\0\0'))
    setting = cfg.set_watch(o, 0)
    step = last['step'] if last else 0
    ended = last['seasons_ended'] if last else 0
    loaded = step + 1                               # the first step played on the image just loaded
    while step < MOST_STEPS:
        step += 1
        before, season, started, mark = o.image()[WEEK], o.image()[SEASON], time.time(), len(o.w.events)
        texts.clear()
        asked = []
        try:
            image, info = o.week()
            # a question on the screen is never "the main menu after the week": answer it as everywhere and go on to the menu itself
            asked = []
            while '(y/n)' in g.screen().text().lower():
                if len(asked) == 5:
                    raise RuntimeError('a question still stands after five answers')
                asked.append([sum(e['kind'] == 'draw' for e in o.w.events[mark:]), g.screen().digest()[:12], 'n'])
                g.press('n')
                o.w.finished = False
                o.w.play(max_screens=o.w.screen_i + 40)
                image = o.image()
                info = {**info, 'image_sha256': sha(image)}
            stopped = None
        except Exception as error:  # noqa: BLE001 - an unknown screen is a find: it is recorded, never answered
            image, info = o.image(), None
            stopped = {'type': type(error).__name__, 'message': str(error)[:300], 'screen_digest': g.screen().digest()}
        events = o.w.events[mark:]
        screens = [e for e in events if e['kind'] == 'screen']
        answers = [[e['i'], e['draws'] - (screens[0]['draws'] if screens else 0), e['digest'][:12], e.get('action'), tag_of(texts.get(e['i'], ''))]
                   for e in screens if e.get('action') not in ('space',) and tag_of(texts.get(e['i'], '')) != 'main-menu']
        after = image[SEASON]
        record = {'career': career, 'step': step, 'week_before': before, 'week_after': image[WEEK], 'season_before': season, 'season_after': after,
                  'seasons_ended': ended + (after != season), 'start_image_sha256': sha(raw), 'image_sha256': sha(image),
                  'draws': sum(e['kind'] == 'draw' for e in events), 'delay_stops': sum(e['kind'] == 'delay' for e in events),
                  'key_waits': len(screens), 'answers': answers, 'questions_over_the_main_menu': asked, 'team_selections': info['team_selections'] if info else [],
                  'result': info['result'] if info else None, 'stopped': stopped, 'setting': setting['want'], 'policy': POLICY, 'delays': CAREERS[career]['delays'],
                  'code_commit': subprocess.check_output(['git', 'log', '-1', '--format=%H', '--', 'runtime/emul'], cwd=ROOT, text=True).strip(),
                  'seconds': round(time.time() - started)}
        if stopped:
            n = len(list(folder.glob(f'step-{step:03d}.stop-*.json'))) + 1
            (private / f'step-{step:03d}.stop-{n}.txt').write_text(g.screen().text())
            (private / f'step-{step:03d}.stop-{n}.1-0').write_bytes(image)
            rclone('copy', str(private), f'{DRIVE}oracle/T692/{career}', '--include', f'step-{step:03d}.stop-{n}.*')
            with open(folder / f'step-{step:03d}.stop-{n}.json', 'x') as out:
                out.write(json.dumps(record, separators=(',', ':')) + '\n')
            sys.exit(3)
        record['reference'] = reference(career, step, record)
        name = f'step-{step:03d}.1-0'
        (private / name).write_bytes(image)
        if not rclone('copyto', str(private / name), f'{DRIVE}oracle/T692/{career}/{name}'):
            sys.exit(f'{name}: not copied to the Drive')
        with open(folder / f'step-{step:03d}.json', 'x') as out:
            out.write(json.dumps(record, separators=(',', ':')) + '\n')
        with open(private / 'progress.log', 'a') as log:
            log.write(f'step {step}: week {before}->{image[WEEK]} season {after} draws {record["draws"]} {record["seconds"]} s '
                      f'{"" if not record["reference"] else "equal" if record["reference"]["equal"] else "DIFFERS"}\n')
        if record['reference'] and not record['reference']['equal']:
            sys.exit(4)                              # not T619's week: stop and look
        if done(career, record):
            return
        if not record['draws'] and image[WEEK] == before:
            # a call that did nothing: seen at career a's step 72, where the running process answered the main menu and saw it again unchanged, while the same image
            # loaded anew plays the week. Load the image anew; if the first call after a load does nothing too, stop.
            sys.exit(3 if step == loaded else 5)
        raw, ended = image, record['seasons_ended']


def publish():
    paths = [f'runs/T692/{c}' for c in CAREERS if (HERE / c).exists()]
    if not paths:
        return
    subprocess.run(['git', 'add', *paths], cwd=ROOT, check=True)
    if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=ROOT).returncode:
        subprocess.run(['git', 'commit', '-qm', f'T692: records of weeks played\n\n{TRAILER}'], cwd=ROOT, check=True)
    subprocess.run(['git', 'push', '-q'], cwd=ROOT)


def supervise():
    OUT.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    start = lambda c: subprocess.Popen([sys.executable, __file__, '--career', c], cwd=ROOT, stdout=open(OUT / f'{c}.out', 'a'), stderr=subprocess.STDOUT)
    running, failures, state = {c: start(c) for c in RUN}, {c: 0 for c in RUN}, {}
    published = time.time()
    while running:
        time.sleep(20)
        for c, process in list(running.items()):
            code = process.poll()
            if code is None:
                continue
            del running[c]
            state[c] = code
            if code == 5:                            # a call that did nothing: a new process loads the image
                running[c] = start(c)
            elif code not in (0, 3, 4):              # died without a record of why: play again from the last image, a few times
                failures[c] += 1
                if failures[c] <= 3:
                    running[c] = start(c)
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
    a = ap.parse_args()
    career_run(a.career) if a.career else supervise()
