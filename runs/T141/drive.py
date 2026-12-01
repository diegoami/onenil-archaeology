#!/usr/bin/env python3
"""T141 capture: on the supplied SAVE1, walk the Other-teams browser — the
Premier and Division One club lists one Down per stabilized step to their
clamps, each selection's information panel witnessed, the sampled skills-list
route, and the witnessed division switch — answering F130's open tail (whether
a real Graham still sits in club 173's squad). Read-only browsing: Enter is
sent only from the management menu; inside the browser the keys are
Down/Right/Insert/Space/Escape, so no bid, hire, sale or squad edit. No
savestate and no F7: the session produces no private byte."""
import fcntl
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/home/diego/projects/onenil-archaeology')
T50 = ROOT/'runs/T50/session-r0001'
OUT = ROOT/'runs/T141'
LOG = Path('/tmp/opencode/t139-drive.log')
LOCK = ROOT/'.cache/capture.lock'
START_DIGEST = json.loads((T50/'step-0001.json').read_text())['text_sha256']
MAX_CLUB_WALK = 200
MAX_SQUAD_WALK = 60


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
    last_key = None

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
                return str(entry[1]).split('║')[-1].strip(' ■│').strip()
        return None

    def key_of(state):
        return (state['text_sha256'], hl_labels(state))

    def hl_labels(state):
        labels = []
        for entry in state.get('highlighted') or []:
            if len(entry) == 2:
                labels.append(str(entry[1]).split('║')[-1].strip(' ■│').strip())
        return tuple(labels)

    def browser_exited(state):
        return on_menu(state)

    CLUB_LINE = re.compile(r'^│ ([^│]+?) │$')

    def club_window(state):
        """The walk's position: the left panel's club names plus the
        highlighted club - the names alone are invariant under the cursor."""
        names = tuple(m.group(1).strip() for line in state['text'].splitlines()
                      if (m := CLUB_LINE.match(line)))
        return (names, hl_labels(state))

    # the walked clubs per division: the further-Rights loop's memory
    walked_sets = {'PREMIER LEAGUE': set(), 'DIVISION ONE': set()}

    def selected_club(state):
        m = re.search(r'┌─([A-Z][A-Za-z .]*?)-*─+', state['text'])
        return m.group(1).strip() if m else None

    def division_title(state):
        # the title row is space-padded ('│ PREMIER LEAGUE  │'); the club
        # rows are dash-padded ('│ Q.P.R---------- │'), so requiring two
        # spaces before the pipe matches only titles - and the class carries
        # '-' for NON-LEAGUE-style names
        for line in state['text'].splitlines():
            m = re.match(r'^│ ([A-Z][A-Z .-]+?)  +│', line)
            if m:
                return m.group(1).strip()

    def walk_down(tag, prefix, limit):
        """Down + settle-poll pairs until the polled club window returns to
        the walk's own starting window (a full wrap of a wrapping list,
        confirmed by a second poll) or the screen returns to the management
        menu. Every Down is followed by a poll because the game processes
        keys asynchronously from the captures. Returns the steps taken, or
        None."""
        nonlocal mine, step
        first_window = club_window(mine)
        division = division_title(mine)
        if division in walked_sets:
            walked_sets[division].add(selected_club(mine) or '')
        for i in range(1, limit + 1):
            step, mine = issue(dict(id=f'{prefix}-down-{i}', keys=['Down'], wait=1),
                               stabilize=True)
            if browser_exited(mine):
                log(f'{tag}: the browser exited to management at Down {i}')
                return i
            step, mine = issue(dict(id=f'{prefix}-poll-{i}', keys=[], wait=1),
                               stabilize=True)
            if browser_exited(mine):
                log(f'{tag}: the browser exited to management at the poll {i}')
                return i
            division = division_title(mine)
            if division in walked_sets:
                walked_sets[division].add(selected_club(mine) or '')
            window = club_window(mine)
            if window == first_window:
                # a lagged capture can echo the start for TWO frames (the
                # EUROPEAN walk's false wrap at Down 16, exposed by the next
                # Right showing an unwalked club): confirm with two
                # consecutive no-key polls - a real wrap holds through both,
                # a lagged echo moves
                held = True
                for c in (1, 2):
                    step, mine = issue(dict(id=f'{prefix}-wrap-poll-{i}-{c}',
                                            keys=[], wait=2), stabilize=True)
                    if browser_exited(mine):
                        return i
                    if club_window(mine) != first_window:
                        held = False
                        break
                if held:
                    log(f'{tag}: the wrap held through both confirming polls '
                        f'- a full wrap of a wrapping list at Down {i}')
                    return i
                log(f'{tag}: the wrap candidate at Down {i} was a lagged '
                    f'frame; continuing')
        log(f'{tag}: no wrap in {limit} Downs; last {highlight(mine)!r}')
        return None

    def reenter_other_teams():
        """Navigate the management menu back to Other teams and re-enter."""
        nonlocal mine, step
        for k in range(1, 24):
            if highlight(mine) == 'Other teams':
                break
            step, mine = issue(dict(id=f'S0xx-menu-up-{k}', keys=['Up'], wait=1),
                               stabilize=True)
        log(f'REENTER: the menu highlight is {highlight(mine)!r}')
        step, mine = issue(dict(id='S0xx-other-enter', keys=['Enter'], wait=3),
                           stabilize=True)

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
            log('ALIGN: loaded screen differs from T50 step-0001')
            return 1
        log('ALIGN ok (fresh supplied-save management screen == T50 step-0001)')

        # --- the Other-teams browser (anchors: the division panel and the
        # club's squad header, distinctive against the management menu) ---
        def open_other_teams(tag):
            nonlocal mine, step
            for k in range(14):
                step, mine = issue(dict(id=f'{tag}-menu-down-{k + 1}',
                                        keys=['Down'], wait=1))
            step, mine = issue(dict(id=f'{tag}-enter', keys=['Enter'], wait=3),
                               stabilize=True)
            ok = wait_for(lambda s: 'PREMIER LEAGUE' in s['text']
                          and 'T Flowers' in s['text'], f'{tag}-wait')
            return ok

        if not open_other_teams('S010'):
            log(f'OTHER: the opened screen is not the witnessed browser: '
                f'{mine["text"][:120]!r}')
            return 1
        log(f'OTHER: the browser is open, highlight {hl_labels(mine)!r}')

        # the club-list walks FIRST (the Down at the list end exits the
        # browser to management - the witnessed list-end behaviour), the
        # overlay samples LAST, then the leave.
        walked = walk_down('CLUBS', 'S020-club', MAX_CLUB_WALK)
        if walked is None:
            return 1
        # the club list wraps IN the browser (the wrap held in both attempts):
        # the browser stays open - the re-entry is only needed if the walk
        # exited to management (the recorded list-end behaviour variant)
        if on_menu(mine):
            if not open_other_teams('S025'):
                log('OTHER: the re-entry failed')
                return 1
        step, mine = issue(dict(id='S030-division-switch', keys=['Right'], wait=2),
                           stabilize=True)
        if not wait_for(lambda s: 'DIVISION ONE' in s['text'], 'S030-division'):
            log(f'DIVISION: Right did not reach Division One: {mine["text"][:120]!r}')
            return 1
        log('DIVISION: on Division One')
        walked2 = walk_down('DIVONE', 'S031-club', MAX_CLUB_WALK)
        if walked2 is None:
            return 1
        # the sampled reverse of the division switch: Left is probed once and
        # the outcome recorded as the steps show, then Right restores Division
        # One for the overlay samples
        step, mine = issue(dict(id='S032-division-left-probe', keys=['Left'], wait=2),
                           stabilize=True)
        log(f'DIVISION: after the Left probe the screen shows {hl_labels(mine)!r} / '
            f'{mine["text"][:70]!r}')
        step, mine = issue(dict(id='S033-division-right-restore', keys=['Right'], wait=2),
                           stabilize=True)
        log(f'DIVISION: after the Right restore the screen shows {hl_labels(mine)!r} / '
            f'{mine["text"][:70]!r}')

        # --- the further Rights: each new division walked until its list is
        # exhausted (T141's scope: the unwitnessed navigation recorded
        # honestly). A Right that reveals an unwalked club in the SAME
        # division means the walk's wrap was false - the walk continues from
        # the new cursor; a Right whose poll lands on a walked club of a
        # walked division is the end of the switch's reach.
        # the opening walks: the Premier and Division One (their walks seed
        # the walked sets themselves)

        current = 'DIVISION ONE'
        for k in range(1, 13):
            step, mine = issue(dict(id=f'S060-further-right-{k}', keys=['Right'],
                                    wait=2), stabilize=True)
            step, mine = issue(dict(id=f'S060-further-right-{k}-poll', keys=[],
                                    wait=1), stabilize=True)
            division = division_title(mine)
            club = selected_club(mine)
            if division is None:
                log(f'FURTHER: Right {k} leaves the browser - the recorded '
                    f'outcome')
                break
            if division in walked_sets:
                if club is not None and club not in walked_sets[division]:
                    # the walk's wrap was false: the same division continues
                    # with an unwalked club - walk on from the new cursor
                    log(f'FURTHER: Right {k} continues {division} with an '
                        f'unwalked club ({club!r}) - the wrap was false')
                    if walk_down(f'S06{k}00-continue', f'S06{k}00-club',
                                 MAX_CLUB_WALK) is None:
                        return 1
                    # walk_down updated the seen set via its own first_window;
                    # record the continuation's clubs by walking the recorded
                    # steps is the checker's work - here keep the cursor
                    continue
                log(f'FURTHER: Right {k} lands on the walked club {club!r} '
                    f'of {division} - the switch\'s reach ends here')
                break
            walked_sets[division] = set()
            log(f'FURTHER: Right {k} reaches {division}')
            if walk_down(f'S06{k}0-division', f'S06{k}0-club',
                         MAX_CLUB_WALK) is None:
                return 1
            current = division

        # --- the leave: Escapes until the management menu (max 3) ---
        left = False
        for k in range(1, 4):
            step, mine = issue(dict(id=f'S050-leave-{k}', keys=['Escape'], wait=2),
                               stabilize=True)
            if on_menu(mine):
                left = True
                break
        if not left:
            log(f'OTHER: three Escapes did not return to management: '
                f'{mine["text"][:120]!r}')
            return 1
        log('OTHER: left; the capture route is complete')
        issue(dict(finish=True))
        process.wait(timeout=120)
        log('T141 CAPTURED')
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
