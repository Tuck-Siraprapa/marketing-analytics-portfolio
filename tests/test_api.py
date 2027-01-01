import os
import tempfile
import unittest
from unittest.mock import patch
from hashlib import sha256
from fastapi.testclient import TestClient
import api


class Bench(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(patch.dict(os.environ, SIGNAL_DB=temp.name + "/db"))
        self.enterContext(patch.dict(os.environ, BENCH_PASSWORD="unit-test-only-123"))
        self.c = TestClient(api.app)
        self.c.auth = ("reviewer", os.environ["BENCH_PASSWORD"])
        self.b = api.SAMPLES["burst"]

    def send(self, data):
        return self.c.post(
            "/inspect", content=data, headers={"Content-Type": "text/csv"}
        )

    def reject(self, data, status=422):
        self.assertEqual(self.send(data).status_code, status)
        self.assertEqual(self.c.get("/history").json(), [])

    def test_roundtrip(self):
        for name, data in api.SAMPLES.items():
            self.assertEqual(self.c.get("/sample/" + name).content, data)
            r = self.send(data).json()
            self.assertEqual(r["digest"], sha256(data).hexdigest())
            self.assertEqual(r["name"], name)
            self.assertEqual(len(r["rows"]), 1000)
            self.assertEqual(
                r["rows"][101], list(map(float, data.splitlines()[102].split(b",")[1:]))
            )
            self.assertEqual(r["hz"], 100)

    def test_unknown(self):
        self.assertEqual(self.c.get("/sample/unknown").status_code, 404)

    def test_order(self):
        for n in range(10):
            self.send(self.b)
        rows = self.c.get("/history").json()
        self.assertEqual([r["id"] for r in rows], list(range(10, 2, -1)))
        self.assertEqual(set(rows[0]), {"fixture", "stamp", "id", "digest"})

    def test_storage(self):
        with patch("api.connect", side_effect=api.sqlite3.Error):
            self.assertEqual(self.send(self.b).status_code, 503)

    def test_empty(self):
        self.reject(b"")

    def test_limit(self):
        self.reject(b"x" * 50001, 413)

    def test_type(self):
        self.assertEqual(self.c.post("/inspect", json={}).status_code, 415)

    def test_encoding(self):
        self.reject(b"\xff")

    def test_header(self):
        self.reject(self.b.replace(b"A,B", b"B,A"))

    def test_short(self):
        self.reject(self.b[:-40])

    def test_duplicate(self):
        self.reject(self.b.replace(b"\n10,", b"\n0,", 1))

    def test_gap(self):
        self.reject(self.b.replace(b"\n10,", b"\n15,", 1))

    def test_extra(self):
        self.reject(self.b.replace(b"\n10,", b"\n10,5,", 1))

    def mutate(self, value):
        return self.b.replace(b"\n0,0.000,", b"\n0," + value + b",", 1)

    def test_nan(self):
        self.reject(self.mutate(b"nan"))

    def test_inf(self):
        self.reject(self.mutate(b"inf"))

    def test_missing(self):
        self.reject(self.mutate(b""))

    def test_range(self):
        self.reject(self.mutate(b"41"))

    def test_altered(self):
        changed = self.mutate(b"1.000")
        self.assertEqual(api.parse(changed)[0][0], 1)
        self.reject(changed)

    def test_login(self):
        for endpoint in ("/", "/history", "/sample/burst", "/audit"):
            self.assertEqual(TestClient(api.app).get(endpoint).status_code, 401)
        self.assertEqual(
            self.c.get("/history", auth=("reviewer", "wrong")).status_code, 401
        )
        self.assertEqual(
            TestClient(api.app).post("/inspect", content=self.b).status_code, 401
        )

    def test_unconfigured(self):
        with patch.dict(os.environ, BENCH_PASSWORD=""):
            self.assertEqual(self.c.get("/").status_code, 503)

    def test_audit(self):
        self.send(self.b)
        self.send(b"invalid")
        events = self.c.get("/audit").json()
        self.assertEqual([e["status"] for e in events], [422, 200])
        self.assertTrue(
            all(e["actor"] == "reviewer" and e["action"] == "/inspect" for e in events)
        )
        self.assertNotIn(os.environ["BENCH_PASSWORD"], str(events))

    def test_invalid_edf(self):
        self.assertEqual(
            self.c.post(
                "/inspect", content=b"bad", headers={"Content-Type": "application/edf"}
            ).status_code,
            422,
        )

    def test_reference_edf(self):
        from pathlib import Path

        data = Path("S001R01.edf").read_bytes()
        r = self.c.post(
            "/inspect", content=data, headers={"Content-Type": "application/edf"}
        ).json()
        self.assertEqual(r["hz"], 160)
        self.assertEqual(len(r["rows"]), 1600)
        self.assertEqual(r["rows"][160], [-32, -58, -53])
        self.assertEqual(r["labels"], ["Fc5", "Fc3", "Fc1"])
