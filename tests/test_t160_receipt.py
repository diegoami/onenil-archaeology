"""Review #377, issue #386: T160's public check validates the committed JSONL without .cache."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t160_receipt", ROOT / "runs/T160/receipt.py")
receipt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(receipt)
IDENTITY = ("saves/interrupted-week-file/SAVE1.1-0", "saves/league-one-verified/SAVE1.1-0")


def rows():
    text = (ROOT / "runs/T160/chain-r0001.jsonl").read_text()
    return copy.deepcopy([json.loads(ln) for ln in text.splitlines() if ln.strip()])


class chain:                                  # the call shape the tests use
    IDENTITY = IDENTITY
    receipt_errors = staticmethod(lambda lines: receipt.receipt_errors(lines, IDENTITY))


def test_the_committed_receipt_is_valid():
    assert len(rows()) == 15
    assert chain.receipt_errors(rows()) == []


def test_a_flipped_verdict_is_refused():
    r = rows()
    i = next(i for i, x in enumerate(r) if x["verdict"] == "differs")
    r[i]["verdict"] = "identical"                     # its digests say otherwise
    assert any("contradicts" in e for e in chain.receipt_errors(r))


def test_a_stopped_pair_with_blocks_is_refused():
    r = rows()
    i = next(i for i, x in enumerate(r) if x["verdict"] == "stopped")
    r[i]["differing_blocks"] = [{"block": "[DS:D7BA]"}]
    assert chain.receipt_errors(r)


def test_a_last_week_that_is_not_the_final_state_is_refused():
    r = rows()
    i = next(i for i, x in enumerate(r) if x["verdict"] == "differs")
    r[i]["weeks"][-1]["image_sha256"] = "0" * 64
    assert chain.receipt_errors(r)


def test_a_missing_identity_pair_is_refused():
    r = [x for x in rows() if (x["from"], x["to"]) != chain.IDENTITY]
    assert "the identity pair is not recorded identical" in chain.receipt_errors(r)


def test_the_identity_pair_is_the_one_chain_py_replays():
    src = (ROOT / "runs/T160/chain.py").read_text()
    assert f"IDENTITY = ('{IDENTITY[0]}', '{IDENTITY[1]}')" in src
