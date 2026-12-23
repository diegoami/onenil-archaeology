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


LIST, MENU, BID = CHECK.latest('list'), CHECK.latest('menu'), CHECK.latest('bid')


def line25(record, state):
    return [CHECK.grid_of(record, n)['text'][24].strip('■ ') for _, _, n in record['states'][state]['shots']]


@pytest.mark.parametrize('record, state, text', [
    (LIST, 'S, sell: yes', 'PLAYER A has been placed on the transfer market : hit any key'),
    (LIST, 'F, a trialist', "You can't sack trialists : hit any key"),
    (LIST, 'F, fire: yes', 'It will cost you 4720. Ok? (Y/N)'),
    (LIST, 'U, a listed player, the chairman refuses', "Your chairman won't let you : hit any key"),
    (LIST, 'N, a player under 18', 'PLAYER A is not 18 yet : hit any key'),
    (LIST, 'r, the details', 'Goalkeepers cannot be repositioned : hit any key'),
    (MENU, 'play, ten players', 'MADE UP TOWN has insufficient players : hit any key'),
    (MENU, 'play, no goalkeeper', 'MADE UP TOWN has no goalkeeper : hit any key'),
    (MENU, 'play, an injured player in the eleven',
     'MADE UP TOWN has an ineligible player in the first team : hit any key'),
])
def test_team_messages(record, state, text):
    assert text in line25(record, state)


@pytest.mark.parametrize('state, marks', [
    ('the player screen, its eight items', 'x√√x√√√√'), ('the player screen, an outfield player', '√√√x√√√√'),
    ('the player screen, listed', 'x√x√√√√√'), ('the player screen, on trial', 'x√√x√√x√'),
    ('the player screen, under 18', 'xxxx√x√√'), ('the player screen, injured', 'x√√x√√√√'),
])
def test_item_marks(state, marks):
    screens = [CHECK.grid_of(LIST, n)['text'] for _, _, n in LIST['states'][state]['shots']]
    text = next(t for t in screens if 'Continue' in t[19])
    assert ''.join(text[r][76] for r in (5, 7, 9, 11, 13, 15, 17, 19)) == marks


@pytest.mark.parametrize('state, text', [
    ('a full squad', 'You have a full squad : hit any key'),
    ('enough players', 'Your chairman thinks you have enough players : hit any key'),
    ('the player does not want to join', "RIVAL C doesn't want to join you : hit any key"),
    ('the money is not there', "Your chairman won't release the money : hit any key"),
    ('from another manager: yes', 'Do you accept, SAM SAMPLE? (Y/N)'),
])
def test_bid_messages(state, text):
    assert text in line25(BID, state)


def test_the_bid_screen():
    shots = BID['states']['the offer and its keys']['shots']
    text = CHECK.grid_of(BID, shots[0][2])['text']
    assert [text[r][55:80].strip() for r in (5, 6, 20, 24)] == ['MAKE YOUR', 'OFFER', '\x11┘-make offer', 'ESC-GIVE UP']
    assert ''.join(text[11][c] for c in (65, 67, 69, 70, 71, 73, 75)) == '130,000'
    assert any(t.startswith('BID REFUSED : try again') for t in line25(BID, 'an offer refused'))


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
