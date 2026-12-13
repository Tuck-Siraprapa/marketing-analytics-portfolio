# Which orders should operations check first?

**Check D104 first.** Its carrier pickup is only three hours overdue, but delivery is due today. A blanket 24-hour wait would hide it from the morning queue.

The script turns a daily order export into a ranked [review queue](output/queue.csv), a [short alert](output/alert.txt) and a [reconciliation report](output/report.md). The preview below uses ten synthetic orders. The separate [historical replay](#historical-replay) covers 93,757 eligible Olist deliveries.

![Sample daily pickup alert at 09:00 Bangkok. Five orders need review and three are due by tomorrow. Check D104 first.](output/alert.png)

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
python3 preview.py
python3 -m unittest -v
```

Open `output/preview.html` to see the alert. For a comparison, remove the grace period or change the report cutoff.

```bash
python3 delivery_alert.py --grace 0 --output immediate
python3 delivery_alert.py --as-of 2026-12-13T07:00+07:00 --output early
```

For a new daily snapshot, supply an export matching [orders.csv](orders.csv) and use `--as-of now`. Each order needs a unique ID, offset-aware timestamps and a promised delivery date. Leave absent pickup or cancellation times blank. The script writes local files and prints the alert. It sends no messages and requires no account.

[Python source](delivery_alert.py) · [12 automated tests](test_delivery_alert.py)

## Historical replay

**Checking promised dates identified 77 more late deliveries by the promised date than waiting 24 hours alone.** Average queue size rose from 28.30 to 28.47 orders per morning. This measures earlier detection. The historical data cannot tell us how many delays an intervention would prevent.

| Rule at 09:00 each day | Mean orders per queue | Unique late deliveries flagged by promise date | Share of 6,458 late deliveries |
| --- | ---: | ---: | ---: |
| Review every overdue handoff | 36.89 | 1,533 | 23.74% |
| Wait more than 24 hours | 28.30 | 1,163 | 18.01% |
| Wait 24 hours unless due by tomorrow | 28.47 | 1,240 | 19.20% |

I would use the combined rule if staff can check about 29 orders on an average day. A higher-capacity team could review every overdue handoff to catch more late deliveries. Even the broadest rule misses most delays. A useful next test would add signals after pickup, such as a long gap between carrier scans.

### How to reproduce the comparison

Download the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and extract the orders and order items CSVs into a folder. The [replay script](replay_olist.py) takes the folder path as its only argument.

```bash
python3 replay_olist.py ~/Downloads/olist
```

- **Cohort.** Start with 99,441 orders. Keep delivered orders with one seller, one shared handoff deadline and valid timestamps. The 93,757 eligible orders exclude cancellations. A delivery is late if it arrives after the promised calendar date.
- **Clock.** Replay 727 daily snapshots, from 15 September 2016 through 11 September 2018. Read source timestamps as local wall time. A pickup after the cutoff remains invisible until a later snapshot. The actual delivery date is used only to score results.
- **Workload.** Count an open order on each day it appears. The denominator includes quiet days. For coverage, count each order only once and require its first alert on or before the promised date.
- **Why daily counts differ from a continuous check.** An order may miss handoff and be picked up before the next 09:00 check. With exact timestamps, 8,628 orders missed the handoff deadline and 4,316 missed it by over 24 hours. Of those 4,316 orders, 3,006 still arrived on time. Check pickup records before attributing delays to sellers.

The code and write-up were prepared with AI assistance. The sample orders are fictional. Only aggregate historical results are shown. Olist's source data are available under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
