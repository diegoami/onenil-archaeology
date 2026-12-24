"""T290 (F285): the screen routine `0AB9:D5D6`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest
from fast_mutants import first_difference

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t290_check", ROOT / "runs/T290/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng) for _ in range(100)] + [named[1:] for named in check.NAMED] + check.boundary_cases()


SMALL = small_cases()
_machine = check.machine
_cache = {}


def cached_machine(*case):
    """The machine code's answer, kept (it does not depend on the model): each mutant is compared with the same runs."""
    key = repr(case)
    if key not in _cache:
        _cache[key] = _machine(*case)
    return _cache[key]


check.machine = cached_machine


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing and the table

def test_the_listing_holds_every_pinned_routine_and_cited_instruction():
    assert check.listing_problems() == []


@pytest.mark.parametrize('key', sorted(check.PINS))
def test_a_changed_routine_is_found(key):
    name = check.PINS[key][0]
    lines = check.read_listing(name).splitlines()
    head = next(i for i, l in enumerate(lines) if l.startswith(f'; ---- routine {key[0]}:{key[1]}'))
    body = next(i for i in range(head + 1, len(lines)) if lines[i][:4].isalnum() and lines[i][4:6] == '  ')
    lines[body] = lines[body][:6] + ('00' if lines[body][6:8] != '00' else '01') + lines[body][8:]
    problems = check.listing_problems(read=lambda n: '\n'.join(lines) if n == name else check.read_listing(n))
    assert problems == [f'{key[0]}:{key[1]} in {name} changed']


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_20.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_20.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("            row = self.w(0xD6E6) * 0xAE ", "            row = self.w(0xD6E6) * 0xAD "),
    ("            row = self.w(0xD6E6) * 0xAE ", "            row = self.w(0xD6E6) * 0xAF "),
    ("        self.push(self.dx, self.ax, SS, BP + buffer, 0)", "        self.push(self.ax, self.dx, SS, BP + buffer, 0)"),
    ("        self.push(self.dx, self.ax, SS, BP + buffer, 0)", "        self.push(self.dx, self.ax, SS, BP + buffer, 1)"),
    ("        di, _es, ax, dx = (self.stack.pop() for _ in range(4))", "        di, _es, ax, dx = (self.stack.pop() for _ in range(3))"),
    ("        di, _es, ax, dx = (self.stack.pop() for _ in range(4))", "        dx, ax, _es, di = (self.stack.pop() for _ in range(4))"),
    ("        return self.local(di - BP + dx) & ax != 0", "        return self.local(di - BP + dx) | ax != 0"),
    ("        return self.local(di - BP + dx) & ax != 0", "        return self.local(di - BP) & ax != 0"),
    ("        return self.local(di - BP + dx) & ax != 0", "        return self.local(di - BP + dx) & (ax >> 8) != 0"),
    ("            where = self.w(0xDD5C) + self.b(0x0CDB) * 0xA0 + 0xFF62", "            where = self.w(0xDD5C) + self.b(0x0CDB) * 0xA0 + 0xFF61"),
    ("            where = self.w(0xDD5C) + self.b(0x0CDB) * 0xA0 + 0xFF62", "            where = self.w(0xDD5C) + self.b(0x0CDB) * 0xA1 + 0xFF62"),
    ("        first = self.member(self.b(0xD6E6), -0x26)", "        first = self.member(self.b(0xD6E4), -0x26)"),
    ("        second = not first and self.member(self.b(0xD6E4), -0x46)", "        second = not first and self.member(self.b(0xD6E6), -0x46)"),
    ("        second = not first and self.member(self.b(0xD6E4), -0x46)", "        second = self.member(self.b(0xD6E4), -0x46)"),
    ("        second = not first and self.member(self.b(0xD6E4), -0x46)", "        second = not first and self.member(self.b(0xD6E4), -0x26)"),
    ("        self.frame[-2] = 0 if second else 1\n        while True:", "        self.frame[-2] = 1 if second else 0\n        while True:"),
    ("        self.frame[-2] = 0 if second else 1\n        while True:", "        self.frame[-2] = 0 if first else 1\n        while True:"),
    ("        if arg & 0xFF != 0:\n            self.copy(0xDD58, 0xDD60)", "        if arg & 0xFF == 0:\n            self.copy(0xDD58, 0xDD60)"),
    ("            self.copy(0xDD58, 0xDD60)\n        self.call('164F')", "            self.copy(0xDD60, 0xDD58)\n        self.call('164F')"),
    ("        self.frame[-5] = 3", "        self.frame[-5] = 2"),
    ("            self.frame[-4] = self.b(0xD6E4 + 2 * side)", "            self.frame[-4] = self.b(0xD6E4 + side)"),
    ("self.copy(0xD096 if self.b(0x0D18) != 0 else 0xD092, 0xD08E)", "self.copy(0xD092 if self.b(0x0D18) != 0 else 0xD096, 0xD08E)"),
    ("self.copy(0xD096 if self.b(0x0D18) != 0 else 0xD092, 0xD08E)", "self.copy(0xD096 if self.b(0x0D18) != 0 else 0xD092, 0xD090)"),
    ("            self.push(self.local(-4), 0)\n            self.call('9702')", "            self.push(0, self.local(-4))\n            self.call('9702')"),
    ("            for target in (0x132E, 0x25CC):", "            for target in (0x25CC, 0x132E):"),
    ("                self.push(DS, target, DS, 0xDD5C)", "                self.push(DS, target, DS, 0xDD5E)"),
    ("            for k in (0, 1):\n                self.push(self.w(0xD6E4 + 2 * k), self.b(0x0CDC + k), 3)", "            for k in (0, 1):\n                self.push(self.w(0xD6E4 + 2 * k), self.b(0x0CDC + k), 2)"),
    ("self.push(self.w(0xD6E4 + 2 * k), self.b(0x0CDC + k), 3)", "self.push(self.w(0xD6E4 + 2 * k), self.b(0x0CDB + k), 3)"),
    ("            self.push(self.local(-4), 1, 1)\n            self.call('0EE3')", "            self.push(self.local(-4), 1, 0)\n            self.call('0EE3')"),
    ("high = row >> 8", "high = 0"),
    ("high = row >> 8", "high = row & 0xFF"),
    ("at = (row + 3 * self.bank[0] - 0xB1) & 0xFFFF", "at = (row + 2 * self.bank[0] - 0xB1) & 0xFFFF"),
    ("at = (row + 3 * self.bank[0] - 0xB1) & 0xFFFF", "at = (row + 3 * self.bank[0] - 0xB0) & 0xFFFF"),
    ("at = (row + 3 * self.bank[0] - 0xB1) & 0xFFFF", "at = (row + 3 * self.bank[0] - 0xB1) & 0xFFFE"),
    ("self.push(7, SS, BP - 0x106, high << 8 | self.table[at], high << 8 | self.bank[0])", "self.push(7, SS, BP - 0x106, high << 8 | self.bank[0], high << 8 | self.table[at])"),
    ("self.push(7, SS, BP - 0x106,", "self.push(6, SS, BP - 0x106,"),
    ("            self.push(3, 2, DS, 0xDD5C)", "            self.push(2, 3, DS, 0xDD5C)"),
    ("            self.push(SS, BP - 0x106, self.local(-2))", "            self.push(SS, BP - 0x106, self.local(-4))"),
    ("            self.push(0, self.ax)\n            self.call('07C9')", "            self.push(1, self.ax)\n            self.call('07C9')"),
    ("            self.push(0xA, 0x12, DS, 0xDD5C)", "            self.push(0x12, 0xA, DS, 0xDD5C)"),
    ("self.push(self.w(0xD6E4 + 2 * (1 if side == 0 else 0)), self.b(0x0CD8), 3)", "self.push(self.w(0xD6E4 + 2 * (1 if side != 0 else 0)), self.b(0x0CD8), 3)"),
    ("self.push(self.w(0xD6E4 + 2 * (1 if side == 0 else 0)), self.b(0x0CD8), 3)", "self.push(self.w(0xD6E4 + 2 * (1 if side == 0 else 0)), self.b(0x0CD9), 3)"),
    ("            if self.ax & 0xFF != 0:\n                where", "            if self.ax & 0xFF == 0:\n                where"),
    ("self.push(self.w(0xDD5E), where, 0xC, 0x11)", "self.push(self.w(0xDD5C), where, 0xC, 0x11)"),
    ("self.push(self.w(0xDD5E), where, 0xC, 0x11)", "self.push(self.w(0xDD5E), where, 0x11, 0xC)"),
    ("            if self.b(0xDD56) != 0:", "            if self.b(0xDD56) == 0:"),
    ("self.push(0xE, CS, 0xD5CC, 0x11, 3, DS, 0xDD5C)", "self.push(0xE, CS, 0xD5CD, 0x11, 3, DS, 0xDD5C)"),
    ("self.push(0xE, CS, 0xD5CC, 0x11, 3, DS, 0xDD5C)", "self.push(0xE, DS, 0xD5CC, 0x11, 3, DS, 0xDD5C)"),
    ("            self.push(self.b(0x0CD7 + self.local(-5)), 2, 0x11)", "            self.push(self.b(0x0CD7 + self.local(-2)), 2, 0x11)"),
    ("            self.push(self.b(0x0CD7 + self.local(-5)), 2, 0x11)", "            self.push(self.b(0x0CD8 + self.local(-5)), 2, 0x11)"),
    ("            self.push(SS, BP - 5, 4)", "            self.push(SS, BP - 5, 3)"),
    ("            self.push(SS, BP - 5, 4)", "            self.push(SS, BP - 4, 4)"),
    ("self.frame[-1] = key == 1 and self.b(0x0D18) != 0", "self.frame[-1] = key == 1 or self.b(0x0D18) != 0"),
    ("self.frame[-1] = key == 1 and self.b(0x0D18) != 0", "self.frame[-1] = key == 2 and self.b(0x0D18) != 0"),
    ("            if key == 0xD:\n                self.call('3108')", "            if key == 0xC:\n                self.call('3108')"),
    ("                self.push(key)\n                self.call('1986')", "                self.push(self.local(-5))\n                self.call('1986')"),
    ("                if self.ax & 0xFF == 0x54 and self.leave_here():", "                if self.ax & 0xFF == 0x53 and self.leave_here():"),
    ("                if self.ax & 0xFF == 0x54 and self.leave_here():", "                if self.ax & 0xFF == 0x54 or self.leave_here():"),
    ("                elif key == 0x20:\n                    self.push(BP)", "                elif key == 0x21:\n                    self.push(BP)"),
    ("                    self.push(BP)\n                    self.call('D1DD')", "                    self.push(BP - 2)\n                    self.call('D1DD')"),
    ("                elif key == 2:\n                    choice", "                elif key == 1:\n                    choice"),
    ("                    if choice == 1:\n                        self.frame[-2] = 1 if self.local(-2) == 0 else 0", "                    if choice == 1:\n                        self.frame[-2] = 0 if self.local(-2) == 0 else 1"),
    ("                    elif choice == 2:\n                        self.push(1, 0)", "                    elif choice == 2:\n                        self.push(0, 1)"),
    ("                    elif choice == 3:\n                        self.frame[-1] = True", "                    elif choice == 3:\n                        self.frame[-1] = False"),
    ("                    elif choice == 4:", "                    elif choice == 5:"),
    ("            if self.local(-1) == 0:\n                continue", "            if self.local(-1) != 0:\n                continue"),
    ("            self.push(BP)\n            self.call('D29E')\n            if self.ax & 0xFF == 0:", "            self.push(BP)\n            self.call('D29E')\n            if self.ax & 0xFF != 0:"),
    ("            if self.ax & 0xFF == 0:\n                continue\n            break", "            if self.ax == 0:\n                continue\n            break"),
    ("        if self.b(0x0D18) != 0:\n            self.copy(0xDD60, 0xDD58)", "        if self.b(0x0D18) == 0:\n            self.copy(0xDD60, 0xDD58)"),
    ("            self.copy(0xDD60, 0xDD58)", "            self.copy(0xDD58, 0xDD60)"),
    ("        self.setb(0x0D18, 1)", "        self.setb(0x0D18, 0)"),
    ("        for a in (0xDCBA, 0xDCBB):", "        for a in (0xDCBB, 0xDCBA):"),
    ("        self.call('0E1F', 0x100 | element, 0x20)", "        self.call('0E1F', 0x100 | element, 0x21)"),
    ("        self.call('0E1F', 0x100 | element, 0x20)", "        self.call('0E1F', element, 0x20)"),
    ("        if self.ax & 0xFF == 0:\n            return False", "        if self.ax & 0xFF != 0:\n            return False"),
    ("        self.push(self.local(-4))\n        self.call('966F')", "        self.push(self.local(-5))\n        self.call('966F')"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert first_difference(check, mutated_model(old, new), SMALL) != []


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['cases'][0]['calls'].append([0])
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
