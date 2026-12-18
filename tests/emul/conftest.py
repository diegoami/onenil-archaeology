"""Shared state of the emulator tests (`tests/emul`).

Two modules are named `replacement`: the emulator's (`runtime/emul/replacement.py`, with `build_index`) and `tools/static/replacement.py`. Several modules of
`runtime/emul` (`rebuild.py`, ...) do `import replacement` the first time a test uses them, and the static tests put `tools/static` first on `sys.path` while
they are collected. In one pytest process over the whole suite a test collected early (`test_audit_hooks.py`) resolved the emulator's module first; in a
process with only some of the files (the CI runs the suite in chunks, `tools/ci_chunks.py`) nothing did, and a lazy import found the wrong module
(`module 'replacement' has no attribute 'build_index'`, 2026-12-18, PR #639). Resolving the emulator's module here, before any test module of this directory is
collected, gives every process the state the whole-suite run had. (`ratings` and `listing` keep resolving to `tools/static` for their own tests.)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'runtime/emul'))
import replacement  # noqa: E402,F401
