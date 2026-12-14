"""Independent expectations protect against a shared error in both versions."""
import unittest

from compare import (
    AMOUNTS, DELAYS, SEQUENCES, compare, faulty_quote, faulty_reserve, sql_quote,
    sql_reserve, trace,
)
import translated


class MigrationTests(unittest.TestCase):
    def test_reference_discount_cents(self):
        expected = [0, 0, 0, 500, 500, 501, 2500, 5000, 5001, 5002]
        self.assertEqual([sql_quote((n, 0, 0, 0))[0] for n in AMOUNTS], expected)

    def test_reference_cutoffs(self):
        got = [sql_quote((0, *rule))[1] for rule in DELAYS]
        self.assertEqual(got, [0, 0, 0, 0, 0, 1, 1, 0, 0, 0])

    def test_all_scenarios_match(self):
        results = compare()
        self.assertEqual(len({r["case"] for r in results["cases"]}), 30)
        for row in results["cases"]:
            with self.subTest(case=row["case"]):
                self.assertEqual(row["sql"], row["python"])

    def test_seeded_errors_are_detected(self):
        rows = compare(faulty_quote, faulty_reserve)["cases"]
        self.assertEqual({r["case"] for r in rows if not r["match"]},
                         {"discount/50000", "alert/86400/0/0",
                          "stock/failure_retry", "stock/prior_commit"})

    def test_error_message_alone_cannot_prove_rollback(self):
        good = trace(sql_reserve, SEQUENCES["prior_commit"])[-1]
        bad = trace(faulty_reserve, SEQUENCES["prior_commit"])[-1]
        self.assertEqual(good["status"], bad["status"])
        self.assertEqual((good["stock"], bad["stock"]), (8, 5))
        self.assertEqual(good["reservations"], [("X", 2)])

    def test_replay_and_conflict_are_distinct(self):
        for implementation in (sql_reserve, translated.reserve):
            first, second = trace(implementation, SEQUENCES["retry"])
            self.assertEqual(first, second)
            self.assertEqual(first["stock"], 4)
            conflict = trace(implementation, SEQUENCES["conflict"])[-1]
            self.assertEqual((conflict["status"], conflict["stock"]), ("CONFLICT", 7))

    def test_failure_then_retry(self):
        for implementation in (sql_reserve, translated.reserve):
            first, second = trace(implementation, SEQUENCES["failure_retry"])
            self.assertEqual(first, {"status": "POSTING_FAILED", "stock": 10, "reservations": []})
            self.assertEqual(second, {"status": "OK", "stock": 6, "reservations": [("X", 4)]})

    def test_stock_conservation_after_every_command(self):
        for commands in SEQUENCES.values():
            for state in trace(translated.reserve, commands):
                units = sum(qty for _, qty in state["reservations"])
                self.assertGreaterEqual(state["stock"], 0)
                self.assertEqual(state["stock"] + units, 10)


if __name__ == "__main__":
    unittest.main()
