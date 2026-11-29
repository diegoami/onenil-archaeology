#!/usr/bin/env python3
"""T125 capture: the transfer purchase's charge posting.

Replays T50's witnessed purchase (J Gould, 370,000 fee, 740 wage, 37,000
signing-on fee) from the supplied save, then takes T49/T52's Watch-off week
route to full time and reads the week's cash-flow statement. The task asks
which statement row carries the fee and the signing-on fee, and at which
completion - no captured statement follows a transfer, and every captured
statement shows 'Players bought' and 'Contracts' at 0.
"""
import fcntl
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/home/diego/projects/onenil-archaeology')
T50 = ROOT/'runs/T50/session-r0001'
# [coordination] the capture lock (CLAUDE.md rule 18): one emulator at a time.
LOCK = ROOT/'.cache/capture.lock'
OUT = ROOT/'runs/T125'
LOG = Path('/tmp/opencode/t125-drive.log')
SAVE = ROOT/'.cache/One-Nil96/SAVE1.1-0'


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
        log('capture lock held elsewhere; waiting (auto-releases on that exit)')
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        log('capture lock acquired after waiting')
    if not SAVE.exists():
        log(f'no supplied save at {SAVE}')
        return 1
    (ROOT/'.cache/T125/states').mkdir(parents=True, exist_ok=True)
    process = subprocess.Popen(
        ['python3', 'runtime/driver/manual_session.py', '--run', '--out',
         str(OUT.relative_to(ROOT)), '--route', 'supplied', '--save',
         str(SAVE.relative_to(ROOT)), '--state-dir', '.cache/T125/states'],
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

    def highlight(mine):
        for entry in mine.get('highlighted') or []:
            if len(entry) == 2:
                return str(entry[1]).strip()
        return None

    try:
        # ---- boot: the supplied save's own load prompt, then Y ----------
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
        if not loaded:
            log(f'LOAD: no management screen; {mine["text"][:120]!r}')
            return 1
        if '452,000' not in mine['text']:
            log(f'LOAD: funds are not the shipped 452,000: {mine["text"][:160]!r}')
            return 1
        log('LOAD ok: management screen, funds 452,000')

        # ---- T50's witnessed purchase, steps 2-22 ------------------------
        # the checks key on the command's own id, never on a step number: the
        # boot adds steps, so the numbering drifts from T50's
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
                log(f'PURCHASE {command["id"]}: {expect!r} seen')
        log('PURCHASE complete: contract accepted')
        # the captures trail the keys by one command (T115's observation), so
        # the menu and its money display are polled for, never assumed
        for back in range(4):
            if 'PLAY NEXT GAME' in mine['text'] and '452,000' in mine['text']:
                break
            step, mine = issue(dict(id=f'S009-back-to-menu-{back}', keys=['Escape'], wait=2),
                               stabilize=True)
        if 'PLAY NEXT GAME' not in mine['text'] or '452,000' not in mine['text']:
            log(f'PURCHASE: no menu with 452,000: {mine["text"][:160]!r}')
            return 1
        log('PURCHASE: funds still show 452,000 at the main menu (W037)')

        # ---- T49 W031 route: Watch off, then the week's quick fixture ----
        # every captured frame trails the command that produced it by one
        # (T115's observation, confirmed here on the purchase replay), so a
        # key is always judged on a follow-up no-key capture, never on its
        # own screenshot.
        ordinal = [10]

        def press(keys, slug, wait=2, polls=1):
            ordinal[0] += 1
            issue(dict(id=f'S{ordinal[0]:03d}-{slug}', keys=keys, wait=wait))
            step = mine = None
            for poll in range(polls):
                step, mine = issue(dict(id=f'S{ordinal[0]:03d}-{slug}-poll{poll}',
                                        keys=[], wait=1))
            return step, mine

        def await_text(needles, slug, tries=6, wait=2):
            step = mine = None
            for poll in range(tries):
                if any(n in mine['text'] for n in needles) if mine else False:
                    break
                step, mine = issue(dict(id=f'S{ordinal[0]:03d}-{slug}-wait{poll}',
                                        keys=[], wait=wait))
            return step, mine

        target = 'Game configuration'
        for up in range(1, 13):
            step, mine = press(['Up'], f'config-up-{up}', wait=1)
            if highlight(mine) == target:
                break
        if highlight(mine) != target:
            log(f'MENU: never reached {target}: highlight {highlight(mine)!r}')
            return 1
        log(f'MENU: {target} highlighted after {up} Up(s)')

        step, mine = press(['Return'], 'config-open', polls=1)
        step, mine = await_text(['Watch match'], 'config-screen')
        if 'Watch match' not in mine['text']:
            log(f'CONFIG: no configuration screen: {mine["text"][:140]!r}')
            return 1
        before = mine['text']
        step, mine = press(['Return'], 'watch-off', polls=1)
        log(f'CONFIG: watch toggled ({len(before)} -> {len(mine["text"])} chars)')

        step, mine = press(['Escape'], 'config-exit', polls=1)
        if highlight(mine) != target:
            log(f'MENU: config escape left highlight {highlight(mine)!r}')
            return 1
        step, mine = press(['Down'], 'down-cashflow', wait=1)
        log(f'MENU: after Down the highlight is {highlight(mine)!r}')
        step, mine = press(['Down'], 'down-play', wait=1)
        if highlight(mine) != 'PLAY NEXT GAME':
            log(f'MENU: PLAY NEXT GAME not highlighted: {highlight(mine)!r}')
            return 1
        log('MENU: PLAY NEXT GAME highlighted')

        step, mine = press(['Return'], 'preparation', wait=3, polls=2)
        if 'PLAY NEXT GAME' in mine['text']:
            log(f'PREPARATION: the menu did not open it: {mine["text"][:140]!r}')
            return 1
        log(f'PREPARATION: {mine["text"][:140]!r}')

        step, mine = press(['Return'], 'start-week', wait=5, polls=2)
        step, mine = await_text(['HALF TIME', 'HALF-TIME'], 'halftime', tries=8, wait=4)
        if not ('HALF TIME' in mine['text'] or 'HALF-TIME' in mine['text']):
            log(f'WEEK: no half time: {mine["text"][:200]!r}')
            return 1
        log(f'HALF TIME: {mine["text"][:160]!r}')

        step, mine = press(['space'], 'bench', polls=1)
        step, mine = press(['Return'], 'second-half', wait=5, polls=2)
        step, mine = await_text(['FULL TIME', 'FULL-TIME'], 'fulltime', tries=8, wait=4)
        if not ('FULL TIME' in mine['text'] or 'FULL-TIME' in mine['text']):
            log(f'WEEK: no full time: {mine["text"][:200]!r}')
            return 1
        log(f'FULL TIME: {mine["text"][:240]!r}')

        # ---- space at full time opens the week's cash flow ---------------
        step, mine = press(['space'], 'week-cashflow', wait=3, polls=1)
        step, mine = await_text(['CASH FLOW'], 'cashflow-screen', tries=6, wait=2)
        if 'CASH FLOW' not in mine['text']:
            log(f'STATEMENT: not reached: {mine["text"][:200]!r}')
            return 1
        log('STATEMENT:\n' + mine['text'])
        for row in ('Players bought', 'Contracts', 'TOTAL IN', 'TOTAL OUT', 'Club funds'):
            if row not in mine['text']:
                log(f'STATEMENT: row {row!r} missing')
                return 1
        statement_step = step['step']

        # leave the statement as the record's final screen (no second key:
        # the next screen is the transfer news, not part of this task)
        issue(dict(finish=True))
        process.wait(timeout=180)
        log(f'CAPTURED session {session_dir[0].relative_to(ROOT)} '
            f'statement at step {statement_step:04d}')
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
