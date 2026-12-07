#!/usr/bin/env bash
# [designed: owner, 2026-12-06] The SessionStart hook of a cloud session (.claude/settings.json;
# docs/artifacts.md, "For a cloud session"). Locally it does nothing. In the cloud
# (CLAUDE_CODE_REMOTE=true) it restores the private cache from the Drive folder and builds the
# emulator's venv, each only when missing. The cloud environment provides rclone and
# python3-venv (its setup script) and the RCLONE_CONFIG_ONENILDRIVE_* variables (the remote).
# It always exits 0, so a failure never stops the session from starting: read its messages.
# [designed: review #377, issue #382] ONENIL_NO_CACHE=1 (a review preset) skips the restore and the
# venv: a review that must read the committed evidence only never sees the private cache.
set -u
[ "${CLAUDE_CODE_REMOTE:-}" = "true" ] || exit 0
if [ "${ONENIL_NO_CACHE:-}" = "1" ]; then
    echo "cloud-setup: ONENIL_NO_CACHE=1: the private cache is not restored (docs/artifacts.md)"
    exit 0
fi
cd "${CLAUDE_PROJECT_DIR:-$(dirname "$0")/..}" || exit 0
say() { echo "cloud-setup: $*"; }
if ! command -v rclone >/dev/null; then
    say "rclone is missing: the cloud environment's setup script installs it (docs/artifacts.md)"
    exit 0
fi
if [ -z "${RCLONE_CONFIG_ONENILDRIVE_TOKEN:-}" ]; then
    say "RCLONE_CONFIG_ONENILDRIVE_* are not set in the cloud environment (docs/artifacts.md)"
    exit 0
fi
if [ ! -f .cache/One-Nil96/1-0.EXE ] || [ ! -d .cache/states ]; then
    python3 tools/artifacts.py pull || say "the pull from Drive failed"
fi
if [ ! -x .cache/venv/bin/python ]; then
    { python3 -m venv .cache/venv && .cache/venv/bin/pip install -q -r requirements.txt; } \
        || say "building .cache/venv failed"
fi
say ".cache holds $(find .cache -path .cache/venv -prune -o -type f -print | wc -l) files outside the venv"
exit 0
