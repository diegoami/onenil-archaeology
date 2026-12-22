#!/usr/bin/env python3
"""T619: F426's capture again (the shipped save, Watch match off, `first-eligible-remaining-v2`), with the harness pressing nothing in the timed delays.

    python3 runs/T619/capture.py [--weeks 56] [--first-week N --resume-from IMAGE] [--shortcut] [--series weeks]

`--shortcut` takes each timed delay the short way (`runtime/emul/shortcut.py`): the ticks are delivered, the polls are not emulated; the record then says
`"delays": "short"`, with each delay's ticks. `--series NAME` writes the records under `runs/T619/NAME/` and the private output under
`.cache/oracle/T619/NAME` (the two-way check of the shortcut: `compare.py`).

As `runs/T431/capture.py`; in addition each finished week writes a tracked record `runs/T619/weeks/week-NN-r0001.json` (T431's week entry, the number of
timed-delay stops and every entry of `0AB9:D5D6` with its caller and argument) and commits and pushes it, so a stopped run resumes from the last image.
Weeks 1-11 must equal F426's draws and image digests: the run stops if one does not. Takes `.cache/capture.lock`; private output in `.cache/oracle/T619`.
"""
import argparse
import fcntl
import gzip
import hashlib
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
OUT = ROOT / '.cache/oracle/T619'
IMAGES = OUT / 'images'
TRACKED = HERE / 'weeks'
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
POLICY = 'first-eligible-remaining-v2'
TEAM_SCREEN = '0AB9:D5D6'
TRAILER = 'Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01DzM9LMc4Zj5Fr1odGcbuzL'


def t431():
    spec = importlib.util.spec_from_file_location('t619_t431', ROOT / 'runs/T431/check.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def publish(path, week, text):
    path.write_text(json.dumps(text, indent=1) + '\n')
    subprocess.run(['git', 'add', str(path.relative_to(ROOT))], cwd=ROOT, check=True)
    subprocess.run(['git', 'commit', '-qm', f'T619: week {week} captured\n\n{TRAILER}'], cwd=ROOT, check=True)
    for wait in (5, 15, 45, 0):
        if subprocess.run(['git', 'push', '-q'], cwd=ROOT).returncode == 0:
            return
        time.sleep(wait)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--weeks', type=int, default=56)
    ap.add_argument('--first-week', type=int, default=1)
    ap.add_argument('--resume-from')
    ap.add_argument('--shortcut', action='store_true')
    ap.add_argument('--series', default='weeks')
    a = ap.parse_args()
    import oracle
    import configuration as cfg
    global OUT, IMAGES, TRACKED
    if a.series != 'weeks':
        OUT, TRACKED = OUT / a.series, HERE / a.series
        IMAGES = OUT / 'images'
    OUT.mkdir(parents=True, exist_ok=True)
    IMAGES.mkdir(parents=True, exist_ok=True)
    TRACKED.mkdir(parents=True, exist_ok=True)
    census = t431()
    before = json.loads((ROOT / 'runs/T431/census-r0001.json').read_text())['weeks']
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    raw = Path(a.resume_from).read_bytes() if a.resume_from else SAVE.read_bytes()
    o = oracle.Oracle(raw, team_policy=POLICY)
    openings = []
    o.w.g.code_hook(TEAM_SCREEN, lambda g: openings.append([g.image_address(g.stack_word(2), g.stack_word(0)), g.stack_word(4), o.w.draws]))
    skips = []
    if a.shortcut:
        import shortcut
        skips = shortcut.install(o.w.g)
    setting = cfg.set_watch(o, 0)
    for week in range(a.first_week, a.weeks + 1):
        t = time.time()
        start, opened, skipped = len(o.w.events), len(openings), len(skips)
        try:
            img, info = o.week()
        except Exception as error:
            with open(OUT / 'progress.log', 'a') as f:
                f.write(f'week {week}: STOPPED {type(error).__name__}: {str(error)[:200]}\n')
            raise
        chains, draws, marks, delays = {}, [], [], 0
        for e in o.w.events[start:]:
            if e['kind'] == 'draw':
                i = chains.setdefault(tuple(e['callers'][:6]), len(chains))
                draws.append([i, e['n']])
            else:
                delays += e['kind'] == 'delay'
                marks.append([len(draws), e['kind'], {kk: str(v)[:60] for kk, v in e.items() if kk not in ('kind', 'callers')}])
        doc = {'week': info['week'], 'draws': len(draws), 'info_draws': info['draws'], 'chains': [list(c) for c in chains], 'draw_chain_n': draws, 'marks': marks,
               'image_sha256': info['image_sha256'], 'image_size': len(img), 'team_selections': info['team_selections'], 'key_waits': info['key_waits'],
               'save_sha256': hashlib.sha256(raw).hexdigest(), 'setting': {k: setting[k] for k in ('setting', 'want', 'before', 'before_sha256')}, 'policy': POLICY}
        (IMAGES / f'week-{week:02d}-{img[144042]:02d}.1-0').write_bytes(img)
        text = json.dumps(doc)
        with gzip.open(OUT / f'week-{week:02d}.json.gz', 'wt') as f:
            f.write(text)
        entry = census.week_record(doc, hashlib.sha256(text.encode()).hexdigest())
        old = before[str(week)]
        record = {'week': week, 'code_commit': subprocess.check_output(['git', 'log', '-1', '--format=%H', '--', 'runtime/emul'], cwd=ROOT, text=True).strip(),
                  'delays': 'short' if a.shortcut else 'emulated', 'shortcut_ticks': skips[skipped:], 'delay_stops': delays, 'team_screen_openings': openings[opened:], 'equals_f426': (entry['draws'], entry['image_sha256']) == (old['draws'], old['image_sha256']),
                  'f426': [old['draws'], old['image_sha256']], 'seconds': round(time.time() - t), 'entry': entry}
        line = f"week {week}: {len(draws)} draws, image {info['image_sha256'][:8]}, delays {len(skips) - skipped if a.shortcut else delays}, team screens {len(openings) - opened}, F426 {'equal' if record['equals_f426'] else 'DIFFERS'}, {record['seconds']} s"
        with open(OUT / 'progress.log', 'a') as f:
            f.write(line + '\n')
        print(line, flush=True)
        publish(TRACKED / f'week-{week:02d}-r0001.json', week, record)
        if week <= 11 and not record['equals_f426']:
            sys.exit(f'week {week} is not F426\'s: stopping')


if __name__ == '__main__':
    main()
