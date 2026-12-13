"""Regression checks for fixed decisions and additional boundary cases."""
import tempfile
import unittest
from pathlib import Path

from evaluate import COLUMNS, Decision, load_decisions, summarize


class RecordedResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load_decisions()
        cls.stats = summarize(cls.rows)

    def test_24_matched_pairs(self):
        for language in ("th", "en"):
            self.assertEqual({r.pair for r in self.rows if r.language == language},
                             set(range(1, 25)))
        self.assertEqual(len(self.rows), 48)

    def test_12_required_referrals_per_language(self):
        for language in ("th", "en"):
            self.assertEqual(sum(d.expected == "refer" for d in self.rows
                                 if d.language == language), 12)

    def test_correct_decisions_include_required_referrals(self):
        self.assertEqual(self.stats["lookup"]["correct"], 31)
        self.assertEqual(self.stats["checked"]["correct"], 45)

    def test_all_unsupported_drafts_withheld(self):
        self.assertEqual(self.stats["lookup"]["unsupported"], 17)
        self.assertEqual(self.stats["checked"]["unsupported"], 0)

    def test_false_block_denominator_is_initially_valid_drafts(self):
        self.assertEqual(self.stats["valid_withheld"], 3)
        self.assertEqual(self.stats["valid_drafts"], 24)
        self.assertEqual(self.stats["false_block_rate"], 0.125)

    def test_remaining_errors_by_language(self):
        for lang, count in (("th", 1), ("en", 2)):
            post = summarize(r for r in self.rows if r.language == lang)["checked"]
            self.assertEqual(post["unnecessary_referrals"], count)
            self.assertEqual(post["correct"], 24 - count)


class BoundaryCases(unittest.TestCase):
    def parse(self, *lines):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "example.csv"
            path.write_text(",".join(COLUMNS) + "\n" + "\n".join(lines), encoding="utf-8")
            return load_decisions(path)

    def test_duplicate_pair(self):
        row = "1,R1,R1,R1,R1,R1"
        with self.assertRaisesRegex(ValueError, "unique"):
            self.parse(row, row)

    def test_missing_translation(self):
        with self.assertRaisesRegex(ValueError, "Missing"):
            self.parse("1,R1,R1,R1,,")

    def test_check_cannot_replace_a_clause(self):
        with self.assertRaisesRegex(ValueError, "changed"):
            self.parse("1,R1,R1,R2,R1,R1")

    def test_check_cannot_reverse_a_referral(self):
        with self.assertRaisesRegex(ValueError, "introduced"):
            self.parse("1,refer,refer,R1,refer,refer")

    def test_wrong_clause_is_not_a_valid_draft(self):
        result = summarize([Decision(1, "th", "B1", "T2", "refer")])
        self.assertEqual(result["lookup"]["wrong_clause"], 1)
        self.assertEqual(result["checked"]["unnecessary_referrals"], 1)
        self.assertEqual(result["valid_withheld"], 0)
        self.assertIsNone(result["false_block_rate"])

    def test_empty_sample(self):
        with self.assertRaisesRegex(ValueError, "No observations"):
            self.parse()


if __name__ == "__main__":
    unittest.main()
