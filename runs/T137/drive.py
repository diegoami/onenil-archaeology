#!/usr/bin/env python3
"""T137 capture: on the supplied SAVE1, walk the three remaining list extents
one Down per stabilized step to their clamps - the transfer market's FOREIGN
tab (entered and exited by the witnessed Right/Left) and the staff browser's
Assistants and Physios pools. Read-only browsing: Enter is sent only from the
management menu; inside screens the walk keys are Down/Up/Insert/Escape, so no
bid and no hire. No savestate and no F7: the session produces no private
byte. The Scouts pool is not re-walked (T132's record stands); Scouts is
re-confirmed at its first row."""
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/home/diego/projects/onenil-archaeology')
T50 = ROOT/'runs/T50/session-r0001'
OUT = ROOT/'runs/T137'
LOG = Path('/tmp/opencode/t137-drive.log')
LOCK = ROOT/'.cache/capture.lock'
START_DIGEST = json.loads((T50/'step-0001.json').read_text())['text_sha256']
MAX_TAB_WALK = 300
MAX_POOL_WALK = 400


def log(message):
    with LOG.open('a') as f:
        f.write(message + '\n')


def main():
    LOG.write_text('')
    lock_file = open(LOCK, 'w')
    lock_file.write(f'{Path(__file__).name} pid={os.getpid()}\n')
    lock_file.flush()
    try:
        fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        log('capture lock acquired (free)')
    except BlockingIOError:
        log('capture lock held by another session; waiting (blocking flock, '
            'auto-releases when that capture exits)')
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        log('capture lock acquired after waiting')
    process = subprocess.Popen(
        ['python3', 'runtime/driver/manual_session.py', '--run',
         '--out', str(OUT.relative_to(ROOT)), '--route', 'supplied'],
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
                log(f'{command.get("id")}: non-json line: {line.strip()[:100]}')
        if session_dir[0] is None:
            session_dir[0] = ROOT/step['directory']
        path = session_dir[0]/f'step-{step["step"]:04d}.json'
        mine = json.loads(path.read_text())
        if stabilize:
            stable = 0
            for _ in range(8):
                time.sleep(0.5)
                again = json.loads(path.read_text())
                if again == mine:
                    stable += 1
                    if stable == 2:
                        break
                else:
                    mine = again
                    stable = 0
        return step, mine

    def wait_for(anchor, tag, tries=4):
        """A keystroke can trail the capture: poll with fresh no-key captures
        before judging (T115's and T132's lesson)."""
        nonlocal mine, step
        for poll in range(tries):
            if anchor(mine):
                return True
            step, mine = issue(dict(id=f'{tag}-poll-{poll}', keys=[], wait=2),
                               stabilize=True)
        return anchor(mine)

    def on_menu(state):
        return 'PLAY NEXT GAME' in state.get('text', '')

    def highlight(state):
        for entry in state.get('highlighted') or []:
            if len(entry) == 2:
                return str(entry[1]).strip()
        return None

    def hl_labels(state):
        labels = []
        for entry in state.get('highlighted') or []:
            if len(entry) == 2:
                labels.append(str(entry[1]).split('║')[-1].strip(' ■│').strip())
        return tuple(labels)

    def key_of(state):
        return (state['text_sha256'], hl_labels(state))

    def walk(tag, prefix, limit):
        """Down to the clamp (two consecutive identical keys, then one
        confirming press), returning the number of steps taken."""
        nonlocal mine, step, last_key
        clamped = None
        for i in range(1, limit + 1):
            step, mine = issue(dict(id=f'{prefix}-down-{i}', keys=['Down'],
                                    wait=1), stabilize=True)
            if key_of(mine) == last_key:
                if clamped is None:
                    clamped = i
                    log(f'{tag}: first repeat at Down {i}')
                else:
                    log(f'{tag}: clamp confirmed after {clamped} scrolling '
                        f'Downs (+{i - clamped} confirming presses)')
                    return i
            else:
                if clamped is not None:
                    log(f'{tag}: Down {i} moved again after a repeat; resetting')
                    clamped = None
            last_key = key_of(mine)
        log(f'{tag}: no clamp in {limit} Downs; last {highlight(mine)!r}')
        return None

    try:
        step, mine = issue(dict(id='S001-launch', keys=[], wait=1))
        rounds = 0
        while 'load a saved game' not in mine['text'] and rounds < 8:
            rounds += 1
            step, mine = issue(dict(id=f'S001-boot-{rounds}', keys=[], wait=2))
        if 'load a saved game' not in mine['text']:
            log(f'BOOT: no prompt; last {mine["text"][:80]!r}')
            return 1
        loaded = False
        for attempt in range(1, 5):
            step, mine = issue(dict(id=f'S002-y-{attempt}', keys=['y'], wait=3))
            for poll in range(2):
                if 'TEAM' in mine['text'] and 'MANAGER' in mine['text']:
                    break
                step, mine = issue(dict(id=f'S002-poll-{attempt}-{poll}', keys=[], wait=3))
            if 'TEAM' in mine['text'] and 'MANAGER' in mine['text']:
                loaded = True
                break
            if 'load a saved game' not in mine['text']:
                log(f'LOAD: foreign screen: {mine["text"][:120]!r}')
                return 1
        if not loaded:
            log('LOAD: never reached the management screen')
            return 1
        if mine['text_sha256'] != START_DIGEST:
            log(f'ALIGN: loaded screen differs from T50 step-0001')
            return 1
        log('ALIGN ok (fresh supplied-save management screen == T50 step-0001)')

        # --- the market: DOMESTIC -> FOREIGN (witnessed switch) -> walk -> back
        for k in range(3):
            step, mine = issue(dict(id=f'S010-menu-down-{k + 1}', keys=['Down'], wait=1))
        step, mine = issue(dict(id='S011-market-open', keys=['Enter'], wait=3), stabilize=True)
        if not wait_for(lambda s: 'DOMESTIC' in s['text'] and 'J Gould' in s['text'],
                        'S011-market'):
            log(f'MARKET: the opened screen is not the recorded DOMESTIC viewport: '
                f'{mine["text"][:120]!r}')
            return 1
        domestic_key = key_of(mine)
        log('MARKET: the recorded DOMESTIC viewport is on screen')
        step, mine = issue(dict(id='S012-foreign-switch', keys=['Right'], wait=2),
                           stabilize=True)
        if not wait_for(lambda s: 'FOREIGN' in s['text'] and 'M Lipcak' in s['text'],
                        'S012-foreign'):
            log(f'MARKET: Right did not reach the recorded FOREIGN viewport: '
                f'{mine["text"][:120]!r}')
            return 1
        foreign_first = key_of(mine)
        last_key = foreign_first
        log('MARKET: the recorded FOREIGN viewport is on screen (M Lipcak)')
        clamped = None
        walked = None
        for i in range(1, MAX_TAB_WALK + 1):
            step, mine = issue(dict(id=f'S020-foreign-down-{i}', keys=['Down'], wait=1),
                               stabilize=True)
            if key_of(mine) == last_key:
                if clamped is None:
                    clamped = i
                    log(f'FOREIGN: first repeat at Down {i}')
                else:
                    log(f'FOREIGN: clamp confirmed after {clamped} scrolling Downs '
                        f'(+{i - clamped} confirming presses)')
                    walked = i
                    break
            else:
                if clamped is not None:
                    log(f'FOREIGN: Down {i} moved again after a repeat; resetting')
                    clamped = None
            last_key = key_of(mine)
        if walked is None:
            log(f'FOREIGN: no clamp in {MAX_TAB_WALK} Downs')
            return 1
        log(f'FOREIGN: the down walk took {walked} steps')
        returned = None
        for i in range(1, walked + 3):
            step, mine = issue(dict(id=f'S030-foreign-up-{i}', keys=['Up'], wait=1),
                               stabilize=True)
        # the cursor clamps at the top; the checker verifies the recorded
        # first viewport from the session
        step, mine = issue(dict(id=f'S030-foreign-top', keys=[], wait=2), stabilize=True)
        if 'M Lipcak' not in mine['text']:
            log(f'FOREIGN: the up walk did not return to the recorded first viewport: '
                f'{mine["text"][:120]!r}')
            return 1
        log(f'FOREIGN: the up walk issued {walked + 2} Ups and the recorded first '
            f'viewport is back on screen')
        step, mine = issue(dict(id='S040-tab-back', keys=['Left'], wait=2), stabilize=True)
        if not wait_for(lambda s: 'DOMESTIC' in s['text'] and 'J Gould' in s['text'],
                        'S040-tab-back'):
            log(f'MARKET: Left did not return to DOMESTIC: {mine["text"][:120]!r}')
            return 1
        step, mine = issue(dict(id='S041-market-leave', keys=['Escape'], wait=2), stabilize=True)
        if not wait_for(on_menu, 'S041-market-leave'):
            log(f'MARKET: Escape did not return to management: {mine["text"][:120]!r}')
            return 1
        log('MARKET: left; the DOMESTIC viewport re-checked on the way out')

        # --- the staff browser: Assistants then Physios pools ---
        for k in range(2):
            step, mine = issue(dict(id=f'S050-menu-down-{k + 1}', keys=['Down'], wait=1))
        step, mine = issue(dict(id='S051-staff-open', keys=['Enter'], wait=3), stabilize=True)
        if not wait_for(lambda s: 'Currently viewing' in s['text']
                        and 'Assistants' in s['text'], 'S051-staff'):
            log(f'STAFF: the opened screen is not the Assistants page: '
                f'{mine["text"][:120]!r}')
            return 1
        log('STAFF: the browser is open on Assistants')
        # [discovered in the failed first attempt] the role switch PRESERVES
        # the slot cursor: the Assistants walk ends at the pool's last row and
        # Insert into Physios opens Physios at that carried position (clamped
        # to its end), so each role walk is followed by an Up walk back to the
        # role's first row before switching - the cursor reset is witnessed by
        # this very route, and the Scouts re-check expects its first row.
        for role, tag, insert_id in (('Assistants', 'S052-assistants', None),
                                     ('Physios', 'S053-physios', 'S053')):
            if insert_id is not None:
                step, mine = issue(dict(id=f'{insert_id}-insert', keys=['Insert'], wait=2),
                                   stabilize=True)
                if not wait_for(lambda s: role in s['text'], f'{insert_id}-role'):
                    log(f'STAFF: Insert did not reach {role}: {mine["text"][:100]!r}')
                    return 1
            role_first = key_of(mine)
            last_key = key_of(mine)
            clamped = None
            for i in range(1, MAX_POOL_WALK + 1):
                step, mine = issue(dict(id=f'{tag}-down-{i}', keys=['Down'], wait=1),
                                   stabilize=True)
                if key_of(mine) == last_key:
                    if clamped is None:
                        clamped = i
                        log(f'{role}: first repeat at Down {i}')
                    else:
                        log(f'{role}: clamp confirmed after {clamped} scrolling Downs '
                            f'(+{i - clamped} confirming presses)')
                        walked = i
                        break
                else:
                    if clamped is not None:
                        log(f'{role}: Down {i} moved again after a repeat; resetting')
                        clamped = None
                last_key = key_of(mine)
            if walked is None:
                log(f'{role}: no clamp in {MAX_POOL_WALK} Downs')
                return 1
            log(f'{role}: the walk took {walked} steps; last row {highlight(mine)!r}')
            # the cursor clamps at the top after exactly the walk's worth of
            # Ups (plus two confirming presses); the checker verifies the
            # recorded first page from the session
            for i in range(1, walked + 3):
                step, mine = issue(dict(id=f'{tag}-up-{i}', keys=['Up'], wait=1),
                                   stabilize=True)
        # re-confirm Scouts at its recorded first row (T132's record stands)
        step, mine = issue(dict(id='S054-scouts-check', keys=['Insert'], wait=2),
                           stabilize=True)
        if not wait_for(lambda s: 'Scouts' in s['text'] and 'A Cuccureddu' in s['text'],
                        'S054-scouts'):
            log(f'STAFF: Insert did not reach Scouts at A Cuccureddu: '
                f'{mine["text"][:100]!r}')
            return 1
        log('SCOUTS: the recorded first row re-confirmed')
        step, mine = issue(dict(id='S057-staff-leave', keys=['Escape'], wait=2), stabilize=True)
        if not wait_for(on_menu, 'S057-staff-leave'):
            log(f'STAFF: Escape did not return to management: {mine["text"][:120]!r}')
            return 1
        log('STAFF: left; the capture route is complete')
        issue(dict(finish=True))
        process.wait(timeout=120)
        log('T137 CAPTURED')
        return 0
    finally:
        for closer in (lambda: fcntl.flock(lock_file, fcntl.LOCK_UN),
                       lock_file.close, process.stdin.close):
            try:
                closer()
            except Exception:
                pass


if __name__ == '__main__':
    sys.exit(main())
