"""T489 (F484): the 14 routines of the Turbo Pascal screen unit `245A` (and the halt `245A:0000`): the listing, the tables, the rule against the
routines' machine code, the record."""
import importlib.util
import json
import random
import resource
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t489_check", ROOT / "runs/T489/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    cases = []
    for seed, count in check.FUZZ:
        rng = random.Random(seed)
        cases += [check.random_case(rng) for _ in range(count)]
    return cases + [named[1:] for named in check.NAMED if not named[0].startswith(check.BIG)] + check.boundary_cases()


SMALL = small_cases()


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    mod.__file__ = str(check.HERE / 'model.py')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing and the tables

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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_03.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_03.asm']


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
    ('DS_SEG, UNIT = 0x2864, 0x245A', 'DS_SEG, UNIT = 0x2864, 0x245B'),
    ('TICK, VIDEO = 0x6C, 0x87', 'TICK, VIDEO = 0x6C, 0x86'),
    ('LEFT, RIGHT, BOTTOM, ATTRIBUTE, BREAK, KEY, MODE = 0xDE0E, 0xDE10, 0xDE11, 0xDE0C, 0xDE18, 0xDE17, 0xDE06', 'LEFT, RIGHT, BOTTOM, ATTRIBUTE, BREAK, KEY, MODE = 0xDE0E, 0xDE10, 0xDE11, 0xDE0D, 0xDE18, 0xDE17, 0xDE06'),
    ('LEFT, RIGHT, BOTTOM, ATTRIBUTE, BREAK, KEY, MODE = 0xDE0E, 0xDE10, 0xDE11, 0xDE0C, 0xDE18, 0xDE17, 0xDE06', 'LEFT, RIGHT, BOTTOM, ATTRIBUTE, BREAK, KEY, MODE = 0xDE0E, 0xDE10, 0xDE12, 0xDE0C, 0xDE18, 0xDE17, 0xDE06'),
    ('LEFT, RIGHT, BOTTOM, ATTRIBUTE, BREAK, KEY, MODE = 0xDE0E, 0xDE10, 0xDE11, 0xDE0C, 0xDE18, 0xDE17, 0xDE06', 'LEFT, RIGHT, BOTTOM, ATTRIBUTE, BREAK, KEY, MODE = 0xDE0E, 0xDE10, 0xDE11, 0xDE0C, 0xDE17, 0xDE18, 0xDE06'),
    ("    def c503(self):\n        self.set('ah', 3)", "    def c503(self):\n        self.set('ah', 2)"),
    ("    def c50a(self):\n        self.set('ah', 2)", "    def c50a(self):\n        self.set('ah', 3)"),
    ("        self.set('dh', self.get('dh') + 1)\n        if self.get('dh') <= self.ds[BOTTOM]:", "        self.set('dh', self.get('dh') + 1)\n        if self.get('dh') < self.ds[BOTTOM]:"),
    ("        self.set('dh', self.get('dh') - 1)\n        saved = r['cx'], r['dx']", "        saved = r['cx'], r['dx']"),
    ("        r['ax'] = 0x601\n", "        r['ax'] = 0x602\n"),
    ("        r['cx'] = self.word(LEFT)\n        r['dx'] = self.word(RIGHT)", "        r['cx'] = self.word(RIGHT)\n        r['dx'] = self.word(LEFT)"),
    ("        r['cx'], r['dx'] = saved\n\n    def c489", "        pass\n\n    def c489"),
    ("        if char == 7:\n            self.set('ah', 0xE)", "        if char == 7:\n            self.set('ah', 0xF)"),
    ("            if self.get('dl') != self.ds[LEFT]:\n                self.set('dl', self.get('dl') - 1)", "            if self.get('dl') == self.ds[LEFT]:\n                self.set('dl', self.get('dl') - 1)"),
    ("        elif char == 0xD:\n            self.set('dl', self.ds[LEFT])", "        elif char == 0xD:\n            self.set('dl', 0)"),
    ("            self.set('bl', self.ds[ATTRIBUTE])\n            self.set('bh', 0)\n            r['cx'] = 1", "            self.set('bl', 7)\n            self.set('bh', 0)\n            r['cx'] = 1"),
    ("            r['cx'] = 1\n            kept = r['dx']", "            r['cx'] = 2\n            kept = r['dx']"),
    ("            self.set('dl', self.get('dl') + 1)\n            if self.get('dl') > self.ds[RIGHT]:", "            self.set('dl', self.get('dl') + 1)\n            if self.get('dl') >= self.ds[RIGHT]:"),
    ("        self.c50a()\n        r['bx'], r['cx'], r['dx'], r['es'] = saved[:4]", "        r['bx'], r['cx'], r['dx'], r['es'] = saved[:4]"),
    ("        r['bx'], r['cx'], r['dx'], r['es'] = saved[:4]", "        r['bx'], r['cx'], r['es'] = saved[0], saved[1], saved[3]"),
    ("        self.set('al', 0xD)\n        self.c489()\n        self.set('al', 0xA)", "        self.set('al', 0xA)\n        self.c489()\n        self.set('al', 0xD)"),
    ("        self.calls.append(('0116', 0xFF))", "        self.calls.append(('0116', 0))"),
    ("        self.ds[BREAK] = 0\n        while True:", "        while True:"),
    ("            self.interrupt(0x16)\n            if self.zf:\n                break", "            self.interrupt(0x16)\n            if not self.zf:\n                break"),
    ("        self.set('al', 0x5E)\n        self.c489()\n        self.set('al', 0x43)", "        self.set('al', 0x43)\n        self.c489()\n        self.set('al', 0x43)"),
    ("        self.set('al', self.ds[KEY])\n        self.ds[KEY] = 0", "        self.set('al', self.ds[KEY])"),
    ("                self.ds[KEY] = self.get('ah')", "                self.ds[KEY] = self.get('al')"),
    ("                if self.get('ah') == 0:\n                    self.set('al', 3)", "                if self.get('ah') == 0:\n                    self.set('al', 4)"),
    ("            self.set('dl', 0x18)\n            if self.get('al') <= 3:", "            self.set('dl', 0x19)\n            if self.get('al') <= 3:"),
    ("            if self.get('al') <= 3:\n                self.set('cl', 1)", "            if self.get('al') < 3:\n                self.set('cl', 1)"),
    ("        self.set('ah', 1 if self.get('dh') > 0x18 else 0)", "        self.set('ah', 1 if self.get('dh') >= 0x18 else 0)"),
    ("        self.set('dl', self.get('ah') - 1)", "        self.set('dl', self.get('ah'))"),
    ("        self.bios[VIDEO] &= 0xFE\n", "        self.bios[VIDEO] &= 0xFD\n"),
    ("        if self.get('al') != 7 and self.get('al') >= 4:", "        if self.get('al') != 7 and self.get('al') >= 5:"),
    ("        if self.get('dl') != 0x2A:\n            return", "        if self.get('dl') != 0x29:\n            return"),
    ("        self.bios[VIDEO] |= 1\n", "        self.bios[VIDEO] |= 2\n"),
    ("        if self.get('al') != 7 and self.get('al') > 3:\n", "        if self.get('al') != 7 and self.get('al') > 4:\n"),
    ("        self.set('al', self.get('ah') & 0x7F)", "        self.set('al', self.get('ah') & 0x77)"),
    ("        self.ds[0xDE16] = self.ds[ATTRIBUTE] = self.get('al')", "        self.ds[0xDE16] = self.get('al')"),
    ("        r['cx'] = 0x37\n", "        r['cx'] = 0x36\n"),
    ("        r['dx'], r['ax'] = 0x138, 0x251B\n", "        r['dx'], r['ax'] = 0x138, 0x2519\n"),
    ("        self.interrupt(0x21, UNIT)", "        self.interrupt(0x21, DS_SEG)"),
    ("        self.put(m, offset + 2, 0xD7B0)", "        self.put(m, offset + 2, 0xD7B1)"),
    ("        self.put(m, offset + 0x10, 0x367)", "        self.put(m, offset + 0x10, 0x368)"),
    ("        self.put(m, offset + 0xE, segment)", "        self.put(m, offset + 0xE, DS_SEG)"),
    ("        r['dx'] = (w(offset + 4) - 2) & 0xFFFF", "        r['dx'] = (w(offset + 4) - 1) & 0xFFFF"),
    ("            if key in (8, 0x13):", "            if key in (8, 0x12):"),
    ("            if key in (0x1B, 1):", "            if key in (0x1B, 2):"),
    ("            elif key == 6:\n                self.copy()", "            elif key == 5:\n                self.copy()"),
    ("            elif key >= 0x20 and r['bx'] != r['dx']:", "            elif key >= 0x20 and r['bx'] < r['dx'] - 1:"),
    ("            elif key == 0xD:\n                self.c482()\n                self.put(m, base + r['bx'], 0x0A0D)", "            elif key == 0xD:\n                self.c482()\n                self.put(m, base + r['bx'], 0x0D0A)"),
    ("r['si'] = max(r['si'], r['bx'])", "r['si'] = r['bx']"),
    ("        self.put(m, offset + 0xA, r['bx'])", "        self.put(m, offset + 0x8, r['bx'])"),
    ("            self.set('al', 8)\n            self.c489()\n            self.set('al', 0x20)\n            self.c489()\n            self.set('al', 8)\n            self.c489()", "            self.set('al', 8)\n            self.c489()\n            self.set('al', 8)\n            self.c489()"),
    ("            if self.get('al') < 0x20:\n                break", "            if self.get('al') < 0x21:\n                break"),
]


def _mutant_cap(old_limit):
    """The address-space cap for one mutant: 6 GiB above what the process already maps (the tests before it in a CI chunk can leave it large), never above the limits already set."""
    size = 0
    with open('/proc/self/status') as status:
        for line in status:
            if line.startswith('VmSize:'):
                size = int(line.split()[1]) * 1024
    cap = size + (6 << 30)
    for limit in old_limit:
        if limit != resource.RLIM_INFINITY:
            cap = min(cap, limit)
    return cap



@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (_mutant_cap(old_limit), old_limit[1]))      # a wrong reading may never end the loop: the model grows without bound and fails with MemoryError
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []
    except MemoryError:                     # a runaway mutant: the rule is found wrong (the real rule stays far below the cap)
        found = True
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['cases'][0]['popped'] += 2
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
