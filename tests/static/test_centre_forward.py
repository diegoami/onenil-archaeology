"""T497 (F492): how the scorer of a goal is chosen: the listing, the rule against DD02's machine code with the real scorer table, the census record."""
import importlib.util
import json
import resource
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t497_check", ROOT / "runs/T497/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())
CENSUS = json.loads(check.CENSUS.read_text())


def mutated_model(old, new):
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    mod.__file__ = str(check.HERE / 'model.py')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


def test_the_listing_holds_the_routine_and_every_cited_instruction():
    assert check.listing_problems() == []


def test_a_changed_routine_is_found():
    key = ('0AB9', 'DD02')
    name = check.PINS[key][0]
    lines = check.read_listing(name).splitlines()
    head = next(i for i, l in enumerate(lines) if l.startswith('; ---- routine 0AB9:DD02'))
    body = next(i for i in range(head + 1, len(lines)) if lines[i][:4].isalnum() and lines[i][4:6] == '  ')
    lines[body] = lines[body][:6] + ('00' if lines[body][6:8] != '00' else '01') + lines[body][8:]
    problems = check.listing_problems(read=lambda n: '\n'.join(lines) if n == name else check.read_listing(n))
    assert problems == [f'0AB9:DD02 in {name} changed']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_scorer_table_gives_the_slots_two_to_eleven_and_never_the_first():
    weights = {int(k): v for k, v in RECORD['slot_weights'].items()}
    assert weights == {2: 1, 3: 1, 4: 1, 5: 2, 6: 2, 7: 2, 8: 3, 9: 6, 10: 6, 11: 6}
    assert 1 not in weights and sum(weights.values()) == 30


def test_every_draw_names_the_slot_of_the_table_for_both_sides():
    for case in RECORD['cases']:
        if len(case['draws']) == 1:
            assert case['slots'] == [RECORD['table_bytes_1_to_30'][case['draws'][0] - 1]]


def test_the_machine_code_has_no_test_of_the_scoring_clubs_manager():
    # the goal path's routines carry no call of the human-club test 1B55:0E7A (nor a read of DS:DCBA / DCBB) between the draw and the goal call
    text = check.read_listing('seg_0AB9_21.asm')
    lines = [l for l in text.splitlines() if l[:4].isalnum() and l[4:6] == '  ']
    body = [l for l in lines if 0xDE32 <= int(l[:4], 16) <= 0xDF18]
    assert body and not any('0xdcba' in l or '0xdcbb' in l or '0e7a' in l.lower() for l in body)


MUTANTS = [
    ('slots.append(table[draw])', 'slots.append(table[draw - 1])'),
    ('slots.append(table[draw])', 'slots.append(table[draw + 1])'),
    ('slots.append(table[draw])', 'slots.append(table[draw] + 1)'),
    ('        if not queue.pop(0):                   # accepted\n            break', '        queue.pop(0)'),
    ('        if not queue.pop(0):                   # accepted\n            break', '        if queue.pop(0):\n            break'),
    ("side = 1 if club == 3 else 0", "side = 1 if club == 2 else 0"),
    ("[side, 11 if side else 9]", "[side, 9 if side else 11]"),
    ("[side, 11 if side else 9]", "[1 - side, 11 if side else 9]"),
]


def _mutant_cap(old_limit):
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
    resource.setrlimit(resource.RLIMIT_AS, (_mutant_cap(old_limit), old_limit[1]))
    try:
        found = check.comparison_problems(model=mutated_model(old, new)) != []
    except (MemoryError, IndexError, ValueError):
        found = True
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found


def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['cases'][0]['slots'] = [1]
    assert check.record_problems(record) != []


def test_the_census_holds_and_a_changed_one_is_found():
    assert check.census_problems() == []
    census = json.loads(json.dumps(CENSUS))
    census['human']['slot']['10'][1] += 1
    assert check.census_problems(census) != []
    census = json.loads(json.dumps(CENSUS))
    census['computer']['slot'].pop('11')
    assert check.census_problems(census) != []


def test_the_census_says_the_human_forward_scores_like_the_computers():
    # the human club's players of the first position 12 (the centre forward) have goals in the corpus; no human player has been moved (the current and first position agree)
    assert CENSUS['human']['first']['12'][1] > 0
    assert CENSUS['human']['moved'].get('1', [0, 0]) == [0, 0]


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
