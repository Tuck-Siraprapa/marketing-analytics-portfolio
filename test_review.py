import csv
import concurrent.futures
import secrets
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from api import create
from workflow import CASES, FILES, LOTS, REPLAY, Conflict, Desk, compare_capacity, read_recorded_choice


class FlowTests(unittest.TestCase):
    def setUp(self):
        self.desk = Desk()

    def tearDown(self):
        self.desk.close()

    def test_short_delivery_has_source_pages(self):
        v = self.desk.start("LOT-01")
        self.assertEqual([x["page"] for x in v["evidence"]], [1, 1, 1])
        self.assertEqual([x["tb"] for x in v["evidence"]], [128, 128, 96])
        self.assertEqual(v["result"]["delta_tb"], -32)
        self.assertEqual(v["pending"]["allowed"], ["refer"])

    def test_unknown_capacity_is_not_zero(self):
        v = self.desk.start("LOT-02")
        self.assertIsNone(v["evidence"][2]["tb"])
        self.assertEqual(v["result"]["finding"], "missing value")
        self.assertEqual(v["pending"]["desk"], "procurement owner")

    def test_match_still_pauses(self):
        v = self.desk.start("LOT-03")
        self.assertEqual(v["status"], "paused")
        self.assertNotIn("decision", v)
        self.assertEqual(v["pending"]["allowed"], ["approve", "refer"])

    def test_bid_below_minimum(self):
        self.assertFalse(compare_capacity.invoke({"minimum": 128, "offered": 64, "received": 64})["eligible"])

    def test_overage_requires_review(self):
        self.assertFalse(compare_capacity.invoke({"minimum": 64, "offered": 64, "received": 128})["eligible"])

    def test_no_source_check_no_decision(self):
        k = self.desk.start("LOT-03")["id"]
        with self.assertRaises(Conflict):
            self.desk.finish(k, "approve", False)
        self.assertEqual(self.desk.read(k)["status"], "paused")

    def test_blocked_approval_keeps_evidence(self):
        for code in ("LOT-01", "LOT-02", "en-01", "th-08"):
            v = self.desk.start(code)
            with self.assertRaises(Conflict):
                self.desk.finish(v["id"], "approve", True)
            self.assertEqual(self.desk.read(v["id"]), v)

    def test_no_double_decision(self):
        key = self.desk.start("LOT-03")["id"]
        self.desk.finish(key, "approve", True)
        with self.assertRaises(Conflict):
            self.desk.finish(key, "refer", True)

    def test_two_competing_reviewers(self):
        key = self.desk.start("LOT-03")["id"]
        def submit(choice):
            try:
                return self.desk.finish(key, choice, True)["status"]
            except Conflict:
                return "conflict"
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(submit, ["approve","refer"]), ["recorded","conflict"])

    def test_restart_does_not_repeat_tools(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.db"
            with Desk(path) as first:
                v = first.start("LOT-01")
            with Desk(path) as second:
                self.assertEqual(second.read(v["id"]), v)
                out = second.finish(v["id"], "refer", True)
                self.assertEqual(len(out["trace"]), 5)
                self.assertEqual(out["status"], "recorded")
                self.assertEqual(v["trace"], out["trace"][:-1])

    def test_isolation(self):
        one, two = [self.desk.start("th-01") for i in range(2)]
        self.desk.finish(one["id"], "approve", True)
        self.assertEqual(self.desk.read(two["id"])["status"], "paused")

    def test_unknown_fixture(self):
        with self.assertRaises(KeyError):
            self.desk.start("unlisted")

    def test_no_scoring_label_in_tools(self):
        for code in REPLAY:
            self.assertEqual(set(read_recorded_choice.invoke({"case":code})), {"selected", "checked", "language"})

    def test_all_paired_outputs(self):
        with (FILES.parent / "evidence/public_decisions.csv").open() as f:
            pairs = list(csv.DictReader(f))
        scores = dict(before=0, after=0, blocked=0, avoidable=0, first=0, last=0, th=0, en=0)
        self.assertEqual(len(pairs), 24)
        for r in pairs:
            for lang in ("th", "en"):
                v = self.desk.start(f"{lang}-{int(r['pair']):02d}")
                old = v["evidence"][0]["selected"]
                new = v["evidence"][0]["checked"]
                label = r["expected"]
                self.assertEqual((old,new), (r[lang+"_lookup"],r[lang+"_checked"]))
                self.assertEqual(v["pending"]["desk"], "policy owner" if new=="refer" else "reviewer")
                scores["before"] += old==label
                scores["after"] += new==label
                scores[lang] += new==label
                scores["blocked"] += old!=label and new==label=="refer"
                scores["avoidable"] += label!="refer" and new=="refer"
                scores["first"] += old=="refer"
                scores["last"] += new=="refer"
        self.assertEqual(scores,dict(before=31,after=45,blocked=17,avoidable=3,first=7,last=27,th=23,en=22))


class ServiceTests(unittest.TestCase):
    def setUp(self):
        token = secrets.token_hex(24)
        self.auth = {"Authorization":"Bearer "+token}
        self.client = TestClient(create(token))
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)

    def test_unauthenticated(self):
        self.assertEqual(self.client.post("/cases/LOT-01").status_code,401)
        self.assertEqual(self.client.get("/reviews/unknown").status_code,401)
        self.assertEqual(self.client.post("/reviews/unknown",json={"action":"approve","read_source":True}).status_code,401)

    def test_unknown_case(self):
        self.assertEqual(self.client.post("/cases/other",headers=self.auth).status_code,404)

    def test_review_round_trip(self):
        self.client.headers.update(self.auth)
        v = self.client.post("/cases/LOT-03").json()
        address = "/reviews/" + v["id"]
        self.assertEqual(self.client.get(address).json()["status"],"paused")
        self.assertEqual(self.client.post(address,json={"action":"approve","read_source":"yes"}).status_code,422)
        good = {"action":"approve","read_source":True}
        self.assertEqual(self.client.post(address,json=good).json()["decision"],"approve")
        self.assertEqual(self.client.post(address,json=good).status_code,409)

    def test_service_disagreement_requires_referral(self):
        self.client.headers.update(self.auth)
        v = self.client.post("/cases/LOT-01").json()
        self.assertEqual(self.client.post("/reviews/"+v["id"],json={"action":"approve","read_source":True}).status_code,409)
