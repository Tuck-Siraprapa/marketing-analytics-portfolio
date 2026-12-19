"""Check that two complete DAG runs agree with persisted warehouse totals."""

import json
import sqlite3
from contextlib import closing

from pipeline import ROOT

first, second = [
    json.loads((ROOT / name).read_text()) for name in ("first.json", "run.json")
]
a, b = first["result"], second["result"]
assert a["topic"] != b["topic"]
assert {k: v for k, v in a.items() if k != "topic"} == {
    k: v for k, v in b.items() if k != "topic"
}
assert first["tasks"] == second["tasks"] and len(first["tasks"]) == 5
assert set(first["tasks"].values()) == {"success"}
assert b["verified_destination_rows"] == 4
with closing(sqlite3.connect(ROOT / "warehouse.sqlite")) as db:
    rows = db.execute(
        "SELECT channel,transactions,satang FROM daily WHERE day=? ORDER BY channel",
        (a["day"],),
    ).fetchall()
    assert rows == [
        (r["channel"], r["transactions"], r["satang"]) for r in a["summary"]
    ]
    assert db.execute(
        "SELECT count(*) FROM audit WHERE topic IN (?,?)", (a["topic"], b["topic"])
    ).fetchone() == (2,)
print(
    json.dumps(
        dict(
            replays_match=True,
            runs=[first, second],
            total_satang=sum(r[2] for r in rows),
        ),
        indent=2,
    )
)
