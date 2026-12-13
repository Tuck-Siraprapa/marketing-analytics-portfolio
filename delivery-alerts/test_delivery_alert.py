"""Run with python3 -m unittest -v from this directory."""
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from delivery_alert import EXAMPLE, local_time, rank, read_orders, report

SOURCE = Path(__file__).with_name("orders.csv")
AT = local_time(EXAMPLE)
ORDERS = read_orders(SOURCE)
BY_ID = {o.key: o for o in ORDERS}


class AlertTests(TestCase):
    def test_three_policies_and_reconciliation(self):
        counts, queue = rank(ORDERS, AT)
        self.assertEqual((counts["overdue"], counts["past_grace"], len(queue)), (7, 3, 5))
        self.assertEqual(counts["urgent"], 3)
        self.assertEqual(counts["waiting"] + len(queue), counts["overdue"])
        self.assertEqual(sum(counts[k] for k in ("future", "canceled", "collected", "not_due", "overdue")), 10)

    def test_ranking_rescues_short_delay(self):
        _, queue = rank(ORDERS, AT)
        self.assertEqual([r["order_id"] for r in queue], ["D104", "D207", "D315", "D411", "D512"])
        self.assertEqual(queue[0]["hours_past_handoff"], 3)
        self.assertEqual(queue, rank(list(reversed(ORDERS)), AT)[1])

    def test_grace_is_strict(self):
        self.assertFalse(rank([BY_ID["D733"]], AT)[1])
        self.assertTrue(rank([BY_ID["D733"]], AT + timedelta(seconds=1))[1])
        self.assertEqual(len(rank(ORDERS, AT, 0)[1]), 7)

    def test_handoff_at_cutoff_is_on_time(self):
        self.assertFalse(rank([replace(BY_ID["D104"], due=AT)], AT)[1])

    def test_pickup_and_cancellation_at_cutoff(self):
        for field in ("pickup", "canceled"):
            row = replace(BY_ID["D104"], **{field: AT})
            self.assertFalse(rank([row], AT)[1])

    def test_future_events_cannot_hide_a_current_risk(self):
        for field in ("pickup", "canceled"):
            row = replace(BY_ID["D104"], **{field: AT + timedelta(minutes=1)})
            self.assertEqual(len(rank([row], AT)[1]), 1)

    def test_order_must_exist_at_cutoff(self):
        tally, queue = rank(ORDERS, AT - timedelta(days=8))
        self.assertEqual(tally["future"], 10)
        self.assertFalse(queue)

    def test_offset_and_missing_zone(self):
        self.assertEqual(local_time("2026-12-13T02:00+00:00"), AT)
        with self.assertRaises(ValueError):
            local_time("2026-12-13T09:00")

    def test_overdue_promise(self):
        item = rank([BY_ID["D104"]], AT + timedelta(days=1))[1][0]
        self.assertEqual(item["action"], "Escalate missed promise")

    def test_invalid_inputs(self):
        rows = SOURCE.read_text().splitlines()
        for data in ([rows[0]], [*rows, rows[1]], [rows[0], rows[1].replace("D411", "")],
                     [rows[0], rows[1].replace("2026-12-16", "2026-12-09")]):
            with self.subTest(data=data), TemporaryDirectory() as temp:
                source = Path(temp) / "orders.csv"
                source.write_text("\n".join(data))
                with self.assertRaises(ValueError):
                    read_orders(source)
        with self.assertRaises(ValueError):
            rank(ORDERS, AT, -1)

    def test_same_snapshot_is_repeatable(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            def run():
                report(ORDERS, AT, 24, folder)
                return {f.name: f.read_bytes() for f in folder.iterdir()}
            first = run()
            self.assertEqual(first, run())
            self.assertEqual(set(first), {"report.md", "queue.csv", "alert.txt"})
            self.assertIn(b"D104 first", first["alert.txt"])

    def test_empty_queue_replaces_earlier_results(self):
        with TemporaryDirectory() as temp:
            report(ORDERS, AT, 24, temp)
            note = report([BY_ID["D902"]], AT, 24, temp)
            self.assertIn("No orders", note)
            self.assertEqual(len((Path(temp) / "queue.csv").read_text().splitlines()), 1)
