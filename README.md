# Can a migration return the right error and still lose stock?

[![Migration checks](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/actions/workflows/migration-checks.yml/badge.svg?branch=migration-validation&event=push)](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/actions/workflows/migration-checks.yml?query=branch%3Amigration-validation)

[Review rubric](REVIEW_RUBRIC.md) · [Full results](RESULTS.md) · [Reference SQL](reference.sql) · [Python translation](translated.py) · [Tests](test_migration.py)

**Task and results.** Compare Codex-generated Python with SQL on 30 fixed scenarios. The original matched all 30. Two boundary errors and a rollback defect were deliberately introduced to test detection. Four scenarios failed, and three recorded edits restored all 30 matches.

**Why check database state?** Start with 10 units. Reserve two, then simulate a failure while reserving another three. Both versions report `POSTING_FAILED`. The original keeps **8 units**. The faulty translation leaves **5** because it commits a debit before the second write succeeds.

OpenAI Codex generated a Python translation of three synthetic SQL business rules. The differential tests compare return values, errors and database records after every command, including retries.

| Rule | Original translation | With three seeded faults | After repairs |
| --- | ---: | ---: | ---: |
| Discount tiers and rounding | 10/10 | 9/10 | 10/10 |
| Pickup deadline | 10/10 | 9/10 | 10/10 |
| Reservations and rollback | 10/10 | 8/10 | 10/10 |
| **Matching scenarios** | **30/30** | **26/30** | **30/30** |

## Run the full demo

From the root of the `migration-validation` branch, run one command with Python 3.11 or newer and SQLite support.

```bash
python3 run_demo.py
```

The demo runs locally with the Python standard library. It needs no API key, network access or customer data. It runs 14 automated tests, replays the repairs and regenerates [the report](RESULTS.md) and [all 30 case comparisons](results.json).

### What CI verifies

GitHub Actions runs pytest and the demo. It replays the three [recorded edits](repair_steps.json) without calling Codex. The workflow checks that each edit fixes at least one failing case without breaking a passing case and that both results files match the committed versions exactly.

## Three deliberate faults, four failures

1. **Rollback.** Returning an error inside a transaction commits a stock debit. Raising the error so the transaction rolls back fixes two cases, a retry and a prior successful reservation. The match count rises from 26 to 28.
2. **Discount.** At exactly 50,000 cents, the rate must be 10%. Replacing `>` with `>=` at the top tier restores the correct 5,000-cent discount. Now 29 cases match.
3. **Deadline.** A nonurgent pickup triggers an alert only after 86,400 seconds. Changing `>=` to `>` fixes the alert that fired a second early. All 30 cases now match.

## How the coding agent used test feedback

During the recorded session, Codex received each set of mismatches, searched the SQL for the relevant rule and chose one of a limited set of edits. The [repair loop](repair.py) tested a temporary copy of the translation after each change. A change was accepted only when it removed at least one discrepancy and introduced none. The [recorded edits](repair_steps.json) let reviewers repeat that run offline.

Use `python3 repair.py --record` to try a new interactive session. Enter a SQL search query, inspect the returned passage and submit a JSON edit such as `{"site": "posting", "value": "raise"}`. The program writes `new_steps.json` and leaves the original translation alone. The [repair tests](test_repair.py) check that a regression, a no-op or an unlisted edit is rejected.

### SQL context retrieval

[The retriever](context_search.py) splits the SQL into six labeled sections. It stores sparse TF-IDF vectors in memory in SQLite and ranks sections by cosine similarity. The expected section ranked first for **10 of 12** hand-written probes. Both misses concerned the schema. A question about starting stock, for example, retrieved the insufficient-stock check instead of the initial balance.

## Scope

This is a small, AI-assisted exercise in testing database behavior. The translation was correct on the fixed fixtures before the deliberate mutations. The repair replay measures detection and recovery on those fixtures. It cannot estimate model accuracy on unseen code. The SQL example uses one SKU, serial requests and a single database engine. No Progress OpenEdge ABL code was executed.
