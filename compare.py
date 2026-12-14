"""Run the same named fixtures on a SQLite reference and a Python translation."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3

import translated

SOURCE = Path(__file__).with_name("reference.sql").read_text(encoding="utf-8")
AMOUNTS = [0, 1, 9_999, 10_000, 10_001, 10_010, 49_999, 50_000, 50_005, 50_015]
# Seconds late, collected, cancelled. These orders have no expedited override.
DELAYS = [
    (-1, 0, 0), (0, 0, 0), (1, 0, 0), (86_399, 0, 0), (86_400, 0, 0),
    (86_401, 0, 0), (172_800, 0, 0), (86_401, 1, 0), (86_401, 0, 1), (86_401, 1, 1),
]
# One scenario can contain several sequential commands. Start each with 10 units.
SEQUENCES = {
    "single": [("X", 1, 0)],
    "empty_stock": [("X", 10, 0)],
    "oversell": [("X", 11, 0)],
    "zero": [("X", 0, 0)],
    "negative": [("X", -1, 0)],
    "competing_orders": [("X", 7, 0), ("Y", 4, 0)],
    "retry": [("X", 6, 0), ("X", 6, 0)],
    "conflict": [("X", 3, 0), ("X", 5, 0)],
    "failure_retry": [("X", 4, 1), ("X", 4, 0)],
    "prior_commit": [("X", 2, 0), ("Y", 3, 1)],
}


def fresh():
    db = sqlite3.connect(":memory:", isolation_level="DEFERRED")
    db.executescript(SOURCE)
    return db


def sql_quote(args):
    with closing(fresh()) as db:
        db.execute("INSERT INTO orders VALUES (?, ?, ?, ?)", args)
        return db.execute("SELECT * FROM quote").fetchone()


def sql_reserve(db, order_id, units, fail):
    try:
        with db:
            db.execute("INSERT INTO request VALUES (?, ?, ?)", (order_id, units, fail))
    except sqlite3.IntegrityError as exc:
        return str(exc)
    return "OK"


def trace(reserve, commands):
    result = []
    with closing(fresh()) as db:
        for command in commands:
            status = reserve(db, *command)
            if db.in_transaction:
                raise AssertionError("Unclosed transaction")
            stock = db.execute("SELECT units FROM stock WHERE sku = 'A'").fetchone()[0]
            rows = db.execute("SELECT * FROM reservations ORDER BY order_id").fetchall()
            result.append({"status": status, "stock": stock, "reservations": rows})
    return result


# Deliberate negative controls are separate from the port. They measure test
# sensitivity, not the probability of an LLM generating a faulty translation.
def faulty_quote(cents, late, collected, cancelled):
    # Wrong comparisons on the top discount tier and the alert cutoff.
    rate = 10 if cents > 50_000 else 5 if cents >= 10_000 else 0
    alert = late >= 86_400 and not (collected or cancelled)
    return (cents * rate + 50) // 100, int(alert)


def faulty_reserve(db, key, units, fail):
    if not fail:
        return translated.reserve(db, key, units)
    # Fault fixtures have valid commands. Returning inside this block commits
    # the debit instead of rolling it back when the second write fails.
    with db:
        db.execute("UPDATE stock SET units = units - ? WHERE sku = 'A'", (units,))
        return "POSTING_FAILED"


def compare(quote=translated.quote, reserve=translated.reserve):
    rows = []

    def check(case, expected, actual):
        rows.append({"case": case, "match": expected == actual,
                     "sql": expected, "python": actual})

    for cents in AMOUNTS:
        args = (cents, 0, 0, 0)
        check(f"discount/{cents}", sql_quote(args), quote(*args))
    for late, collected, cancelled in DELAYS:
        args = (0, late, collected, cancelled)
        check(f"alert/{late}/{collected}/{cancelled}", sql_quote(args), quote(*args))
    for name, commands in SEQUENCES.items():
        check("stock/" + name, trace(sql_reserve, commands), trace(reserve, commands))
    passed = sum(row["match"] for row in rows)
    return {"matched": passed, "total": len(rows),
            "percent": round(100 * passed / len(rows), 1), "cases": rows}


def report():
    return {"seeded_controls": compare(faulty_quote, faulty_reserve),
            "translation": compare()}


if __name__ == "__main__":
    result = report()
    for name, data in result.items():
        print(f"{name}: {data['matched']}/{data['total']} ({data['percent']}%)")
        for row in data["cases"]:
            if not row["match"]:
                print("  mismatch", row["case"])
    Path("results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if result["translation"]["matched"] != result["translation"]["total"]:
        raise SystemExit(1)
