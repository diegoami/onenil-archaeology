#!/usr/bin/env python3
"""T126 capture: the purchased player's original identity.

Replays T50's witnessed purchase (J Gould, 370,000) from the shipped save,
then F7-saves at the management menu. The saved club records decide the id
the native must add: the 1995 pool index 2117 -> id 2118, in Coventry City's
(club 106) roster before the purchase and in Blackburn's (130) after it.
"""
import fcntl
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/home/diego/projects/onenil-archaeology')
T50 = ROOT/'runs/T50/session-r0001'
LOCK = ROOT/'.cache/capture.lock'
OUT = ROOT/'runs/T126'
LOG = Path('/tmp/opencode/t126-drive.log')
SAVE = ROOT/'.cache/One-Nil96/SAVE1.1-0'
SAVE_DEST = ROOT/'.cache/saves/post-purchase-t126/SAVE1.1-0'


def log(message):
    with LOG.open('a') as f:
        f.write(message + '\n')


def main():
    LOG.write_text('')
    import os
    lock_file = open(LOCK, 'w')
    lock_file.write(f'{Path(__file__).name} pid={os.getpid()}\n')
    lock_file.flush()
    try:
        fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        log('capture lock acquired (free)')
    except BlockingIOError:
        log('capture lock held elsewhere; waiting')
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        log('capture lock acquired after waiting')
    SAVE_DEST.parent.mkdir(parents=True, exist_ok=True)
    process = subprocess.Popen(
        ['python3', 'runtime/driver/manual_session.py', '--run', '--out',
         str(OUT.relative_to(ROOT)), '--route', 'supplied', '--save',
         str(SAVE.relative_to(ROOT)), '--state-dir', '.cache/T126/states'],
        cwd=str(ROOT), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, bufsize=1)
    session_dir = [None]

    def issue(command, stabilize=False):
        process.stdin.write(json.dumps(command) + '\n')
        process.stdin.flush()
        while True:
            line = process.stdout.readline()
            if not line:
                log(f'{command.get("id")}: driver produced no output')
                sys.exit(1)
            try:
                step = json.loads(line)
                break
            except json.JSONDecodeError:
                log(f'{command.get("id")}: non-json: {line.strip()[:100]}')
        if session_dir[0] is None:
            session_dir[0] = ROOT/step['directory']
        path = session_dir[0]/f'step-{step["step"]:04d}.json'
        mine = json.loads(path.read_text())
        if stabilize:
            stable = 0
            for _ in range(8):
                time.sleep(0.4)
                again = json.loads(path.read_text())
                if again == mine:
                    stable += 1
                    if stable == 2:
                        break
                else:
                    mine = again
                    stable = 0
        return step, mine

    try:
        step, mine = issue(dict(id='S001-launch', keys=[], wait=1))
        for rounds in range(1, 9):
            if 'load a saved game' in mine['text']:
                break
            step, mine = issue(dict(id=f'S001-boot-{rounds}', keys=[], wait=2))
        if 'load a saved game' not in mine['text']:
            log(f'BOOT: no prompt; {mine["text"][:100]!r}')
            return 1
        loaded = False
        for attempt in range(1, 5):
            step, mine = issue(dict(id=f'S002-y-{attempt}', keys=['y'], wait=3))
            for poll in range(2):
                if 'MONEY' in mine['text'] and 'PLAY NEXT GAME' in mine['text']:
                    break
                step, mine = issue(dict(id=f'S002-poll-{attempt}-{poll}', keys=[], wait=3))
            if 'MONEY' in mine['text'] and 'PLAY NEXT GAME' in mine['text']:
                loaded = True
                break
        if not loaded or '452,000' not in mine['text']:
            log(f'LOAD: wrong screen or funds: {mine["text"][:140]!r}')
            return 1
        log('LOAD ok: management screen, funds 452,000')

        wanted = {'S072-low-offer-submit': 'BID REFUSED',
                  'S074-offer-value-submit': 'PLAYER CONTRACT',
                  'S082-contract-submit': 'CONTRACT ACCEPTED'}
        for number in range(2, 23):
            command = json.loads((T50/f'command-{number:04d}.json').read_text())
            step, mine = issue(command, stabilize=True)
            expect = wanted.get(command.get('id'))
            if expect:
                found = expect in mine['text']
                for poll in range(3):
                    if found:
                        break
                    step, mine = issue(dict(id=f'{command["id"]}-poll-{poll}',
                                            keys=[], wait=2), stabilize=True)
                    found = expect in mine['text']
                if not found:
                    log(f'PURCHASE {command["id"]}: no {expect!r}: '
                        f'{mine["text"][:160]!r}')
                    return 1
        log('PURCHASE complete: contract accepted')

        for back in range(4):
            if 'PLAY NEXT GAME' in mine['text'] and '452,000' in mine['text']:
                break
            step, mine = issue(dict(id=f'S009-back-to-menu-{back}', keys=['Escape'], wait=2),
                               stabilize=True)
        if '452,000' not in mine['text']:
            log(f'PURCHASE: no menu with 452,000: {mine["text"][:160]!r}')
            return 1
        log('PURCHASE: funds still 452,000 at the main menu')

        step, mine = issue(dict(id='S010-f7-save', keys=['F7'], wait=3), stabilize=True)
        log(f'F7: {mine["text"][:100]!r}')
        game_dir = Path('/tmp')/f'onenil-manual-T126-{session_dir[0].name}'/'game'
        saved = game_dir/'SAVE1.1-0'
        if not saved.exists():
            log(f'F7: no SAVE1.1-0 in {game_dir}')
            return 1
        digest = hashlib.sha256(saved.read_bytes()).hexdigest()
        shutil.copyfile(saved, SAVE_DEST)
        log(f'F7 saved: {SAVE_DEST} sha256={digest}')
        issue(dict(finish=True))
        process.wait(timeout=180)
        log(f'CAPTURED session {session_dir[0].relative_to(ROOT)}')
        return 0
    finally:
        try:
            fcntl.flock(lock_file, fcntl.LOCK_UN)
        except Exception:
            pass
        try:
            lock_file.close()
        except Exception:
            pass
        try:
            process.stdin.close()
        except Exception:
            pass


if __name__ == '__main__':
    sys.exit(main())
