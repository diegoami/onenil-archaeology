#!/usr/bin/env python3
"""T132 capture: on the supplied SAVE1, walk the transfer market's DOMESTIC
list one Down per stabilized step to its clamp and back up, then the staff
browser's Scouts list one Down per step to its clamp, recording one Delete
press and one Insert on the way. Read-only browsing: Enter is sent only from
the management menu (to open Transfer market and New staff); inside a browser
the walk keys are Down/Up/Insert/Delete/Escape, so no bid and no hire. No
savestate and no F7: the session produces no private byte."""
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
OUT = ROOT/'runs/T132'
LOG = Path('/tmp/opencode/t132-drive.log')
# [coordination] the capture lock (rule 18): one emulator on the machine.
LOCK = ROOT/'.cache/capture.lock'
# the fresh supplied-save management screen T50 opened on
START_DIGEST = json.loads((T50/'step-0001.json').read_text())['text_sha256']
MAX_MARKET_DOWNS = 300
MAX_STAFF_DOWNS = 400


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
            # poll until two spaced reads agree before trusting the read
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

    def on_menu(state):
        return 'PLAY NEXT GAME' in state.get('text', '')

    def wait_for(anchor, tag, tries=4):
        """A keystroke can sit behind the driver's backlog: the stabilized
        read may still show the previous screen. Poll with fresh no-key
        captures before judging, as T115's route did."""
        nonlocal mine, step
        for poll in range(tries):
            if anchor(mine):
                return True
            step, mine = issue(dict(id=f'{tag}-poll-{poll}', keys=[], wait=2),
                               stabilize=True)
        return anchor(mine)

    def highlight(state):
        for entry in state.get('highlighted') or []:
            if len(entry) == 2:
                return str(entry[1]).strip()
        return None

    def hl_labels(state):
        """The OCR highlight labels, normalized: the row read can merge with
        neighbouring rating bars, and the name sits after the last ║."""
        labels = []
        for entry in state.get('highlighted') or []:
            if len(entry) == 2:
                label = str(entry[1])
                labels.append(label.split('║')[-1].strip(' ■│').strip())
        return tuple(labels)

    def key_of(state):
        """What identifies a screen for the clamp test: the decoded text AND
        the highlighted rows. Moving the highlight leaves the text unchanged
        (no colours in the text), and adjacent players' skill bars can render
        identically, so the text alone cannot witness a clamp."""
        return (state['text_sha256'], hl_labels(state))

    try:
        # boot until the load prompt, then load with y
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
            log(f'ALIGN: loaded screen differs from T50 step-0001: '
                f'{mine["text"][:120]!r}')
            return 1
        log('ALIGN ok (fresh supplied-save management screen == T50 step-0001)')

        # --- route A: the market's DOMESTIC list ---
        for k in range(3):
            step, mine = issue(dict(id=f'S010-menu-down-{k + 1}', keys=['Down'], wait=1))
        step, mine = issue(dict(id='S011-market-open', keys=['Enter'], wait=3), stabilize=True)
        if not wait_for(lambda s: 'TRANSFERS' in s['text'] and 'J Gould' in s['text'],
                        'S011-market'):
            log(f'MARKET: the opened screen is not the recorded DOMESTIC viewport: '
                f'{mine["text"][:120]!r}')
            return 1
        first_key = key_of(mine)
        log('MARKET: the recorded viewport is on screen (J Gould highlighted)')
        last_key = first_key
        clamped = None
        for i in range(1, MAX_MARKET_DOWNS + 1):
            step, mine = issue(dict(id=f'S020-market-down-{i}', keys=['Down'], wait=1),
                               stabilize=True)
            if key_of(mine) == last_key:
                if clamped is None:
                    clamped = i
                    log(f'MARKET: first repeat at Down {i} (the clamp candidate)')
                else:
                    log(f'MARKET: confirmed the clamp after {clamped} scrolling Downs '
                        f'(+{i - clamped} confirming presses)')
                    break
            else:
                if clamped is not None:
                    log(f'MARKET: Down {i} moved again after a repeat - the list '
                        f'continues; resetting the clamp candidate')
                    clamped = None
            last_key = key_of(mine)
        else:
            log(f'MARKET: no clamp in {MAX_MARKET_DOWNS} Downs; last '
                f'{highlight(mine)!r}')
            return 1
        market_downs = i
        log(f'MARKET: the down walk recorded {market_downs} steps')
        returned = None
        for i in range(1, market_downs + 4):
            step, mine = issue(dict(id=f'S030-market-up-{i}', keys=['Up'], wait=1),
                               stabilize=True)
            if key_of(mine) == first_key:
                log(f'MARKET: back on the first viewport after {i} Ups')
                returned = i
                break
        if returned is None:
            log(f'MARKET: the up walk never reached the first viewport; last '
                f'{highlight(mine)!r}')
            return 1
        step, mine = issue(dict(id='S040-market-leave', keys=['Escape'], wait=2), stabilize=True)
        if not wait_for(on_menu, 'S040-market-leave'):
            log(f'MARKET: Escape did not return to management: {mine["text"][:120]!r}')
            return 1
        log(f'MARKET: left, the menu shows {highlight(mine)!r}')

        # --- route B: the staff browser's Scouts list ---
        for k in range(2):
            step, mine = issue(dict(id=f'S050-menu-down-{k + 1}', keys=['Down'], wait=1))
        step, mine = issue(dict(id='S051-staff-open', keys=['Enter'], wait=3), stabilize=True)
        if not wait_for(lambda s: 'Currently viewing' in s['text']
                        and 'Assistants' in s['text'], 'S051-staff'):
            log(f'STAFF: the opened screen is not the Assistants page: '
                f'{mine["text"][:120]!r}')
            return 1
        log('STAFF: the browser is open on Assistants')
        step, mine = issue(dict(id='S052-physios', keys=['Insert'], wait=2), stabilize=True)
        if not wait_for(lambda s: 'Physios' in s['text'], 'S052-physios'):
            log(f'STAFF: Insert did not reach Physios: {mine["text"][:100]!r}')
            return 1
        step, mine = issue(dict(id='S053-scouts', keys=['Insert'], wait=2), stabilize=True)
        if not wait_for(lambda s: 'Scouts' in s['text'] and 'A Cuccureddu' in s['text'],
                        'S053-scouts'):
            log(f'STAFF: Insert did not reach Scouts at A Cuccureddu: '
                f'{mine["text"][:100]!r}')
            return 1
        log('STAFF: on Scouts at the recorded first row')
        last_key = key_of(mine)
        clamped = None
        for i in range(1, MAX_STAFF_DOWNS + 1):
            step, mine = issue(dict(id=f'S054-scouts-down-{i}', keys=['Down'], wait=1),
                               stabilize=True)
            if key_of(mine) == last_key:
                if clamped is None:
                    clamped = i
                    log(f'SCOUTS: first repeat at Down {i} (the clamp candidate)')
                else:
                    log(f'SCOUTS: confirmed the clamp after {clamped} scrolling Downs '
                        f'(+{i - clamped} confirming presses)')
                    break
            else:
                if clamped is not None:
                    log(f'SCOUTS: Down {i} moved again after a repeat; resetting')
                    clamped = None
            last_key = key_of(mine)
        else:
            log(f'SCOUTS: no clamp in {MAX_STAFF_DOWNS} Downs; last {highlight(mine)!r}')
            return 1
        log(f'SCOUTS: the down walk recorded {i} steps; last row {highlight(mine)!r}')
        # the recorded side-presses: Delete's direction is ambiguous (T52
        # command 0025), Insert's return from Scouts is the wrap witness
        step, mine = issue(dict(id='S055-scouts-delete', keys=['Delete'], wait=2),
                           stabilize=True)
        log(f'SCOUTS: after Delete the screen shows {highlight(mine)!r} / '
            f'{mine["text"][:80]!r}')
        step, mine = issue(dict(id='S056-scouts-insert', keys=['Insert'], wait=2),
                           stabilize=True)
        log(f'SCOUTS: after Insert the screen shows {highlight(mine)!r} / '
            f'{mine["text"][:80]!r}')
        step, mine = issue(dict(id='S057-staff-leave', keys=['Escape'], wait=2), stabilize=True)
        if not wait_for(on_menu, 'S057-staff-leave'):
            log(f'STAFF: Escape did not return to management: {mine["text"][:120]!r}')
            return 1
        log('STAFF: left; the capture route is complete')
        issue(dict(finish=True))
        process.wait(timeout=120)
        log('T132 CAPTURED')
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
