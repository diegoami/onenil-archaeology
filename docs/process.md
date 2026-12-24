# Process

[designed: owner, 2026-10-29, from goal2 and malpaco] How work runs. The rules are in CLAUDE.md.

## 1. Tasks

`docs/tasks/T<nn>.md` from [TEMPLATE.md](tasks/TEMPLATE.md), 150-400 words, indexed in
[tasks/README.md](tasks/README.md), each with its GitHub issue. Each **Done when** line is one check a
command can run: it fails before the task and passes after. A task likely to outlast about an hour
of implementation is split. The main session edits task files on `main`, with the reason.

[designed: owner, 2026-11-25] A small evidence record that serves an existing task is
**folded under that task** - a milestone in its file and an issue comment - instead of
taking a new T-number. The record keeps its own file and checker; the task stays the parent's.

## 2. The loop

`ready → implement → checks → merge → follow-ups → report`

1. On a branch `task/T<nn>-<slug>`; commit and push after each step; a draft PR after the first push.
2. **Checks**: every Done-when line on the PR head, the repository's checks and green CI.
3. **No per-PR review**: the PR merges on its checks. A review only at a milestone, or when the
   owner asks for one: then the main session writes the prompt and the owner runs it on a model of
   their choice. No session starts a review.
4. Merge pinned to the checked head (`gh pr merge <pr> --match-head-commit <sha>`).

[designed: main session, 2026-12-10, from T205 to T218] **The checks of a reading task** (a finding with
a checker), all run locally before the push, in CI's configuration:
- `python3 runs/T<nn>/check.py --check` (the instructions it cites are pinned one by one against the listing, the tables by digest;
  without `.cache` it skips the saves and still runs the committed half, as CI does: verify that run with
  `mv .cache .cache.hold; ...; mv .cache.hold .cache; ls .cache`); `--record` only before the record's first commit (records are immutable once committed).
- `python3 -B tools/static/weekgraph.py` then `--check` (add `week-graph.tsv` and `week.md` to the commit when they change), `python3 -B tools/check_originals.py`,
  `python3 -B -m pytest -q tests/static -p no:cacheprovider` (about 2.5 minutes: run it in the background and wait on its PID) and `pytest --collect-only -q tests` (test basenames are unique).
- **Mutation probes**: a scratch script copies the checker aside, replaces one pattern of it at a time (a constant, an index, a comparison, a branch), runs the task's own tests with `-x`
  and restores the checker, verified with `cmp`. A survivor gets a test that kills it, or is reported in the finding as equivalent with the reason; the finding states the probe count.
- `git add` names every path (rule 17); the PR carries the gates it ran; CI's `checks` job takes about half an hour; merge with a merge commit pinned to the head sha, reset the branch to `origin/main`, and post the checkpoint on issue #1.

[designed: owner, 2026-11-24, rule 19] The loop continues from one merged ticket to the next
candidate without asking at the boundary; a session stops only for an owner decision, a milestone
review, a blocker it cannot resolve, or the end of the named work.

## 3. Milestones and reviews

A milestone is a coherent set of merged work. Its issue (label `milestone`) lists the PRs merged
since the last one and ends with the review prompt; the owner runs it on a model of their choice.
[designed: owner, 2026-10-29, as in the owner's other repositories] Everything of a review goes
through GitHub, never only through chat: the review is posted on the milestone issue (by the
reviewer, or verbatim by the main session when the owner pastes it), each finding becomes an issue
labelled `review`, and the fixes are a PR that closes those issues and is merged like a task's
(its checks, CI green, a merge commit). The main session relays the findings in full.
[designed: owner, 2026-11-23, after asking why reviews kept running] On top of the owner's own
review runs, the main session itself runs one structural review pass per milestone — triggered by
new capture machinery or a new receipt schema, never periodically and never per-PR. The session
posts the pass on the milestone issue, fixes structural findings in one batch with one
re-verification, and records wording-level findings on the issue without a fix cycle. This does
not replace the owner's milestone review (the "no session starts a review" rule above is about
that one); the passes so far are on #240.

## 4. Stop and resume

Every task is resumable and cut into milestones of its own, so a crash or a stop loses at most the
unit in progress. Reaching one means its outputs are committed and pushed (anything holding
original bytes to the owner's Drive, never to git) and a checkpoint comment says which is reached
and what is next. Long runs write append-only records, have a resume command that skips what is
recorded, and push their records while they run. A session resumes from the latest checkpoint
comment and rechecks live heads and checks first; a run found stopped is resumed, never assumed to
have passed.

For another computer, clone both repositories, preferably as siblings. Read the rules and the
latest checkpoint comments in [onenil-archaeology #1](https://github.com/diegoami/onenil-archaeology/issues/1)
and [onenil #1](https://github.com/diegoami/onenil/issues/1), then recheck live heads, labels and
checks. These checkpoints own current status, unfinished work, checked commits and the next
bounded action; do not infer current work from an old task definition or a local cache.

The READMEs contain public-check/build commands. Their decoded fixtures travel in git; neither
public corpus verification nor native replay needs private game bytes. A new original-code run
also needs the [private artifacts](artifacts.md#restoring-on-another-computer). Virtual environments,
compiled extensions, build caches and temporary worktrees are regenerated on the new machine.

## 5. Bugs and triage

Bugs and non-blocking findings are issues labelled `triage:needed`; triage decides fix, task,
fold or close. Status lives in GitHub labels and issues, not in documents.

## 6. Parallel sessions: number blocks

[designed: owner, 2026-12-17, after two sessions took the task 271 and the finding 266 at the same time] When several sessions work in parallel (the main session and the cloud sessions it starts), **task numbers are dealt by residue**: a session takes only task numbers `T` with its own `T mod 3`, and its finding number is always `F = T - 5`.

| Session | `T mod 3` | From T273 on |
| --- | --- | --- |
| the session started on 2026-12-18 for T273 (the third parallel session; the main session takes no task number, its work is infrastructure and docs) | 0 | T273 (F268), T276 (F271), T279, ... |
| the session that did T267 | 1 | T274 (F269), T277 (F272), T280, ... |
| the session that did T268 | 2 | T275 (F270), T278 (F273), T281, ... (its pending T272 / F267 fits) |

A session skips a number rather than shares one, and never takes another class's number even when it looks free. Issue and PR numbers are GitHub's own counter: take what it gives. Nothing already merged or open is renumbered. A new parallel session is given the next free residue by the main session (with `mod 4` or more when there are four sessions or more: the table is then rewritten from a number past every taken one, in a docs-only PR, and every running session is told). The numbers before T273 were taken first come, first served.

[designed: owner, 2026-12-19, the playable-season fast track (onenil `docs/playable-season.md`, milestone diegoami/onenil#303): a fourth session for the new-game oracle record] **From T320 on, numbers are dealt by `T mod 4`** (finding still `F = T - 5`). Every number up to T319 stays with whoever took it under the `mod 3` table above (T290, T303, T306 and T319 included); the `mod 3` numbers announced but not opened (T293, T296, T299, T309 and the like) are released and not used.

| Session | `T mod 4` | From T320 on | Fast-track items (onenil `docs/playable-season.md`, A1-A11) |
| --- | --- | --- | --- |
| the session that did T273 / T279 | 0 | T320 (F315), T324 (F319), T328, ... | Gate N's static reading: A9 `1B55:0BA1`, A10 `0006:07A1(0)` |
| the session that did T267 | 1 | T321 (F316), T325 (F320), T329, ... | Gate B: A2 `01EF:3A66`, A1 `01EF:29CE` with `1B55:26BD` |
| the session that did T268 | 2 | T322 (F317), T326 (F321), T330, ... | A4-A7 (`0AB9:E87A`; `1B55:1735`, `1ADA`, `6B5A`; `06E8:117C`; `1B55:378A`; the callers of `1B55:36EA`), then A8 from onenil T205's list (diegoami/onenil#343) |
| the session started on 2026-12-19 for the new-game record | 3 | T323 (F318), T327 (F322), T331, ... | A11: the original's new games, week 0 and weeks 1-4 (runs the original under the capture lock, rule 18) |

The main session still takes no task number: it assigns, integrates and merges (each PR after the owner approves it in the main session), and posts each merged finding on diegoami/onenil#303.

**Sealed values.** [designed: 2026-12-24, agreed with onenil's planning session] When a task's values are to be compared blind, the finding holds only the starts, the keys and the rules. The values go into `runs/T<n>/VALUES.md` and the records beside it, and the finding names that file. When onenil has given its own values, the finding gets its table. Reason: a search for headings in F672 printed its table of runs to the lane that was to predict them.
