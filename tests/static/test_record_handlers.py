"""T271 (F266): eleven per-record routines of the match engine (`0AB9:561E`, `56EE`, `5728`, `5B52`, `5BC2`, `5C48`, `5CA1`, `5D1F`, `5DA3`, `5E09`, `5EB3`): the listing, the rule against the
routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t271_check", ROOT / "runs/T271/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng) for _ in range(160)] + [named[1:] for named in check.NAMED] + check.boundary_cases()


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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_09.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_09.asm']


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
    ("self.setrw(8, self.rw(0xA))\n        self.rec[0xD]", "self.setrw(8, self.rw(0xC))\n        self.rec[0xD]"),
    ("self.b(0xAAA + self.rows[(self.rw(0xE) << 3 & 0xFFFF) + 6])", "self.b(0xAAA + self.rows[(self.rw(0xE) << 3 & 0xFFFF) + 5])"),
    ("self.b(0xAAA + self.rows[(self.rw(0xE) << 3 & 0xFFFF) + 6])", "self.b(0xAAA + self.rows[(self.rw(0xE) << 2 & 0xFFFF) + 6])"),
    ("self.setrb(9, self.rec[9] + self.rec[0xD])", "self.setrb(9, self.rec[9] - self.rec[0xD])"),
    ("self.setrw(8, self.stub('1F5E', self.rw(8), *PTR))", "self.setrw(8, self.stub('1F5E', self.rw(0xA), *PTR))"),
    ("if self.rec[7] == self.b(SLOTS + s8(self.stub('1CD6'))) + 0xB:", "if self.rec[7] == (self.b(SLOTS + s8(self.stub('1CD6'))) + 0xB) & 0xFF:"),
    ("if self.rec[7] == self.b(SLOTS + s8(self.stub('1CD6'))) + 0xB:", "if self.rec[7] == self.b(SLOTS + s8(self.stub('1CD6'))) + 0xA:"),
    ("self.stub('1F5E', self.w(0xABA), *PTR)", "self.stub('1F5E', self.w(0xAB8), *PTR)"),
    ("self.stub('1F5E', self.w(0xAB8), *PTR)", "self.stub('1F5E', self.w(0xABC), *PTR)"),
    ("if self.b(FREE) == 0 and self.stub('1F99', *PTR) & 0xFF != 0:", "if self.b(FREE) == 0 and self.stub('1F99', *PTR) != 0:"),
    ("if self.b(FREE) == 0 and self.stub('1F99', *PTR) & 0xFF != 0:", "if self.b(FREE) != 0 and self.stub('1F99', *PTR) & 0xFF != 0:"),
    ("                self.rec[0x13] = 2\n", "                self.rec[0x13] = 3\n"),
    ("self.setb(0xCF53, 0)\n                self.stub('1DB7', 0x31)", "self.setb(0xCF53, 1)\n                self.stub('1DB7', 0x31)"),
    ("self.stub('1DB7', 0x31)", "self.stub('1DB7', 0x30)"),
    ("            else:\n                self.rec[0x13] = 0\n\n    def r56EE", "            else:\n                self.rec[0x13] = 1\n\n    def r56EE"),
    ("if self.stub('1C1E', 0) & 0xFF != 0:\n            self.setb(TARGET, 0)", "if self.stub('1C1E', 0) != 0:\n            self.setb(TARGET, 0)"),
    ("self.stub('2625', self.stub('1F5E', self.w(0xABC), *PTR), 6, *PTR)", "self.stub('2625', self.stub('1F5E', self.w(0xABC), *PTR), 5, *PTR)"),
    ("self.stub('2625', self.stub('1F5E', self.w(0xABC), *PTR), 6, *PTR)", "self.stub('2625', self.stub('1F5E', self.w(0xABA), *PTR), 6, *PTR)"),
    ("self.stub('01E0', 2)", "self.stub('01E0', 1)"),
    ("self.setb(TARGET, 0)\n            self.stub('2625'", "self.setb(TARGET, 1)\n            self.stub('2625'"),
    ("if self.rw(0) == self.w(0xD32) or self.rw(0) == self.w(0xD2E):", "if self.rw(0) == self.w(0xD32) and self.rw(0) == self.w(0xD2E):"),
    ("if self.rw(0) == self.w(0xD32) or self.rw(0) == self.w(0xD2E):", "if self.rw(0) == self.w(0xD32) or self.rw(0) == self.w(0xD30):"),
    ("            self.setrw(8, self.w(0xD30))\n        if self.stub('1F99'", "            self.setrw(8, self.w(0xD32))\n        if self.stub('1F99'"),
    ("            self.rec[0x13] = 4\n", "            self.rec[0x13] = 2\n"),
    ("self.setrw(0, self.w(0xD32))\n            self.setrw(8, self.rw(0))", "self.setrw(0, self.w(0xD2E))\n            self.setrw(8, self.rw(0))"),
    ("self.setrw(8, self.rw(0))\n            self.stub('6E28', *PTR)", "self.stub('6E28', *PTR)"),
    ("self.stub('2C3D', self.b(SIDES + s8(self.stub('1CBB', *PTR))), *PTR)", "self.stub('2C3D', self.b(SLOTS + s8(self.stub('1CBB', *PTR))), *PTR)"),
    ("self.stub('2C3D', self.b(SIDES + s8(self.stub('1CBB', *PTR))), *PTR)", "self.stub('2C3D', self.b(SIDES + (self.stub('1CBB', *PTR) & 0xFF)), *PTR)"),
    ("            if self.b(FLAG) != 0:\n                self.stub('2C3D'", "            if self.b(FLAG) == 0:\n                self.stub('2C3D'"),
    ("            elif self.rec[0x11] > 0:\n                self.rec[0x11] -= 1\n            else:\n                self.setb(0xCF53, 0)\n                self.stub('1DB7', 0x2A)", "            elif self.rec[0x11] > 1:\n                self.rec[0x11] -= 1\n            else:\n                self.setb(0xCF53, 0)\n                self.stub('1DB7', 0x2A)"),
    ("                self.rec[0x11] -= 1\n            else:\n                self.setb(0xCF53, 0)\n                self.stub('1DB7', 0x2A)", "                self.rec[0x11] -= 2\n            else:\n                self.setb(0xCF53, 0)\n                self.stub('1DB7', 0x2A)"),
    ("self.stub('1DB7', 0x2A)", "self.stub('1DB7', 0x2B)"),
    ("self.setb(FLAG, 1)\n                self.stub('1A38')\n\n    def r5BC2", "self.setb(FLAG, 0)\n                self.stub('1A38')\n\n    def r5BC2"),
    ("        if self.rec[7] == self.b(ACTOR):\n            self.r5B52()", "        if self.rec[7] != self.b(ACTOR):\n            self.r5B52()"),
    ("elif self.b(SIDES + s8(self.stub('1CBB', *PTR))) == self.rec[7]:", "elif self.b(SIDES + s8(self.stub('1CBB', *PTR))) != self.rec[7]:"),
    ("elif self.b(SIDES + s8(self.stub('1CBB', *PTR))) == self.rec[7]:", "elif self.b(SIDES + (self.stub('1CBB', *PTR) & 0xFF)) == self.rec[7]:"),
    ("self.setrb(8, int(s8(self.b(POINTERS)) / 2) + second - first)", "self.setrb(8, int(s8(self.b(POINTERS)) / 2) + first - second)"),
    ("self.setrb(8, int(s8(self.b(POINTERS)) / 2) + second - first)", "self.setrb(8, int(self.b(POINTERS) / 2) + second - first)"),
    ("self.setrb(8, int(s8(self.b(POINTERS)) / 2) + second - first)", "self.setrb(8, s8(self.b(POINTERS)) // 2 + second - first)"),
    ("self.setrb(9, s8(self.b(POINTERS + 1)) + self.stub('076D', 4) * dx)", "self.setrb(9, self.b(POINTERS) + self.stub('076D', 4) * dx)"),
    ("self.setrb(9, s8(self.b(POINTERS + 1)) + self.stub('076D', 4) * dx)", "self.setrb(9, s8(self.b(POINTERS + 1)) + self.stub('076D', 4) + dx)"),
    ("self.stub('076D', 4)", "self.stub('076D', 5)"),
    ("        else:\n            self.stub('3977', *PTR)\n\n    def r5C48", "        else:\n            self.stub('32DA', *PTR)\n\n    def r5C48"),
    ("self.stub('2E53', *PTR)\n                self.stub('1C7E', 5)\n            elif", "self.stub('2C3D', *PTR)\n                self.stub('1C7E', 5)\n            elif"),
    ("self.stub('1DB7', 0x2C)", "self.stub('1DB7', 0x2A)"),
    ("        if self.rec[7] == self.b(ACTOR):\n            self.r5C48()", "        if self.rec[7] == self.b(TARGET):\n            self.r5C48()"),
    ("            if self.rw(0) == self.w(POINT):\n                if self.b(FLAG) != 0:\n                    self.stub('2BC6'", "            if self.rw(0) != self.w(POINT):\n                if self.b(FLAG) != 0:\n                    self.stub('2BC6'"),
    ("elif self.stub('5CC4', 0) & 0xFF != 0:", "elif self.stub('5CC4', 0) & 0xFF == 0:"),
    ("elif self.stub('5CC4', 0) & 0xFF != 0:", "elif self.stub('5CC4', 0) != 0:"),
    ("self.setrb(9, s8(self.stub('1ECC', *PTR)) * -0x25)", "self.setrb(9, s8(self.stub('1ECC', *PTR)) * 0x25)"),
    ("self.setrb(9, s8(self.stub('1ECC', *PTR)) * -0x25)", "self.setrb(9, self.stub('1ECC', *PTR) * -0x24)"),
    ("self.stub('1DB7', 0x2E)", "self.stub('1DB7', 0x2F)"),
    ("                self.setb(TARGET, self.rec[7])\n                self.setrw(8, self.w(POINT))\n\n    def r5DA3", "                self.setb(TARGET, self.rec[7])\n                self.setrw(8, self.w(0xD0A9))\n\n    def r5DA3"),
    ("                self.setb(TARGET, self.rec[7])\n                self.setrw(8, self.w(POINT))\n\n    def r5DA3", "                self.setrw(8, self.w(POINT))\n\n    def r5DA3"),
    ("elif self.stub('0000', self.rec[7]) & 0xFF != 0:\n            self.stub('32DA', *PTR)", "elif self.stub('0000', self.rec[7]) & 0xFF == 0:\n            self.stub('32DA', *PTR)"),
    ("elif self.stub('20F5', self.rw(0), DS, self.actor_record()) & 0xFF != 0:", "elif self.stub('20F5', self.rw(8), DS, self.actor_record()) & 0xFF != 0:"),
    ("elif self.stub('20F5', self.rw(0), DS, self.actor_record()) & 0xFF != 0:", "elif self.stub('20F5', self.rw(0), DS, self.actor_record()) != 0:"),
    ("            self.setrw(8, 0)\n        else:\n            self.stub('3977', *PTR)\n\n    def r5E09", "            self.setrw(8, 1)\n        else:\n            self.stub('3977', *PTR)\n\n    def r5E09"),
    ("self.stub('2CCD', 0x11, 3, *PTR)", "self.stub('2CCD', 0x11, 4, *PTR)"),
    ("self.stub('2CCD', 0x11, 3, *PTR)", "self.stub('2CCD', 0x10, 3, *PTR)"),
    ("elif self.stub('1C1E', 0) & 0xFF != 0:\n                    self.setrb(9", "elif self.stub('1C1E', 0) & 0xFF == 0:\n                    self.setrb(9"),
    ("self.setrb(9, s8(self.stub('1ECC', *PTR)) * 0x18)", "self.setrb(9, s8(self.stub('1ECC', *PTR)) * 0x19)"),
    ("self.stub('1DB7', 0x3C if self.b(FREE) != 0 else 0x2F)", "self.stub('1DB7', 0x3C if self.b(FREE) == 0 else 0x2F)"),
    ("self.stub('1DB7', 0x3C if self.b(FREE) != 0 else 0x2F)", "self.stub('1DB7', 0x3B if self.b(FREE) != 0 else 0x2F)"),
    ("self.stub('00D6', self.bank[2] << 2)", "self.stub('00D6', self.bank[2] << 3)"),
    ("self.stub('00D6', self.bank[2] << 2)", "self.stub('00D6', self.bank[3] << 2)"),
    ("            if self.b(FREE) == 0:\n                if self.stub('0000', self.rec[7]) & 0xFF != 0:", "            if self.b(FREE) != 0:\n                if self.stub('0000', self.rec[7]) & 0xFF != 0:"),
    ("kind = (self.stub('1E9F', *PTR) & 0xFF) * 2", "kind = (self.stub('1E9F', *PTR) & 0xFF) * 1"),
    ("kind = (self.stub('1E9F', *PTR) & 0xFF) * 2", "kind = self.stub('1E9F', *PTR) * 2"),
    ("self.w(0xABA + 0x14 * s8(self.stub('1E4E', *PTR)) + kind)", "self.w(0xABA + 0x13 * s8(self.stub('1E4E', *PTR)) + kind)"),
    ("self.w(0xABA + 0x14 * s8(self.stub('1E4E', *PTR)) + kind)", "self.w(0xABA + 0x14 * (self.stub('1E4E', *PTR) & 0xFF) + kind)"),
    ("self.setrb(9, self.rec[9] * s8(self.stub('1ECC', DS, self.actor_record())))", "self.setrb(9, self.rec[9] * self.stub('1ECC', DS, self.actor_record()) + 1)"),
    ("elif self.stub('1E4E', *PTR) & 0xFF == 0 and self.stub('0000', self.rec[7]) & 0xFF != 0:", "elif self.stub('1E4E', *PTR) & 0xFF == 0 or self.stub('0000', self.rec[7]) & 0xFF != 0:"),
    ("elif self.stub('1E4E', *PTR) & 0xFF == 0 and", "elif self.stub('1E4E', *PTR) == 0 and"),
    ("self.setrw(8, self.w(0xAE6 + 2 * self.rec[7]))", "self.setrw(8, self.w(0xAE6 + self.rec[7]))"),
    ("            if self.stub('1F99', *PTR) & 0xFF != 0:\n                self.rec[0x13] = 0\n", "            if self.stub('1F99', *PTR) & 0xFF != 0:\n                self.rec[0x13] = 1\n"),
    ("            if self.stub('1F99', *PTR) & 0xFF != 0:\n                self.rec[0x13] = 0\n", "            if self.stub('1F99', *PTR) != 0:\n                self.rec[0x13] = 0\n"),
    ("return (RECORDS + RECORD_SIZE * self.b(ACTOR)) & 0xFFFF", "return (RECORDS + RECORD_SIZE * self.b(TARGET)) & 0xFFFF"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []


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
