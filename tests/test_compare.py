import sys
import tempfile
import unittest
from pathlib import Path
from codeopt.__main__ import compare


def variant(name, code):
    return {"name": name, "argv": [sys.executable, "-c", code]}


class ComparisonTests(unittest.TestCase):
    def run_variants(self, *variants):
        with tempfile.TemporaryDirectory() as d:
            return compare({"variants": list(variants), "repeats": 3, "warmups": 0}, Path(d))

    def test_equivalent_output_records_all_samples(self):
        result = self.run_variants(variant("reference", "print(42)"),
                                   variant("candidate", "print(6*7)"))
        self.assertEqual(result["status"], "output_match")
        self.assertEqual(len(result["results"]["candidate"]["samples_ns"]), 3)

    def test_incorrect_candidate_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "output mismatch"):
            self.run_variants(variant("reference", "print(42)"),
                              variant("wrong", "print(43)"))

    def test_nonzero_exit_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "command failed"):
            self.run_variants(variant("reference", "print(42)"),
                              variant("broken", "raise SystemExit(7)"))

    def test_empty_output_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "nonempty result"):
            self.run_variants(variant("reference", "pass"), variant("other", "pass"))


if __name__ == "__main__":
    unittest.main()
