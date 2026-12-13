# Which orders should operations check first?

**Check D104 first.** Its carrier pickup is only three hours overdue, but delivery is due today. A blanket 24-hour wait would hide it from the morning queue.

This Python demo turns a daily order export into a ranked [review queue](output/queue.csv), a [short alert](output/alert.txt) and a [reconciliation report](output/report.md). All ten orders are synthetic.

> 13 Dec 2026, 09:00 Bangkok | 5 orders to review. 3 due by tomorrow. D104 first. Confirm pickup now (promised 2026-12-13).

| Rank | Order | Delivery due | Handoff overdue | Suggested action |
| ---: | --- | --- | ---: | --- |
| 1 | **D104** | Dec 13 | 3 hours | Confirm pickup now |
| 2 | D207 | Dec 14 | 39 hours | Confirm pickup now |
| 3 | D315 | Dec 14 | 10 hours | Confirm pickup now |
| 4 | D411 | Dec 16 | 48 hours | Verify pickup history |
| 5 | D512 | Dec 17 | 25 hours | Verify pickup history |

## How the rule changes workload

Seven open orders have missed their handoff deadline. Reviewing all seven would include two orders with time left to recover. Waiting more than 24 hours would show just three orders and hide D104 and D315, both due by tomorrow. The combined rule shows five.

1. Exclude orders that have already been collected or canceled by the report cutoff. Ignore any future events.
2. For orders past handoff, include every order promised by the end of the next Bangkok calendar day. Also include any other order beyond the grace period.
3. Sort by the promised date, then the earliest handoff deadline and then order ID. Confirm carrier records before assigning responsibility.

The alert is a prompt for a human check. Its priority rules are illustrative. To evaluate them, compare the review workload and share of late deliveries flagged using historical data, then test the intervention with a control group. Track cancellations and complaints alongside delivery performance.

## Run the demo

Use Python 3.11 or newer. The script only needs the standard library. Run these commands from this directory.

```bash
python3 delivery_alert.py
python3 -m unittest -v
```

For a comparison, remove the grace period or change the report cutoff.

```bash
python3 delivery_alert.py --grace 0 --output immediate
python3 delivery_alert.py --as-of 2026-12-13T07:00+07:00 --output early
```

For a new daily snapshot, supply an export matching [orders.csv](orders.csv) and use `--as-of now`. Each order needs a unique ID, offset-aware timestamps and a promised delivery date. Leave absent pickup or cancellation times blank. The script writes local files and prints the alert. It sends no messages and requires no account.

[Python source](delivery_alert.py) · [12 automated tests](test_delivery_alert.py)

This independent portfolio demonstration was prepared with AI assistance. It uses no customer records or internal marketplace systems.
