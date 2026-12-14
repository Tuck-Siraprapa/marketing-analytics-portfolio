"""Check the repair gate, retrieval and recorded replay."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import unittest

from compare import report
from context_search import evaluate, retrieve
from repair import INITIAL, ORIGINAL, candidate, check, run, step


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.start = check(INITIAL)

    def test_actual_mutant_reproduces_the_control(self):
        expected = json.loads(json.dumps(report()["seeded_controls"]))
        self.assertEqual(self.start, expected)

    def test_replay_resolves_all_four_failures(self):
        with redirect_stdout(io.StringIO()):
            steps = run()
        self.assertEqual([s["matched"] for s in steps], [28, 29, 30])
        self.assertEqual(sum(len(s["resolved"]) for s in steps), 4)
        restored = {**INITIAL, **{s["edit"]["site"]: s["edit"]["value"] for s in steps}}
        clean = Path(__file__).with_name("translated.py").read_text(encoding="utf-8")
        self.assertEqual(candidate(restored), clean)

    def test_reject_an_edit_that_breaks_a_passing_case(self):
        with self.assertRaisesRegex(ValueError, "regresses"):
            step(INITIAL, self.start, {"site": "tier", "value": "<="})

    def test_reject_unchanged_results(self):
        with self.assertRaisesRegex(ValueError, "no progress"):
            step(INITIAL, self.start, {"site": "posting", "value": "return"})

    def test_reject_unlisted_edit(self):
        with self.assertRaisesRegex(ValueError, "listed edit"):
            step(ORIGINAL, self.start, {"site": "tier", "value": "="})

    def test_retrieval_reports_misses(self):
        self.assertIsNone(retrieve("unrelated vocabulary"))
        rows = evaluate()
        self.assertEqual(len(rows), 12)
        self.assertEqual([i for i, row in enumerate(rows) if row["expected"] != row["first"]],
                         [0, 1])
