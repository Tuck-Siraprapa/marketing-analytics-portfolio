"""Bounded Kafka replay of a synthetic THB settlement day."""

import json
import os
import sqlite3
import uuid
from contextlib import closing
from datetime import date
from pathlib import Path

ROOT = Path(os.environ.get("CARDFLOW_DIR", ".data"))
BROKER = "127.0.0.1:19092"
N = 50000
FIELDS = {"id", "day", "channel", "satang", "masked_email"}
CHANNELS = ["app", "web", "store", "wallet"]


def fixture(day, n=N):
    date.fromisoformat(day)
    for i in range(n):
        raw = dict(
            id=i,
            day=day,
            channel=CHANNELS[i % 4],
            satang=100 + (i * 7919) % 500000,
            email=f"user{i}@example.invalid",
        )
        yield raw
        if i % 100 == 0:
            yield raw.copy()
        if i % 1000 == 0:
            yield dict(raw, id=n + i, satang=-1)


def mask(row):
    # Allowlist transport fields. Do not retain the email or an account identifier.
    return {
        **{k: row[k] for k in ("day", "id", "channel", "satang")},
        "masked_email": "[redacted]",
    }


def publish(day):
    from kafka import KafkaProducer

    topic = "cardflow-" + uuid.uuid4().hex
    p = KafkaProducer(
        bootstrap_servers=BROKER,
        acks="all",
        linger_ms=10,
        max_block_ms=20000,
        api_version=(3, 9),
        retries=0,
    )
    count = 0
    try:
        for raw in fixture(day):
            f = p.send(topic, json.dumps(mask(raw)).encode(), partition=0)
            count += 1
        last = f.get(timeout=30)
        if last.offset + 1 != count:
            raise ValueError("incomplete delivery")
    finally:
        p.close(timeout=10)
    return dict(topic=topic, count=count, day=day)


def consume(meta):
    from kafka import KafkaConsumer, TopicPartition

    c = KafkaConsumer(
        bootstrap_servers=BROKER,
        group_id=None,
        enable_auto_commit=False,
        api_version=(3, 9),
        consumer_timeout_ms=15000,
    )
    tp = TopicPartition(meta["topic"], 0)
    c.assign([tp])
    c.seek(tp, 0)
    try:
        for i, msg in enumerate(c):
            if msg.offset != i:
                raise ValueError("offset gap")
            yield json.loads(msg.value)
            if i + 1 == meta["count"]:
                break
    finally:
        c.close()


def validate(events, day, expected):
    seen = {}
    rejects = []
    for offset, row in enumerate(events):
        if set(row) != FIELDS or row["masked_email"] != "[redacted]":
            raise ValueError("privacy contract")
        if (
            row["day"] != day
            or row["channel"] not in CHANNELS
            or type(row["id"]) is not int
            or row["id"] < 0
            or type(row["satang"]) is not int
        ):
            raise ValueError("invalid event")
        if row["satang"] <= 0:
            rejects.append((offset, "nonpositive"))
            continue
        key = row["id"]
        value = (row["channel"], row["satang"])
        if key in seen and seen[key] != value:
            raise ValueError("conflicting duplicate")
        seen[key] = value
    count = offset + 1 if seen else 0
    if count != expected:
        raise ValueError("incomplete batch")
    return seen, rejects, count - len(seen) - len(rejects)


def stage(meta):
    day = meta["day"]
    seen, bad, dups = validate(consume(meta), day, meta["count"])
    ROOT.mkdir(exist_ok=True, parents=True)
    path = ROOT / (meta["topic"] + ".sqlite")
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript(
            "DROP TABLE IF EXISTS facts; DROP TABLE IF EXISTS rejects; CREATE TABLE facts(id INTEGER PRIMARY KEY,channel TEXT,satang INTEGER);CREATE TABLE rejects(offset INTEGER, reason TEXT);"
        )
        db.executemany(
            "INSERT INTO facts VALUES(?,?,?)", [(i, *v) for i, v in seen.items()]
        )
        db.executemany("INSERT INTO rejects VALUES(?,?)", bad)
    return dict(**meta, accepted=len(seen), rejected=len(bad), duplicates=dups)


def reconcile(meta):
    import duckdb

    with closing(sqlite3.connect(ROOT / (meta["topic"] + ".sqlite"))) as db:
        rows = db.execute("SELECT * FROM facts ORDER BY id").fetchall()
        totals = db.execute(
            "SELECT channel,count(*),sum(satang) FROM facts GROUP BY channel ORDER BY channel"
        ).fetchall()
        bad = db.execute("SELECT count(*) FROM rejects").fetchone()[0]
    with closing(duckdb.connect()) as engine:
        control = engine.execute(
            """SELECT ['app','web','store','wallet'][1+i%4] AS channel,
          count(*),sum(100+(i*7919)%500000) FROM range(?) t(i) GROUP BY 1 ORDER BY 1""",
            [N],
        ).fetchall()
    if totals != control or any(
        i != j or ch != CHANNELS[j % 4] or amt != 100 + (j * 7919) % 500000
        for j, (i, ch, amt) in enumerate(rows)
    ):
        raise ValueError("control mismatch")
    if (
        len(rows),
        bad,
        meta["duplicates"],
        meta["count"],
        meta["accepted"],
        meta["rejected"],
    ) != (N, 50, 500, 50550, N, 50):
        raise ValueError("count mismatch")
    return dict(
        **meta,
        summary=[dict(channel=c, transactions=n, satang=s) for c, n, s in totals],
    )


def commit(report, fail=False):
    day = report["day"]
    with closing(sqlite3.connect(ROOT / "warehouse.sqlite")) as db, db:
        db.executescript("""CREATE TABLE IF NOT EXISTS daily(day TEXT,channel TEXT,transactions INTEGER,satang INTEGER,PRIMARY KEY(day,channel));
        CREATE TABLE IF NOT EXISTS audit(topic TEXT PRIMARY KEY,day TEXT,accepted INTEGER,rejected INTEGER,duplicates INTEGER);""")
        db.execute("DELETE FROM daily WHERE day=?", (day,))
        db.executemany(
            "INSERT INTO daily VALUES(?,?,?,?)",
            [
                (day, r["channel"], r["transactions"], r["satang"])
                for r in report["summary"]
            ],
        )
        if fail:
            raise RuntimeError("injected failure before audit")
        db.execute(
            "INSERT OR IGNORE INTO audit VALUES(:topic,:day,:accepted,:rejected,:duplicates)",
            report,
        )
    return report


def export(report):
    """Only aggregate rows go to the in-memory local emulator. No cloud credentials."""
    from google.api_core.client_options import ClientOptions
    from google.auth.credentials import AnonymousCredentials
    from google.cloud import bigquery as bq

    client = bq.Client(
        project="cardflow",
        credentials=AnonymousCredentials(),
        client_options=ClientOptions(api_endpoint="http://127.0.0.1:9050"),
    )
    table = "cardflow.demo.daily_" + date.fromisoformat(report["day"]).strftime(
        "%Y%m%d"
    )
    rows = report["summary"]
    selects = []
    for row in rows:
        if (
            set(row) != {"channel", "transactions", "satang"}
            or row["channel"] not in CHANNELS
            or any(type(row[k]) is not int for k in ("transactions", "satang"))
        ):
            raise ValueError("invalid aggregate")
        selects.append(
            "SELECT '{channel}' AS channel,{transactions} AS transactions,{satang} AS satang".format(
                **row
            )
        )
    sql = f"CREATE TABLE `{table}` AS " + " UNION ALL ".join(selects)
    from google.api_core.exceptions import NotFound

    try:
        client.get_table(table, retry=None, timeout=10)
    except NotFound:
        client.query(sql, retry=None, job_retry=None).result(timeout=25)
    out = [
        dict(x.items())
        for x in client.query(
            f"SELECT * FROM `{table}` ORDER BY channel", retry=None, job_retry=None
        ).result(timeout=25)
    ]
    if out != rows:
        raise ValueError("destination mismatch")
    return dict(report, verified_destination_rows=len(out))
