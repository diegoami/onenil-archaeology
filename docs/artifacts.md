# Where artifacts live

[designed: owner, 2026-10-29, as in goal2] Everything the project needs is in the repository, so a
fresh clone (a cloud session included) has it, except private original-game artifacts and savestates.

| What | Where |
| --- | --- |
| The project's own outputs: findings, run records, measurements, reports, fixtures holding no original byte; listings and decompiles generated from the unpacked executables (CLAUDE.md rule 14) | **Committed** |
| The unpacked executables | Regenerated into `.cache/` by `tools/static/unlzexe.py`, never committed |
| The same, over ~50 MB | A **GitHub release**, linked from the document that uses it |
| The original game's bytes: One-Nil 95 and 96 (`1-095.EXE`, `1-0.EXE`, `ALTER.EXE`, `INSTALL.EXE`, `HELP.EXE`, the league data `*.DAT`, `1-0.PAL`, `1-0.TFN`, the saves `SAVE1.1-0`), emulator savestates and anything embedding them | The owner's **private Google Drive folder** `1-0`, pulled into the git-ignored `.cache/` |

The repositories are public and the game is copyrighted: its bytes never enter git or a release
(`tools/check_originals.py` refuses tracked files of its types).

**The cache is never tracked, not even as a link.** [incident 2026-11-20, #221] `.gitignore`'s
`.cache/` matches a directory but not a symlink of the same name, so one `git add -A` committed
`.cache -> /abs/path/.cache`; the next checkout in the primary directory replaced the real
artifact directory with that link and deleted its 41 GB of ignored contents. Now `.cache` is ignored
as a directory, a file and a link, and `tools/check_originals.py` (run by CI) refuses any tracked
cache path. Name every path in `git add` here; never `git add -A` or `git add .`.

Restoring after such a loss needs the owner's remote: `python3 tools/artifacts.py pull` returns
`One-Nil95/`, `One-Nil96/` and `states/`, and `.cache/venv` is recreated with
`python3 -m venv .cache/venv && .cache/venv/bin/pip install -r requirements.txt`. Task savestates and
boundary checkpoints written by a run (T75, T80, T81, T89, T93) are **not** on the remote and are
lost; the committed receipts they produced are unaffected, but reproducing those routes again needs
new captures.

## The Google Drive folder

[The folder](https://drive.google.com/drive/folders/1e8GNGG5W3XQXqm9-wh1r2dmaj_A92Ndw) (`My Drive/1-0`
of a Google account the owner keeps for this work alone) holds `One-Nil95/` and `One-Nil96/`. Its
location is `artifacts.json`.

- With [rclone](https://rclone.org), once per machine: a remote `onenildrive` of type drive whose
  root is that folder (`rclone config create onenildrive drive scope=drive
  root_folder_id=1e8GNGG5W3XQXqm9-wh1r2dmaj_A92Ndw`, a browser login). Then
  `python3 tools/artifacts.py pull` copies the folder into `.cache/`, `pull One-Nil96/1-0.EXE` one
  file, `push .cache/<file>` uploads one, `where` prints the location.
- By hand: copy the folder from Google Drive into `.cache/`.
- In a cloud session: create the remote with a token from a configured machine, kept in a secret,
  never committed.

[designed: owner, 2026-12-06] **The folder moved** to a Google account dedicated to this project
(folder ID `1e8GNGG5W3XQXqm9-wh1r2dmaj_A92Ndw`, the rclone remote's `root_folder_id`). Run
records written before then cite the old folder ID `1IyIUQBE_Clkv6aBizULKIymRzHBLd4U8`; they
are immutable (rule 13), and their files are in the new folder under the same names.

**What the login can reach.** A remote created with `scope=drive` holds a login to the whole
Google Drive account: `root_folder_id` only sets where rclone starts, it is no security boundary.
[designed: owner, 2026-12-06] The account holding `1-0` is dedicated to this project, so that
whole-account token may be given to the owner's own cloud sessions (as a session secret, never
committed). CI still uses no token: its checks skip without `.cache`.

**For a cloud session** (Claude Code on the web). On the owner's machine, upload the whole private
cache, keeping its directory layout. `artifacts.py push` flattens paths, so use rclone directly:
`rclone copy .cache onenildrive: --exclude "venv/**" --exclude "**/__pycache__/**" --exclude capture.lock`
(about 113 MiB, 260 files, on 2026-12-06). The cloud environment, set up once at claude.ai/code
(environment selector, New environment):

- **Network access**: Limited, with package managers allowed. The default list already holds
  `*.googleapis.com`, `accounts.google.com`, PyPI and Ubuntu's mirrors.
- **Setup script** (root, before Claude starts, cached): `apt-get update && apt-get install -y
  rclone python3-venv`. onenil also needs Rust there if the image lacks `cargo`. No token goes
  in the script: it cannot read the variables, and its disk is snapshotted.
- **Environment variables**: the remote, with no config file (rclone reads
  `RCLONE_CONFIG_<REMOTE>_<KEY>`). Set `RCLONE_CONFIG_ONENILDRIVE_TYPE=drive`,
  `RCLONE_CONFIG_ONENILDRIVE_SCOPE=drive`, `RCLONE_CONFIG_ONENILDRIVE_ROOT_FOLDER_ID=<the folder
  ID>` and `RCLONE_CONFIG_ONENILDRIVE_TOKEN='<the token JSON from the owner's rclone.conf>'`.
  Everyone using the environment can read them.

At each session start, `.claude/settings.json`'s SessionStart hook runs `tools/cloud-setup.sh`.
Locally it does nothing; in the cloud it pulls `.cache` from the folder when missing (and, in
archaeology, builds `.cache/venv` from `requirements.txt`). Repository hooks run only in a session
opened on **one** repository. In a two-repository session, run `bash tools/cloud-setup.sh` in each
by hand, with `CLAUDE_CODE_REMOTE=true`. [designed: review #377, issue #382] Set `ONENIL_NO_CACHE=1`
in the session's environment (a review preset: the review prompt for committed evidence only says
so) and the hook restores nothing: no pull, no venv. onenil's tests that read the originals use
`ONENIL_ORIGINALS`, or else the repository's own `.cache`.

rclone's shared Google Drive client_id is being retired during 2026: give the remote its own
client_id (`client_id`/`client_secret`, https://rclone.org/drive/#making-your-own-client-id) before then.

## Restoring on another computer

Public Python checks and Rust replays use committed decoded fixtures and need no Drive login.
For new original-code runs, configure the private remote as above, then restore the whole folder
from the archaeology checkout:

```sh
python3 tools/artifacts.py pull
```

The full pull preserves the folder layout, including `.cache/One-Nil96/` and `.cache/states/`.
For a smaller restore, the equivalent directories can be copied explicitly:

```sh
rclone copy onenildrive:One-Nil96 .cache/One-Nil96
rclone copy onenildrive:states .cache/states
```

A named `tools/artifacts.py pull NAME` writes that file's basename directly under `.cache/`;
it is not a directory restore. The harness expects the game directory above, and
`runtime/emul/match.py` searches `.cache/states/` recursively for each run's recorded
`start_state.sha256`. Use the recorded hashes to identify states rather than relying on another
machine's absolute paths. The T04 states are stored under `states/T04/` in Drive. Run records
also identify the game-file hashes used by each capture.

No credentials, original bytes or private savestates belong in a git commit, public attachment
or release. A checkpoint records the verification receipt and whether any private artifact is
still only local; build environments and disposable caches are not transfer artifacts.

## Authenticated decoded UI text

[designed: owner, 2026-11-05, explicit approval] A displayed menu heading can
also occur literally in an executable. The embed check excludes only the `text`
JSON string in a canonical `runs/T*/session-rNNNN/step-NNNN.json` record when
it is a printable display of at most80 columns/25 rows and the completed session
validates its committed producer, release, input/record chain, text digest,
screenshot digests and process ending. Unauthenticated/malformed records retain
the full scan. All other original file bytes, JSON fields (including highlighted
text and metadata), unrelated paths and raw/hex payloads remain scanned. This
exception changes the scanner's view only; it never rewrites stored evidence.
Earlier failure receipts remain part of the audit trail.
