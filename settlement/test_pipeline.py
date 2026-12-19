import sqlite3
from contextlib import closing

import pytest

import pipeline as p

DAY = "2026-12-01"


@pytest.fixture(autouse=True)
def scratch(tmp_path, monkeypatch):
    monkeypatch.setattr(p, "ROOT", tmp_path)


def event():
    return p.mask(next(p.fixture(DAY)))


def test_no_raw_fields():
    assert p.mask(dict(next(p.fixture(DAY)), phone="555")) == dict(
        day=DAY, id=0, satang=100, channel="app", masked_email="[redacted]"
    )


@pytest.mark.parametrize(
    "change",
    [
        dict(email="leak"),
        dict(masked_email="user"),
        dict(channel="other"),
        dict(day="2026-12-02"),
        dict(satang=1.01),
        dict(id=True),
    ],
)
def test_invalid_event(change):
    with pytest.raises(ValueError):
        p.validate([dict(event(), **change)], DAY, 1)


def test_duplicate():
    assert p.validate([event(), event()], DAY, 2) == ({0: ("app", 100)}, [], 1)


def test_conflict():
    with pytest.raises(ValueError, match="conflicting"):
        p.validate([event(), dict(event(), satang=200)], DAY, 2)


def test_reject():
    assert p.validate([event(), dict(event(), id=1, satang=-1)], DAY, 2)[1] == [
        (1, "nonpositive")
    ]


def test_truncation():
    with pytest.raises(ValueError, match="incomplete"):
        p.validate([event()], DAY, 2)


def batch(monkeypatch):
    monkeypatch.setattr(p, "consume", lambda m: map(p.mask, p.fixture(m["day"])))
    return p.stage(dict(topic="fixture", day=DAY, count=50550))


def test_reconcile_and_replay(monkeypatch):
    result = p.reconcile(batch(monkeypatch))
    p.commit(result)
    p.commit(result)
    with closing(sqlite3.connect(p.ROOT / "warehouse.sqlite")) as db:
        assert db.execute(
            "SELECT count(*),sum(transactions) FROM daily"
        ).fetchone() == (4, 50000)
        assert db.execute("SELECT count(*) FROM audit").fetchone() == (1,)


def test_balanced_corruption(monkeypatch):
    meta = batch(monkeypatch)
    with closing(sqlite3.connect(p.ROOT / "fixture.sqlite")) as db, db:
        db.execute("UPDATE facts SET satang=satang+1 WHERE id=0")
        db.execute("UPDATE facts SET satang=satang-1 WHERE id=4")
    with pytest.raises(ValueError, match="control mismatch"):
        p.reconcile(meta)


def test_rollback(monkeypatch):
    result = p.reconcile(batch(monkeypatch))
    p.commit(result)
    result["topic"] = "next"
    result["summary"][0]["satang"] += 1
    with pytest.raises(RuntimeError):
        p.commit(result, fail=True)
    with closing(sqlite3.connect(p.ROOT / "warehouse.sqlite")) as db:
        assert (
            db.execute("SELECT satang FROM daily WHERE channel='app'").fetchone()[0]
            == result["summary"][0]["satang"] - 1
        )
        assert db.execute("SELECT topic FROM audit").fetchall() == [("fixture",)]


def test_airflow_dependencies():
    from dags.settlement import workflow
    expected = ["produce", "stage", "reconcile", "commit", "export"]
    assert set(workflow.task_ids) == set(expected)
    for left, right in zip(expected, expected[1:]):
        assert workflow.get_task(left).downstream_task_ids == {right}
        assert workflow.get_task(right).trigger_rule == "all_success"


def test_short_batch_stops_before_publish(monkeypatch):
    meta = batch(monkeypatch)
    meta["count"] -= 1
    with pytest.raises(ValueError, match="count mismatch"):
        p.reconcile(meta)
    assert not (p.ROOT / "warehouse.sqlite").exists()
