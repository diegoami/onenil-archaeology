"""Review #377, issue #385: the call-up rule is rating > 180 + random(100) with random(n) = 1..n
(F175), so a rating of 181 can never be called and the checker's threshold is 181."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True      # a same-size edit within a second would otherwise load a stale .pyc
spec = importlib.util.spec_from_file_location("t162_check", ROOT / "runs/T162/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_threshold_is_181():
    assert check.CALLUP_MIN == 181


def test_a_rating_of_181_is_never_called_and_182_has_probability_one_in_a_hundred():
    base = {"humans": set(), "flagged": [], "club_of": {}, "lists_empty": True, "week": 6}
    # P(no call-up) over one computer-club candidate = 1 - (rating - 181)/100
    f181 = dict(base, candidates={1: (10, 181)})
    f182 = dict(base, candidates={1: (10, 182)})
    f281 = dict(base, candidates={1: (10, 281)})
    assert check.ai_zero_probability(f181) == 1.0
    assert abs(check.ai_zero_probability(f182) - 0.99) < 1e-12
    assert check.ai_zero_probability(f281) < 1e-9          # certain from 281 up
