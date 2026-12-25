"""T707: what each screen remembers between two visits (runs/T707). The cited instructions, the static cells and the four runs hold; a wrong claim is refused."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t707_check', ROOT / 'runs/T707/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)

RECORD = json.loads(check.RECORD.read_text())


def test_the_cited_instructions_cells_runs_and_finding_hold():
    assert check.cited_problems() == []
    assert check.saved_problems() == []
    assert check.run_problems(RECORD) == []
    assert check.finding_problems((ROOT / 'findings/F700.md').read_text()) == []


def test_a_wrong_instruction_is_refused():
    wrong = [('0AB9', 'CCB2', 'C6067E0302', 'squad bar := 2')]
    assert check.cited_problems(wrong)


def test_a_saved_cell_is_not_static():
    assert check.saved_problems([(0xD936, 1)])


def test_a_record_where_the_own_list_keeps_its_bar_is_refused():
    changed = copy.deepcopy(RECORD)
    next(s for s in changed['steps'] if s['after'] == 'own list opened again')['squad_037E'] = 5
    assert check.run_problems(changed) == ['the record does not show: the own list opens at 8']


def test_a_finding_that_drops_a_cell_is_refused():
    text = (ROOT / 'findings/F700.md').read_text().replace('037E', '')
    assert check.finding_problems(text) == ['F700 does not name DS:037E']
