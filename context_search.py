"""Retrieve SQL context with small, inspectable TF-IDF vectors. No model calls."""
from collections import Counter
from contextlib import closing
from math import log, sqrt
import re
import sqlite3

from compare import SOURCE

# Split on stable source landmarks, grouping complete decisions together.
# Human-readable headings are part of each search document.
LANDMARKS = [
    ("stock and reservations schema", "CREATE TABLE stock"),
    ("discount tiers and rounding", "CREATE VIEW quote"),
    ("late pickup alert", "CASE WHEN seconds_late"),
    ("request validation and replay", "CREATE VIEW request"),
    ("insufficient stock", "WHEN NEW.units >"),
    ("inventory debit and posting failure", "UPDATE stock"),
]
# Twelve hand-written, in-domain probes. No model training or held-out claims.
PROBES = [
    ("Which fields define a reservation in the schema?", 0),
    ("How many units are initially in stock?", 0),
    ("Where is the discount rounding formula?", 1),
    ("Which subtotal qualifies for rate 10?", 1),
    ("How many seconds late trigger a pickup alert?", 2),
    ("What if the order is already collected or cancelled?", 2),
    ("Which rule detects a conflict on replay?", 3),
    ("Where does an invalid quantity get rejected?", 3),
    ("What signals insufficient stock?", 4),
    ("Can a customer reserve more than we have?", 4),
    ("What happens when posting fails after the debit?", 5),
    ("Where is the stock update before the second write?", 5),
]


def sections():
    starts = [SOURCE.index(marker) for _, marker in LANDMARKS] + [len(SOURCE)]
    if starts != sorted(starts):
        raise ValueError("Unexpected ordering of SQL sections")
    return {label: SOURCE[starts[i]:starts[i + 1]].strip()
            for i, (label, _) in enumerate(LANDMARKS)}


def terms(text):
    return Counter(re.findall(r"[a-z0-9]+", text.lower()))


def unit_vector(counts, idf):
    weighted = {key: (1 + log(count)) * idf[key] for key, count in counts.items()
                if key in idf}
    length = sqrt(sum(n * n for n in weighted.values()))
    return {key: value / length for key, value in weighted.items()}


def retrieve(question):
    # Six documents fit in memory. Rebuild so every query sees the SQL on disk.
    documents = {k: terms(k + " " + v) for k, v in sections().items()}
    df = Counter(term for counts in documents.values() for term in counts)
    idf = {key: log((1 + len(documents)) / (1 + count)) + 1 for key, count in df.items()}
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
          CREATE TABLE vectors (section TEXT, term TEXT, weight REAL);
          CREATE TABLE query (term TEXT PRIMARY KEY, weight REAL);
        """)
        db.executemany("INSERT INTO vectors VALUES (?, ?, ?)", (
            (key, term, weight) for key, counts in documents.items()
            for term, weight in unit_vector(counts, idf).items()
        ))
        db.executemany("INSERT INTO query VALUES (?, ?)",
                       unit_vector(terms(question), idf).items())
        # Dot product of unit vectors is cosine similarity.
        hit = db.execute("""
          SELECT v.section, sum(v.weight * q.weight) AS score
          FROM vectors v JOIN query q USING (term)
          GROUP BY v.section ORDER BY score DESC, v.section LIMIT 1
        """).fetchone()
    return hit[0] if hit else None


def evaluate():
    return [{"query": question, "expected": LANDMARKS[index][0],
             "first": retrieve(question)} for question, index in PROBES]


if __name__ == "__main__":
    rows = evaluate()
    print("Top result correct:", sum(r["first"] == r["expected"] for r in rows), "/", len(rows))
    for row in rows:
        print(row)
