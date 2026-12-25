"""T709: the word 1AE2 leaves unwritten (runs/T709, F701). The cited instructions, the 22 callers, the records' words and the finding's counts hold; a wrong claim is refused."""
import copy
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t709_check', ROOT / 'runs/T709/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)

DOCS = check.records()


def first(docs, game, ret):
    return next(h for h in docs[game]['hits'] if h['from'] == ret)


def test_the_listing_records_and_finding_hold():
    assert check.problems() == []


def test_a_wrong_instruction_and_a_missing_caller_are_refused():
    assert check.listing_problems(cited={'1B34': '8346FC21'})
    assert check.listing_problems(returns=check.RETURNS[:-1])


def test_a_word_off_the_rule_is_refused():
    changed = {'m06': copy.deepcopy(DOCS['m06'])}
    first(changed, 'm06', '37D1')['value'] ^= 1
    assert any('is not the rule' in p for p in check.record_problems(changed))


def test_a_second_entry_of_41f8_without_cs_is_refused():
    changed = copy.deepcopy(DOCS)
    first(changed, 'm06', '41F8')['value'] = 3
    assert [p for p in check.record_problems(changed) if 'is not CS' in p]


def test_a_finding_without_a_row_or_with_another_count_is_refused():
    text = check.FINDING.read_text()
    assert check.finding_problems(text.replace('| `82DA` |', '| `82DB` |'), DOCS)
    assert check.finding_problems(text.replace('m06 367/367', 'm06 366/367'), DOCS)


def test_another_writer_of_way_a_is_refused():
    doc = check.json.loads((check.HERE / 'writers-m93-e0287-r0001.json').read_text())
    doc['last_writes'][-1]['at'] = '24BC:09AC'
    assert check.writer_problems(doc)


def test_another_word_at_delay_0_is_refused():
    doc = check.json.loads((check.HERE / 'delay0-m93-r0001.json').read_text())
    doc['value'] = 0x3E70
    assert check.delay0_problems(doc)
