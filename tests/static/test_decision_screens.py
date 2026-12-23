"""T629 (F624): the decision screens' records: the printed texts, that no stored screen's cell is written out, and that
the checker sees a changed record or listing."""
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
CONTRACT, LIST, MENU, BID = (CHECK.latest(name) for name in ('contract', 'list', 'menu', 'bid'))


def line25(record, state):
    return [CHECK.printed_text(s, 25).strip("■ ") for s in CHECK.captures(record, state)]


@pytest.mark.parametrize('screen', ['contract', 'list', 'menu', 'bid'])
def test_record_is_drawn_again(screen):
    fresh = CHECK.draw(screen)
    assert CHECK.differences(CHECK.latest(screen), CHECK.json.loads(CHECK.json.dumps(fresh))) == []


@pytest.mark.parametrize('screen', ['contract', 'list', 'menu', 'bid'])
def test_no_stored_screen_cell_is_written_out(screen):
    record = CHECK.latest(screen)
    assert len(CHECK.altered_stored_screens(record)) > 100
    assert CHECK.leaks(screen) == []
    for state in record['states']:
        assert set(state) >= {'mask', 'cells', 'screens'} and 'text' not in state
        marked = {(r + 1, c + 1) for r, line in enumerate(state['mask']) for c, mark in enumerate(line) if mark in 'PCA'}
        assert {(row, column) for row, column, _, _ in state['cells']} == marked


def test_a_stored_cell_written_out_is_found(monkeypatch):
    """A record that did write a stored screen's cell as printed: the changed screens show it."""
    record = copy.deepcopy(CONTRACT)
    state = record['states'][0]
    row, column = next((r, c) for r, line in enumerate(state['mask']) for c, mark in enumerate(line) if mark in 'ab')
    state['cells'].append([row + 1, column + 1, 65, 7])
    monkeypatch.setattr(CHECK, 'latest', lambda screen: record)
    fresh_screen = CHECK.ORACLE.split
    monkeypatch.setattr(CHECK.ORACLE, 'split', lambda screen, origin: _with_cell(fresh_screen(screen, origin), screen, row, column))
    assert CHECK.leaks('contract')


def _with_cell(drawn, screen, row, column):
    drawn['cells'].append([row + 1, column + 1, screen[160 * row + 2 * column], 7])
    return drawn


@pytest.mark.parametrize('record, state, text', [
    (CONTRACT, 'accepted', 'CONTRACT ACCEPTED : hit any key'),
    (CONTRACT, 'refused, not enough money', 'REJECTED: not enough money offered : hit any key'),
    (CONTRACT, 'refused, internationals demanded', 'REJECTED: internationals demanded : hit any key'),
    (CONTRACT, 'refused, the money is not there', "Your chairman won't release the money : hit any key"),
    (CONTRACT, 'under 18', 'BOB TESTER is not 18 yet : hit any key'),
    (CONTRACT, 'own player who wants to leave', 'REJECTED: BOB TESTER wants to leave : hit any key'),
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
    (BID, 'a full squad', 'You have a full squad : hit any key'),
    (BID, 'enough players', 'Your chairman thinks you have enough players : hit any key'),
    (BID, 'the player does not want to join', "RIVAL C doesn't want to join you : hit any key"),
    (BID, 'the money is not there', "Your chairman won't release the money : hit any key"),
])
def test_messages(record, state, text):
    assert text in line25(record, state)


def test_the_question_to_another_manager():
    assert any('Do you accept, SAM SAMPLE? (Y/N)' in line for line in line25(BID, 'from another manager: yes'))


def test_the_contract_values():
    first = CHECK.captures(CONTRACT, 'steps')[0]
    assert CHECK.printed_text(first, 10)[55:80].strip() == '236'
    assert [c['cursor_before']['field'] for c in CHECK.captures(CONTRACT, 'steps')] == [1, 2, 3, 4, 5, 4, 3, 2, 1]


@pytest.mark.parametrize('state, marks', [
    ('the player screen, its eight items', 'x√√x√√√√'), ('the player screen, an outfield player', '√√√x√√√√'),
    ('the player screen, listed', 'x√x√√√√√'), ('the player screen, on trial', 'x√√x√√x√'),
    ('the player screen, under 18', 'xxxx√x√√'), ('the player screen, injured', 'x√√x√√√√'),
])
def test_item_marks(state, marks):
    found = [''.join(CHECK.printed_text(s, row)[76] for row in (6, 8, 10, 12, 14, 16, 18, 20))
             for s in CHECK.captures(LIST, state)]
    assert marks in found


def test_a_changed_record_is_found():
    record = copy.deepcopy(CONTRACT)
    record['states'][0]['cells'][0][3] ^= 1
    assert any('cells differs' in line for line in CHECK.differences(record, CONTRACT))


def test_a_changed_listing_byte_is_found():
    # BBE2's `push 0xa` at BCBC: the row the wage is printed on
    fresh = CHECK.draw('contract', states=['steps'], patches=[(0x0AB9 * 16 + 0xBCBD, b'\x0b')])
    record = dict(CONTRACT, states=CHECK.captures(CONTRACT, 'steps'), stored_screens=fresh['stored_screens'])
    assert CHECK.differences(record, CHECK.json.loads(CHECK.json.dumps(fresh)))
