"""Review #377, issue #382: ONENIL_NO_CACHE=1 stops the SessionStart hook from restoring the
private cache (the pull and the venv), so a committed-evidence-only review never sees it."""
import os
import stat
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_hook(tmp_path, **extra):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "calls.log"
    for name in ("rclone", "python3"):
        f = bindir / name
        f.write_text(f'#!/bin/sh\necho "{name} $*" >> "{log}"\nexit 0\n')
        f.chmod(f.stat().st_mode | stat.S_IEXEC)
    proj = tmp_path / "proj"
    (proj / "tools").mkdir(parents=True)
    env = {"PATH": f"{bindir}:/usr/bin:/bin", "CLAUDE_CODE_REMOTE": "true",
           "CLAUDE_PROJECT_DIR": str(proj), "RCLONE_CONFIG_ONENILDRIVE_TOKEN": "x", **extra}
    out = subprocess.run(["bash", str(ROOT / "tools/cloud-setup.sh")], env=env, cwd=proj,
                         capture_output=True, text=True)
    return out, (log.read_text() if log.exists() else "")


def test_without_the_opt_out_the_hook_pulls(tmp_path):
    out, calls = run_hook(tmp_path)
    assert out.returncode == 0
    assert "python3 tools/artifacts.py pull" in calls


def test_the_opt_out_restores_nothing(tmp_path):
    out, calls = run_hook(tmp_path, ONENIL_NO_CACHE="1")
    assert out.returncode == 0
    assert calls == ""
    assert "ONENIL_NO_CACHE=1" in out.stdout
    assert not (tmp_path / "proj/.cache").exists()
