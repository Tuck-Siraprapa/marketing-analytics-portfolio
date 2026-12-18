# Fraud analytics with BigQuery SQL

## Which transfers deserve a closer look?
Siraprapa Sanpa-arsa · Fraud analytics portfolio · December 2026

[Single-query GoogleSQL](BigQuery_Sandbox.sql) · [Read the one-page case study](Fraud_Analytics_Case_Study.pdf) · [Full script](fraud.sql) · [BigQuery results](results/bigquery.csv) · [Review tests](verify.py)

Across 57,492 synthetic transfers, comparing sender counts with each account’s history reduced false alerts from 30 to 5. Both rules missed 8 of 20 scripted cases.

**Recommendation** Test a history check in a parallel review queue. A rapid transfer alone can describe a merchant settling receipts or a group splitting a bill. Never restrict an account on this score alone.

## BigQuery verification

I ran the single-query version in Google BigQuery and compared the two exported rows with a local DuckDB run. All nine numeric fields matched for each rule. The [result values](results/bigquery.csv) are from the BigQuery export. The screenshot documents query completion.

![Completed query in BigQuery Studio](results/bigquery-completed.webp)

## Reproduce the analysis

For a single results table, paste [BigQuery_Sandbox.sql](BigQuery_Sandbox.sql) into BigQuery Studio. It generates the same synthetic transfers in memory without uploading a CSV or creating tables. Confirm the sandbox notice and inspect the estimated bytes before running. The results below match the exported BigQuery values.

* Google BigQuery — paste all of fraud.sql into the GoogleSQL editor in a project with query permissions and run as one multi-statement script. It creates temporary tables only. No dataset import, personal data or credentials are bundled. Normal usage charges may apply. Inspect the four final SELECT results in order.
* Local — from this directory in a Python 3.11+ virtual environment run `python -m pip install -r requirements.txt`, then `python verify.py` with assertions enabled. SQLGlot translates GoogleSQL to DuckDB. Python checks replace BigQuery ASSERTs locally. The four CSVs in results/ are regenerated. The script checks coverage, uniqueness, amounts, expected queue membership, a trace, delays and merchant histories.
* Scope — the single-query version ran in BigQuery. The full multi-statement script was tested locally using SQLGlot and DuckDB. This AI-assisted exercise uses only synthetic data.

## Design

2,000 focal accounts × 14 days. Each has inbound payments from external parties followed by one outgoing payment daily. The ledger contains 57,492 transfers. Each row records account, day, minute after midnight, direction, external party and positive whole THB. Only focal accounts are scored. Day 14 is evaluated after close. Days 1–13 set the mean daily distinct sender count. Scenario labels enter evaluation only after scoring.

The base rule requires at least four senders and at least 90% of daily receipts paid out within (0, 30] minutes after the last receipt. The second rule also requires at least three times the account's historical mean sender count. These illustrative thresholds were chosen for the exercise. The queue sorts by outgoing value, not estimated fraud probability.

| Rule | Alerts | Scripted hits | False alerts | Missed | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| Base | 42 | 12 | 30 | 8 | 28.6% | 60% |
| With history | 17 | 12 | 5 | 8 | 70.6% | 60% |

See results/comparison.csv for counts, segments.csv for failure modes, queue.csv for reviewer inputs and traces.csv for event sequences.

## Investigator notes

* Account 1 received THB 6,095 from five senders (usual count 1). THB 5,995 left at 09:20 after the last receipt at 09:10. Check the recipient relationship, prior links and stated purpose before escalation.
* Account 21 normally receives from five senders. The history rule filtered this account and 24 similar regular merchants. Review a sample of suppressed cases for compromised merchants.
* Account 46 collected group payments. Its five senders and rapid payout resemble account 1. Purpose is a scenario label unavailable to scoring. Seek independent corroboration.
* Four target accounts had three senders and four paid out after 75 minutes. Test each threshold separately on later labeled periods and measure incremental true cases per review hour.

## Limits

Cases are deliberately constructed, including the benign lookalikes. These metrics cannot estimate real-world detection. There is no attribution of specific funds. The script assumes complete active days, a single daily payout and no reversals. For real data, retain zero-activity days, handle new accounts separately, include accounts without outflows, reconcile duplicates and reversals, and evaluate rolling windows across midnight. Validate on later adjudicated cases with sampled non-alerts before use.
