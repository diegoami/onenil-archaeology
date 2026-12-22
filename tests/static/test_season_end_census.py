"""T519 (F514): the season end and season 2's weeks 1-4: the records' internal consistency (no capture needed)."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t519_check", ROOT / "runs/T519/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_records_pass():
    assert check.record_problems() == []


def test_a_changed_record_is_refused():
    recs = check.records()
    for change in ({'draws': recs[1]['draws'] + 1}, {'start_image_sha256': '0' * 64}, {'new_sites_against_f426': []}, {'week_after': 5}):
        bad = [dict(r) for r in recs]
        bad[1].update(change)
        assert check.record_problems(bad), change


def test_the_ageing_pass_draws_in_pairs_and_the_scoring_draws_97():
    call2 = check.records()[1]
    s = call2['sites']
    assert s['1B55:54EB'] + s['1B55:54FB'] == s['06E8:31AB'] == 3037
    assert s['01EF:265B'] + s['01EF:2740'] + s['01EF:278B'] == 97 and s['01EF:265B'] == 16
