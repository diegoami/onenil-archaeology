"""Two bounds on the memory of a pytest process (T559, F554).

**One load of each `runs/T*/check.py`.**

A task's checker loads the earlier checkers it builds on with `spec_from_file_location` + `exec_module`, which caches nothing, and they load theirs: importing one test module ran
7,626 checker loads (`runs/T189/check.py` alone 1,200 times), each keeping its own tables, so a CI chunk reached 11 GB. Here a checker that a *checker* loads is executed once and the same
module object is handed out again. A test's own load of its checker (the caller is the test file) is untouched, so each test module still gets a fresh one.

**A test module's `SMALL` cases live only while its tests run.** Modules that say `SMALL = small_cases()` build their cases at import; kept for the whole run they add up to gigabytes. The
list is emptied once the module is collected, filled again (the generator is seeded, so with the same cases) before the module's first test and emptied after its last.
"""
import hashlib
import importlib.abc
import importlib.util
import re
import sys

import pytest

_CHECKER = re.compile(r'[/\\]runs[/\\]T\d+[/\\]check\.py$')
_MODULES = {}                                  # (path, sha256 of the source) -> the module already executed: a rewritten file is executed again
_spec_from_file_location = importlib.util.spec_from_file_location


class _Once(importlib.abc.Loader):
    def __init__(self, loader, path):
        with open(path, 'rb') as source:
            self.loader, self.key = loader, (path, hashlib.sha256(source.read()).digest())

    def create_module(self, spec):
        return _MODULES.get(self.key)

    def exec_module(self, module):
        if _MODULES.get(self.key) is module:
            return
        self.loader.exec_module(module)
        _MODULES[self.key] = module


def _spec(name, location=None, *args, **kwargs):
    spec = _spec_from_file_location(name, location, *args, **kwargs)
    path = str(location)
    if spec is not None and _CHECKER.search(path) and _CHECKER.search(sys._getframe(1).f_code.co_filename):
        spec.loader = _Once(spec.loader, path)
    return spec


importlib.util.spec_from_file_location = _spec


def _lazy_cases(module):
    """the module's (list, generator) when it builds `SMALL` from `small_cases`, else None"""
    cases, make = getattr(module, 'SMALL', None), getattr(module, 'small_cases', None)
    return (cases, make) if isinstance(cases, list) and callable(make) else None


def pytest_collectreport(report):
    for item in report.result or ():
        module = getattr(getattr(item, 'parent', None), 'obj', None)
        found = _lazy_cases(module)
        if found:
            found[0].clear()


@pytest.fixture(scope='module', autouse=True)
def _small_cases(request):
    found = _lazy_cases(request.module)
    if found and not found[0]:
        found[0].extend(found[1]())
    yield
    if found:
        found[0].clear()
