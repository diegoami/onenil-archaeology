"""T160: the oracle's refusals (runtime/emul/oracle.py). Needs the private start state; skips without."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
START = ROOT / ".cache" / "states" / "T04" / "T04-load-r0001.sav"
SAVE = ROOT / ".cache" / "One-Nil96" / "SAVE1.1-0"


@unittest.skipUnless(START.exists() and SAVE.exists(), "the private start state and save are not in .cache")
class OracleTests(unittest.TestCase):
    def setUp(self):
        import oracle
        self.oracle = oracle
        self.save = SAVE.read_bytes()

    def test_a_save_of_another_size_is_refused(self):
        with self.assertRaises(ValueError):
            self.oracle.Oracle(self.save[:-1])

    def test_a_save_naming_another_league_file_is_refused(self):
        other = bytearray(self.save)
        other[0] ^= 0xFF
        with self.assertRaises(ValueError):
            self.oracle.Oracle(bytes(other))

    def test_the_injected_save_reads_back(self):
        o = self.oracle.Oracle(self.save)
        self.assertEqual(o.image(), self.save)


if __name__ == "__main__":
    unittest.main()
