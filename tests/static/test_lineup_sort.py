"""T391 (F386): the lineup sort `0AB9:164F` of the watched engine: the listing, the call sites, the rules against the machine code, the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t391_check", ROOT / "runs/T391/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


def test_the_listing_matches_its_pins_and_the_call_sites_are_the_stated_ones():
    assert check.listing_problems() == []
    assert check.caller_problems() == []
    assert check.caller_problems({'13B8': (r'call 0x(?:ffff)?13b8\b', [('seg_0AB9_02.asm', '0000')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("total += state['p8'][pid][4]", "total += state['p8'][pid][5]"),
    ("if values['avail'].pop(0) & 0xFF == 0:\n                total", "if values['avail'].pop(0) & 0xFF != 0:\n                total"),
    ("((total // 22) + 1)", "((total // 21) + 1)"),
    ("((total // 22) + 1)", "(total // 22)"),
    ("0xD12A + 2 * int(side == 0)", "0xD12A + 2 * int(side != 0)"),
    ("key[k] = 0xE if", "key[k] = 0xD if"),
    ("else state['p8'][pid][6]", "else state['p8'][pid][5]"),
    ("for i in range(1, 11):", "for i in range(1, 10):"),
    ("for j in range(i + 1, 12):", "for j in range(i + 1, 11):"),
    ("if key[j] >= key[i]:", "if key[j] > key[i]:"),
    ("if key[j] >= key[i]:", "if key[j] <= key[i]:"),
    ("rec[2 * i - 2:2 * i], rec[2 * j - 2:2 * j] = bytes(rec[2 * j - 2:2 * j]), bytes(rec[2 * i - 2:2 * i])", "rec[2 * i - 2:2 * i], rec[2 * j - 2:2 * j] = bytes(rec[2 * j - 2:2 * j]), bytes(rec[2 * j - 2:2 * j])"),
    ("key[i], key[j] = key[j], key[i]", "key[i], key[j] = key[j], key[j]"),
    ("a, b = (ENTRY + 0x19 * (base + i)) & 0xFFFF, (ENTRY + 0x19 * (base + j)) & 0xFFFF", "a, b = (ENTRY + 0x19 * (base + i)) & 0xFFFF, (ENTRY + 0x19 * (base + j + 1)) & 0xFFFF"),
    ("data[a:a + 0x19], data[b:b + 0x19] =", "data[a:a + 0x18], data[b:b + 0x18] ="),
    ("(0xD146 + 0x28 * side + 2 * i)", "(0xD146 + 0x27 * side + 2 * i)"),
    ("(0xD197 + 0x14 * side + i)", "(0xD197 + 0x13 * side + i)"),
    ("data[a], data[b] = data[b], data[a]", "data[a], data[b] = data[b], data[b]"),
    ("for cell in (0xD09F, 0xD0A0):", "for cell in (0xD09F,):"),
    ("for cell in (0xD09F, 0xD0A0):", "for cell in (0xD0A0,):"),
    ("if data[cell] == (base + j) & 0xFF:\n                        data[cell] = (base + i) & 0xFF", "if data[cell] == (base + j) & 0xFF:\n                        data[cell] = (base + j) & 0xFF"),
    ("elif data[cell] == (base + i) & 0xFF:", "elif data[cell] == (base + i + 1) & 0xFF:"),
    ("for k in range(base + 1, base + 12):", "for k in range(base + 1, base + 11):"),
    ("events.append(('place', (k, (ENTRY + 0x19 * k) & 0xFFFF)))", "events.append(('place', (k, (ENTRY + 0x19 * (k + 1)) & 0xFFFF)))"),
    ("events += [('marks', ()), ('call3bb', ()), ('call1539', ()), ('call3155', ()), ('call21d7', ())]", "events += [('call3bb', ()), ('marks', ()), ('call1539', ()), ('call3155', ()), ('call21d7', ())]"),
    ("data[0xCD14:0xCD16] = bytes(2)", "data[0xCD14:0xCD16] = bytes([1, 0])"),
    ("data[0xCE27:0xCE29] = bytes(2)", "data[0xCE27:0xCE28] = bytes(1)"),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'sort/1' and rec['cases'] == 400
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['cases'] += 1
    assert check.record_problems(bad)
