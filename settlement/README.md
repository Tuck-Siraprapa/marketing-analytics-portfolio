# Can a settlement day run twice without doubling sales?

This local engineering sample sends **50,550 synthetic purchase messages** through Apache Kafka. A five-task Apache Airflow DAG reconciles the day and publishes four channel totals to a BigQuery emulator. The same logical date runs twice on separate Kafka topics.

[Airflow DAG](dags/settlement.py) · [Pipeline](pipeline.py) · [Replay evidence](results/replay.json) · [Tests](test_pipeline.py) · [Data dictionary and recovery](DATA_DICTIONARY.md)

| Per run | Result |
|---|---:|
| Valid, distinct purchases | 50,000 |
| Identical duplicates removed | 500 |
| Nonpositive amounts quarantined | 50 |
| Daily channel totals after both runs | 4 |
| Reconciled value | THB 125,030,250.00 |

## Run the full check

With the [prerequisites](#reproduce) installed and the environment active, run this from the settlement directory.

```bash
bash run.sh
```

This runs the 16 tests, starts temporary services, executes the DAG twice and verifies the result. A successful run ends with `"replays_match": true` in the JSON report. See the [test output](results/tests.txt) and [two-run reconciliation](results/replay.json).

## Airflow task dependencies

```mermaid
flowchart TD
    A["produce · Redact emails and send to Kafka"] --> B["stage · Validate, deduplicate and quarantine"]
    B --> C["reconcile · Check rows and totals against DuckDB"]
    C --> D["commit · Replace daily totals and write the audit record"]
    D --> E["export · Verify four rows in the BigQuery emulator"]
```

Every task requires its predecessor to succeed. A failed reconciliation prevents settlement. A failed export can retry against the committed summary without duplicating daily totals.

## Where a mistake would show up

A retry could double the day. Two offsetting errors could leave the total unchanged. A new upstream field could also expose personal information. This sample exercises all three cases.

1. **Produce.** Keep only approved fields and replace the synthetic email with a constant before Kafka. Use a fresh single-partition topic for each bounded run.
2. **Stage.** Consume from offset zero. Reject unexpected fields and conflicting IDs. Store only the offset and reason for a quarantined record.
3. **Reconcile.** Compare SQLite counts and integer satang totals against an independent DuckDB calculation by channel. Check individual IDs and amounts too. The test suite changes two amounts by opposite values within the same channel to demonstrate why this matters.
4. **Commit.** Replace only the target day and append the run audit in one SQLite transaction. A fault injected before audit insertion must leave the previous day intact.
5. **Export.** Use the Google BigQuery Python client against a loopback emulator. Publish only aggregates. If the table exists, compare it before accepting the replay. A mismatch stops the run.

## Reproduce

Tested on Linux x86-64 with Python 3.12, Java 21, [Kafka 3.9.1 for Scala 2.13](https://archive.apache.org/dist/kafka/3.9.1/) and [goccy BigQuery emulator v0.6.6](https://github.com/goccy/bigquery-emulator/releases/tag/v0.6.6). From this directory, use a fresh environment.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
export KAFKA_HOME=/absolute/path/to/kafka_2.13-3.9.1
export BQ_EMULATOR=/absolute/path/to/bigquery-emulator-linux-amd64
bash run.sh
```

Use free loopback ports 19092, 19093, 9050 and 9060. The script manages a temporary KRaft broker and an in-memory emulator. It initializes a private Airflow metadata directory and runs DAG.test twice. Check .data/replay.json for distinct topics, matching totals, two audit records for those runs and successful read-back. No GCP login or card data is required. To run just the tests, use `source env.sh && python -m pytest -q` after activating the environment.

## Scope

The demo uses a local Kafka broker and Airflow’s DAG test runner. It exercises bounded message replay, without a continuously running scheduler, event-time windows or a managed cloud deployment. Single-partition fixtures and in-memory deduplication keep the example reproducible. A live feed would need persistent keyed state, offset checkpoints, late-event handling and independent control totals. No claim of bank deployment, live customer impact or exactly-once transport is intended.
