#!/usr/bin/env python3
"""T704 (F697): one season of the original from the shipped save, Watch match off, with a manager who acts: the actions of `script.json`, fixed before the run.

    python3 runs/T704/run.py [--weeks N] [--dry]     holds `.cache/capture.lock`; needs the private cache

One record a week, append-only: `runs/T704/weeks/week-NN.json`. The private image after each week is kept under `.cache/oracle/T704/` and copied to the owner's Drive; a
second start resumes from the last one (recorded as `loaded`). `--dry` writes under `.cache` only, pushes nothing and keeps each visit's screens private."""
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
OUT = ROOT / '.cache/oracle/T704'
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
DRIVE = 'onenildrive:oracle/T704/'
WEEK, SEASON = 144042, 144043
MAIN_ROW, CONFIG_ROW = 0x00E0, 0x0020
EXTRA_KEYS = {'s': 0x1F, 'h': 0x23, 'f': 0x21, 'u': 0x16, 't': 0x14, 'Home': 0x47, 'End': 0x4F}
TRAILER = 'Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01DzM9LLtrqMvuN2hht45k1W'
SCRIPT = json.loads((HERE / 'script.json').read_text())
SCRIPT_SHA = hashlib.sha256((HERE / 'script.json').read_bytes()).hexdigest()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def diff_count(a, b):
    return sum(x != y for x, y in zip(a, b)) + abs(len(a) - len(b))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--weeks', type=int, default=80)
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--lock-held', action='store_true')
    args = ap.parse_args()
    if not args.lock_held:                  # held by this session's other run (T705's parent) when two run side by side
        lock = open(ROOT / '.cache/capture.lock', 'w')
        fcntl.flock(lock, fcntl.LOCK_EX)
    import guest
    import oracle
    import configuration as cfg
    for name, code in EXTRA_KEYS.items():
        guest.SCAN.setdefault(name, code)
    private = OUT / ('dry' if args.dry else 'run')
    folder = private if args.dry else HERE / 'weeks'
    private.mkdir(parents=True, exist_ok=True)
    folder.mkdir(exist_ok=True)
    have = sorted(folder.glob('week-??.json'))
    if have:
        last = json.loads(have[-1].read_text())
        raw = (private / f'week-{last["step"]:02d}.1-0').read_bytes()
        assert sha(raw) == last['image_sha256']
    else:
        last, raw = None, SAVE.read_bytes()
    o = oracle.Oracle(raw, team_policy=SCRIPT['start']['team_policy'])
    g = o.w.g
    g.code_hook('24BC:19A6', lambda g: g.put(g.reg('ss') * 16 + ((g.reg('sp') + 4) & 0xFFFF), b'\0\0'))
    cfg.set_watch(o, SCRIPT['start']['watch_match'])
    start_sha = sha(o.image()) if not last else last['run_start_image_sha256']
    if not last:
        assert start_sha.startswith(SCRIPT['start']['image_sha256_prefix']), start_sha
    state = {'team': None, 'boxes': [], 'seen': [], 'bid_box': False}
    g.code_hook('06E8:3867', lambda g: state.update(bid_box=True))
    g.code_hook('06E8:386C', lambda g: state.update(bid_box=False))
    press = g.press

    def declared(*keys):
        screen = g.screen()
        text = screen.text()
        team = state['team']
        if team and not team['sent'] and 'PLAY GAME' in text:
            # the week loop knows only its own screens, so the team screen's visit is played here, a key a wait; the last key goes back to the loop
            while team['left']:
                key = team['left'].pop(0)
                team['screens'].append(g.screen().text())
                team['sent'].append([key, o.w.draws - o.draws_before, g.screen().digest()[:12]])
                press(key)
                if team['left'] and not g.run(max_steps=400_000_000):
                    raise RuntimeError(f'no key wait after {key}')
            return
        if state['bid_box'] and state['boxes']:
            box = state['boxes'].pop(0)
            box.update(done=True, draws_at=o.w.draws - o.draws_before, screen=screen.digest()[:12])
            state['seen'].append(box)
            box['private_text'] = text
            return press(*box['keys'])
        return press(*keys)

    g.press = declared

    def one(key, sent, texts):
        before = o.w.draws
        press(key)
        if not g.run(max_steps=400_000_000):
            raise RuntimeError(f'no key wait after {key}')
        sent.append([key, o.w.draws - before, g.screen().digest()[:12]])
        texts.append(g.screen().text())

    def main_menu():
        return 'PLAY NEXT GAME' in g.screen().text()

    def to_row(rows, address, row, sent, texts):
        for key in cfg.route(rows, g.rd(address, 1), row):
            one(key, sent, texts)

    def visit(action):
        before = o.image()
        sent, texts = [], []
        done = {'id': action['id'], 'screen': action['screen'], 'row_at_entry': g.rd(MAIN_ROW, 1)}
        if action['screen'] == 'config':
            to_row(cfg.MAIN_ROWS, MAIN_ROW, 17, sent, texts)
            one('Return', sent, texts)
            done['config_row_at_entry'] = g.rd(CONFIG_ROW, 1)
            to_row(cfg.CONFIG_ROWS, CONFIG_ROW, action['keys'][0], sent, texts)
            one('Return', sent, texts)
            to_row(cfg.CONFIG_ROWS, CONFIG_ROW, 6, sent, texts)
            one('Return', sent, texts)
        else:
            if 'row' in action:
                to_row(cfg.MAIN_ROWS, MAIN_ROW, action['row'], sent, texts)
            for key in action['keys']:
                one(key, sent, texts)
        escapes = 0
        while not main_menu() and escapes < 6:
            one('Escape', sent, texts)
            escapes += 1
        done.update(keys=sent, extra_escapes=escapes, on_main_menu=main_menu(), bytes_changed=diff_count(before, o.image()),
                    image_sha256=sha(o.image()))
        done['private_text'] = texts
        return done

    step = last['step'] if last else 0
    season0 = last['season_after'] if last else o.image()[SEASON]
    ended = last['seasons_ended'] if last else 0
    published = time.time()
    while step < min(args.weeks, 80) and not (ended and 1 <= o.image()[WEEK] < 40):
        step += 1
        started = time.time()
        week_before, season_before = o.image()[WEEK], o.image()[SEASON]
        before_actions = sha(o.image())
        taken = [visit(a) for a in SCRIPT['actions'] if a['week'] == step and a['screen'] in ('main', 'config')]
        team = [a for a in SCRIPT['actions'] if a['week'] == step and a['screen'] == 'team']
        state['team'] = {'id': team[0]['id'], 'left': list(team[0]['keys']), 'sent': [], 'screens': []} if team else None
        state['boxes'] = [{'id': a['id'], 'keys': list(a['keys'])} for a in SCRIPT['actions']
                          if a['screen'] == 'box' and a['week'] <= step <= a['until']
                          and not any(a['id'] in json.loads(p.read_text())['boxes_done'] for p in folder.glob('week-??.json'))]
        state['seen'] = []
        o.draws_before = o.w.draws
        mark = len(o.w.events)
        try:
            image, info = o.week()
        except Exception:
            (private / f'stop-{step:02d}.txt').write_text(json.dumps({'team': state['team'], 'screen': g.screen().text(), 'actions': taken}, indent=1))
            raise
        asked = []
        while '(y/n)' in g.screen().text().lower():
            assert len(asked) < 5, 'a question still stands'
            asked.append(g.screen().digest()[:12])
            press('n')
            o.w.finished = False
            o.w.play(max_screens=o.w.screen_i + 40)
            image = o.image()
        events = o.w.events[mark:]
        if state['team']:
            t = state['team']
            taken.append({'id': t['id'], 'screen': 'team', 'keys': t['sent'], 'keys_not_sent': len(t['left']),
                          'private_text': t['screens']})
        ended += image[SEASON] != season_before
        screens_kept = {'actions': {t['id']: t.pop('private_text') for t in taken}, 'boxes': {b['id']: b.pop('private_text', None) for b in state['seen']}}
        (private / f'screens-{step:02d}.json').write_text(json.dumps(screens_kept))
        record = {'script_sha256': SCRIPT_SHA, 'run_start_image_sha256': start_sha, 'step': step, 'week_before': week_before, 'week_after': image[WEEK], 'season_before': season_before, 'season_after': image[SEASON],
                  'seasons_ended': ended, 'loaded': bool(last) and step == last['step'] + 1, 'start_image_sha256': before_actions,
                  'image_sha256': sha(image), 'draws': sum(e['kind'] == 'draw' for e in events), 'result': info['result'],
                  'team_selections': info['team_selections'], 'key_waits': sum(e['kind'] == 'screen' for e in events),
                  'questions_over_the_main_menu': asked, 'actions': taken, 'boxes': state['seen'],
                  'boxes_done': [b['id'] for b in state['seen']], 'seconds': round(time.time() - started),
                  'code_commit': subprocess.check_output(['git', 'log', '-1', '--format=%H', '--', 'runtime/emul'], cwd=ROOT, text=True).strip()}
        (private / f'week-{step:02d}.1-0').write_bytes(image)
        with open(folder / f'week-{step:02d}.json', 'x') as handle:
            handle.write(json.dumps(record, separators=(',', ':')) + '\n')
        print('week', step, record['draws'], [(t['id'], t.get('bytes_changed'), t.get('extra_escapes'), t.get('keys_not_sent')) for t in taken],
              record['boxes_done'], record['seconds'], flush=True)
        if not args.dry and (step % 5 == 0 or time.time() - published > 900):
            publish(private)
            published = time.time()
    if not args.dry:
        publish(private)
    print('done', step, 'seasons ended', ended)


def publish(private):
    subprocess.run(['rclone', 'copy', str(private), DRIVE, '--include', '*.1-0'], cwd=ROOT)
    subprocess.run(['git', 'add', 'runs/T704/weeks'], cwd=ROOT, check=True)
    if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=ROOT).returncode:
        subprocess.run(['git', 'commit', '-qm', f'T704: records of weeks played\n\n{TRAILER}'], cwd=ROOT, check=True)
        subprocess.run(['git', 'push', '-q'], cwd=ROOT)


if __name__ == '__main__':
    main()
