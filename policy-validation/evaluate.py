"""Replay recorded decisions from a synthetic bilingual policy experiment."""
import csv
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).with_name("decisions.csv")
LANGUAGES = ("th", "en")
REFER = "refer"
CLAUSES = {"R1", "R2", "T1", "T2", "B1", "B2"}
COLUMNS = ("pair", "expected", "th_lookup", "th_checked", "en_lookup", "en_checked")


@dataclass(frozen=True)
class Decision:
    pair: int
    language: str
    expected: str
    lookup: str
    checked: str


def load_decisions(path=DATA):
    """Only withholding is allowed. A check cannot generate or swap a clause."""
    decisions = []
    seen = set()
    with path.open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream)
        if tuple(rows.fieldnames or ()) != COLUMNS:
            raise ValueError("Unexpected column names or order")
        for row in rows:
            if None in row or any(row[k] not in CLAUSES | {REFER} for k in COLUMNS[1:]):
                raise ValueError("Missing or unknown decision")
            pair = int(row["pair"])
            if pair <= 0 or pair in seen:
                raise ValueError("Pair IDs must be unique positive integers")
            seen.add(pair)
            for language in LANGUAGES:
                before = row[language + "_lookup"]
                after = row[language + "_checked"]
                if after not in (REFER, before):
                    raise ValueError("Check changed or introduced a clause")
                decisions.append(Decision(pair, language, row["expected"], before, after))
    if not decisions:
        raise ValueError("No observations")
    return decisions


def summarize(decisions):
    """Count exact decisions and distinguish three kinds of errors."""
    rows = list(decisions)
    if not rows:
        raise ValueError("No observations")
    valid = sum(d.expected != REFER and d.lookup == d.expected for d in rows)
    withheld = sum(d.expected != REFER and d.lookup == d.expected and d.checked == REFER
                   for d in rows)
    result = {"questions": len(rows), "valid_drafts": valid,
              "valid_withheld": withheld,
              "false_block_rate": withheld / valid if valid else None}
    for stage in ("lookup", "checked"):
        correct = unsupported = unnecessary = wrong_clause = 0
        for d in rows:
            action = getattr(d, stage)
            if action == d.expected:
                correct += 1
            elif d.expected == REFER:
                unsupported += 1
            elif action == REFER:
                unnecessary += 1
            else:
                wrong_clause += 1
        result[stage] = {"correct": correct, "unsupported": unsupported,
                         "unnecessary_referrals": unnecessary, "wrong_clause": wrong_clause}
    return result


if __name__ == "__main__":
    import json

    sample = load_decisions()
    by_language = {lang: summarize(d for d in sample if d.language == lang)
                   for lang in LANGUAGES}
    print(json.dumps({"overall": summarize(sample), **by_language}, indent=2))
