# Settlement data contract

This fixture represents a single synthetic day of cleared purchases. It contains no card numbers, bank records or real people. Amounts use integer satang (100 per THB).

| Boundary | Fields and meaning | Validation and retention |
|---|---|---|
| Generator only | email, a synthetic address under example.invalid | Never copied to the message, logs or database. Additional source fields are discarded. |
| Kafka | day, ISO date. id, integer purchase key unique within day. channel, app/web/store/wallet. satang, positive purchase amount. masked_email, a constant redaction marker | One temporary partition per run. Unknown transport fields, unmasked values, incorrect days and conflicting duplicates stop processing. |
| Stage | facts(id, channel, satang) and rejects(offset, reason) | One SQLite file per topic. The day belongs to the run. Repeated identical IDs collapse. Nonpositive purchases are quarantined by offset and reason only. Refunds would need a separate event type. |
| Local warehouse | daily(day, channel, transactions, satang) | One row per day and channel. Count and sum must match the DuckDB control and every fixture row must match its expected key and value. |
| Local audit | audit(topic, day, accepted, rejected, duplicates) | Unique topic records an accepted warehouse commit. A retry of the same topic adds no audit row. A new full run has a new topic. |
| BigQuery emulator | daily_YYYYMMDD(channel, transactions, satang) | Only four aggregate records. Read back and compare all fields. A conflicting existing partition fails closed. |
| Airflow | Task metadata, audit counts and aggregate results | No raw event payloads in task returns. Run metadata and local files remain until the demo workspace is removed. |

## Recovery

A stage retry reads its partition from offset zero. A failed reconciliation blocks both destinations. A failed database commit rolls back the daily replacement and its audit entry together. Export is a separate step. An export failure can leave a valid local commit, so retry export against the same summary. Never mark the day delivered until the read-back matches.

For an actual bank feed, replace generator-based controls with independent source control totals and a signed batch manifest. Use authenticated transport, managed access policies, encryption, retention controls and a durable offset strategy. The demo has no cloud IAM or regulatory certification.
