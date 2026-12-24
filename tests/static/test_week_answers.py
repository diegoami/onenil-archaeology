"""T672 / F667: the week's questions answered the other way. The claims hold on the committed records, and each wrong
rule, value or record is refused."""
import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t672_check', ROOT / 'runs/T672/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORDS = check.load()


def test_the_claims_hold():
    assert check.problems(RECORDS) == []


WRONG_RULES = {
    'the offer must be above the demand': ('accepts', lambda o, d: o > d),
    'any offer is taken': ('accepts', lambda o, d: True),
    'Up lowers the wage': ('up_keys', (6, 7)),
    'Down does nothing': ('down_keys', ()),
    'Escape keeps the player': ('esc_releases', False),
    'the squad is left as it was': ('halve', lambda b: b),
    'the squad is quartered': ('halve', lambda b: max(1, b // 4)),
    'the squad is halved rounding up': ('halve', lambda b: max(1, (check.signed(b) + 1) // 2)),
    'the contract counts 52 weeks': ('weeks_per_year', 52),
    'the fee is a year of wage': ('fee_weeks', 58),
    'a refused job stays on offer': ('offer_cleared_on_no', False),
}


@pytest.mark.parametrize('name', WRONG_RULES)
def test_a_wrong_rule_is_refused(name):
    key, wrong = WRONG_RULES[name]
    assert check.problems(RECORDS, rules={**check.RULES, key: wrong})


def claim(key, new):
    return lambda c: c.__setitem__(key, new)


def entry(key, name, new):
    return lambda c: c[key].__setitem__(name, new)


WRONG_CLAIMS = {
    'the release draws': entry('weeks', 'trial-escape', ('weeks-r0001', [23016, 22636])),
    'the job costs no draw': entry('offer', 'move_draws', 0),
    'the club is not changed': entry('offer', 'new', 130),
    'the funds are kept': entry('offer', 'funds', 855508),
    'the proposed wage signs the second youth': entry('boxes', 'keep-no', (3872, 58, 58, 58)),
    'another demand': entry('boxes', 'trial-low', (3532, 73, 63, 63)),
    'another wage for the code': entry('wages', 73, 146),
    'a one-year contract': claim('contract', (58, 58, 5800)),
    'the answers leave one week': claim('same_images', [('trial-proposed', 'trial-other')]),
    'the dialog asks no length': entry('draws', ('keep-yes', 1), [(6, '1B55:49F4'), (6, '1B55:49FC'), (3, '0AB9:C227')]),
}


@pytest.mark.parametrize('name', WRONG_CLAIMS)
def test_a_wrong_claim_is_refused(name):
    claims = copy.deepcopy(check.CLAIMS)
    WRONG_CLAIMS[name](claims)
    assert check.problems(RECORDS, claims)


def tamper(change):
    records = copy.deepcopy(RECORDS)
    change(records['weeks-r0001']['scenarios'], records['weeks-r0002']['scenarios'])
    return records


def week(records, name, number=0):
    return records[name]['weeks'][number]


TAMPERED = {
    'a key is dropped': lambda a, b: week(a, 'trial-other')['keys'].pop(),
    'the box writes money': lambda a, b: week(a, 'trial-proposed')['questions'][0]['written']['first-wait to returned']
    .append(['finance', 0, 58, 0, 1]),
    'the release leaves the count': lambda a, b: week(a, 'trial-escape')['questions'][0]['written']['returned to slot-done']
    .pop(-3),
    'no is moved': lambda a, b: week(a, 'offer-no')['questions'][0]['written']['answered to moved']
    .append(['DS:DCBA', 0, 0, 130, 122]),
    'the arm starts elsewhere': lambda a, b: a['trial-low'].__setitem__('start_image_sha256', '0' * 64),
    'the refused youth signs': lambda a, b: week(b, 'keep-no', 1)['questions'][0]['values'].__setitem__('keep_answer', 1),
    'the first plan was asked': lambda a, b: week(a, 'keep-no', 1)['questions'].append({}),
}


@pytest.mark.parametrize('name', TAMPERED)
def test_a_changed_record_is_refused(name):
    assert check.problems(tamper(TAMPERED[name]))


def moved(records):
    return records['offer-yes']['weeks'][0]['questions'][0]


# each builds a record that gives game text away: a value in a name, or the screen line of a team repair
NAMES_AS_VALUES = {
    'a surname byte': lambda a: moved(a)['written']['answered to moved'].append(['[DS:DCCC]', 0, 1947, 1, 2]),
    'a staff initial': lambda a: moved(a)['written']['answered to moved'].append(['[DS:DCD4]', 0, 177, 1, 2]),
    'a player initial': lambda a: a['trial-escape']['visit']['changes'].append(['[DS:D7AA]', 0, 3532, 1, 2]),
    'a best player initial': lambda a: moved(a)['written']['answered to moved'].append(['best', 129, 32, 1, 2]),
    'a transfer log initial': lambda a: moved(a)['written']['answered to moved'].append(['[DS:DCE2]', 0, 18, 1, 2]),
    'values beside the digests':
        lambda a: moved(a)['written_text']['answered to moved'][2].__setitem__('after', [1, 2, 3]),
    'bytes for a digest':
        lambda a: moved(a)['written_text']['answered to moved'][2].__setitem__('sha256_after', '41 42 43'),
    'the screen line':
        lambda a: a['offer-no']['weeks'][0]['team_selections'][0].__setitem__('refusal', 'a line naming a club'),
}


@pytest.mark.parametrize('name', NAMES_AS_VALUES)
def test_a_record_with_values_in_a_name_is_refused(name):
    records = tamper(lambda a, b: NAMES_AS_VALUES[name](a))
    assert check.text_problems(records)
    assert check.problems(records)


def test_the_committed_records_hold_no_name():
    assert check.text_problems(RECORDS) == []


def test_the_recorder_splits_names_from_values():
    spec = importlib.util.spec_from_file_location('t672_observe', ROOT / 'runs/T672/observe.py')
    observe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(observe)
    size = sum(n for _, n in observe.save.BLOCKS)
    a = bytearray(size)
    b = bytearray(size)
    places = [('[DS:DCCC]', 11 * 7 + 1), ('[DS:DCD4]', 7), ('[DS:D7AA]', 9), ('[DS:DCC0]', 46 + 38),
              ('[DS:DCE2]', 0x233A + 18), ('[DS:DCC0]', 46 + 33), ('[DS:DCD0]', 7)]
    for block, offset in places:
        b[observe.OFFSETS[block][0] + offset] = 77
    rows, text = observe.split(bytes(a), bytes(b))
    assert [(r[0], r[1], r[2]) for r in rows] == [('best', 1, 33), ('[DS:DCD0]', 0, 7)]
    assert [(e['block'], e['offset'], e['length']) for e in text] == [
        ('[DS:DCC0]', 84, 1), ('[DS:DCD4]', 7, 1), ('[DS:DCCC]', 77, 11), ('[DS:D7AA]', 9, 1),
        ('[DS:DCE2]', 0x233A + 18, 1)]
    assert not check.text_problems({'made': {'scenarios': {'s': {'visit': {'changes': rows, 'changes_text': text},
                                                                 'weeks': []}}}})


def test_the_halving_model():
    # the run's squad holds 2 ... 26, so the floor of one and the signed reading rest on the listing (F255) only
    assert [check.halved(b) for b in (0, 1, 2, 23, 127, 128, 255)] == [1, 1, 1, 11, 63, 1, 1]


def test_the_wage_box_model():
    assert check.box(58, 62, [2, 32, 5, 5, 5, 5, 2, 32], check.RULES) == ([[58, 62], [62, 62]], 62,
                                                                         [58, 58, 59, 60, 61, 62])
    assert check.box(73, 73, [1], check.RULES) == ([], None, [73])
    assert check.step(255, 5, check.RULES) == 1 and check.step(1, 6, check.RULES) == 255
    with pytest.raises(ValueError):
        check.box(58, 62, [2, 32], check.RULES)
