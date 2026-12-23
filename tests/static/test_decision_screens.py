"""T629 (F624): the decision screens' record, the texts the finding quotes, and that the checker sees a changed screen."""
import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t629_check_under_test', ROOT / 'runs/T629/check.py')
CHECK = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CHECK)
CONTRACT = CHECK.latest('contract')


def message(state):
    """The status-line texts shown while the state's keys were taken at a message."""
    found = []
    for _, caller, number in CONTRACT['states'][state]['shots']:
        if caller.startswith('24BC'):
            found.append(CHECK.grid_of(CONTRACT, number)['text'][24].strip())
    return found


def test_record_is_drawn_again():
    assert CHECK.problems() == []


@pytest.mark.parametrize('state, text', [
    ('accepted', 'CONTRACT ACCEPTED : hit any key'),
    ('refused, not enough money', 'REJECTED: not enough money offered : hit any key'),
    ('refused, internationals demanded', 'REJECTED: internationals demanded : hit any key'),
    ('refused, the money is not there', "Your chairman won't release the money : hit any key"),
    ('under 18', 'BOB TESTER is not 18 yet : hit any key'),
    ('own player who wants to leave', 'REJECTED: BOB TESTER wants to leave : hit any key'),
])
def test_refusal_texts(state, text):
    assert message(state)[0] == text


def test_the_panel():
    first = CHECK.grid_of(CONTRACT, CONTRACT['states']['steps']['shots'][0][2])['text']
    assert first[1][56:].strip('│ ') == 'PLAYER CONTRACT'
    assert [first[r][57:79].strip() for r in (5, 6, 8, 11, 12, 14, 17)] == [
        'Length', '1,2,3,4 years', 'Wage', 'Allow internationals', 'yes/no', 'Signing on fee', 'OFFER CONTRACT']
    assert CONTRACT['states']['steps']['al'] == 0


def test_the_two_end_screens():
    def panel(state):
        shots = CONTRACT['states'][state]['shots']
        grid = CHECK.grid_of(CONTRACT, shots[-1][2])
        return [grid['text'][r][57:79].strip() for r in (17, 18, 19)] + [grid['text'][24].strip()]

    assert panel('accepted') == ['CONTRACT DISCUSSIONS', 'HAVE ENDED IN', 'AGREEMENT....', 'press any key']
    assert panel('rounds used up') == ['CONTRACT DISCUSSIONS', 'HAVE ENDED IN', 'DISAGREEMENT.', 'press any key']
    assert len(message('rounds used up')) == 3


def test_a_changed_screen_is_found():
    record = copy.deepcopy(CONTRACT)
    number = record['states']['steps']['shots'][0][2]
    record['rows'][record['screens'][number][1]][0] = ' ' * 80
    assert any('rows' in line for line in CHECK.differences(record, CONTRACT))


def test_a_changed_listing_byte_is_found():
    # BBE2's `push 0xa` at BCBC: the row the wage is printed on
    fresh = CHECK.draw('contract', states=['steps'], patches=[(0x0AB9 * 16 + 0xBCBD, b'\x0b')])
    record = dict(CONTRACT, states={'steps': CONTRACT['states']['steps']})
    assert CHECK.differences(record, fresh)
