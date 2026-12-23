# When should a pickup alert skip the wait?

**Independent logistics analysis · Siraprapa Sanpa-arsa · 727-day historical replay**

A targeted exception flagged **77 more late deliveries** by the promised date while adding **0.17 orders per day** to the average review queue. A hub pilot should test whether the earlier alerts leave enough time to act.

| Alert rule | Late orders flagged by promised date | Share of 6,458 late orders | Average daily queue |
|---|---:|---:|---:|
| 24-hour wait | 1,163 | 18.0% | 28.30 |
| Targeted exception | 1,240 | 19.2% | 28.47 |

### What changed

The baseline waited 24 hours after the carrier handoff deadline before flagging an overdue pickup. The revised rule waived the wait only when pickup was overdue and delivery was due by the next day. The replay covered 93,757 single-seller orders from the [Olist Brazilian e-commerce dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).

### What the replay cannot tell us

The revised rule missed 5,218 late orders by the promised date. An alert on that date may arrive too late for staff to intervene. The queue measures volume. Handling time and the impact on actual deliveries remain unknown.

### Proposed pilot

Pair similar hubs by volume and historical delays. Randomly assign one hub per pair to the new rule. Record alert, action and delivery times. Compare the share of alerts before the last feasible intervention, minutes per review and on-time delivery across eligible orders. Check peak days separately.

### Calculation code

[One-page HTML report and JavaScript calculations](./Olist_Delivery_Alerts.html) · Download the raw file and open it in a browser to expand the calculations. The code uses aggregate replay totals. It does not run the original order-level pipeline.

```python
late, baseline, revised = 6458, 1163, 1240
print(f"Coverage: {baseline/late:.1%} to {revised/late:.1%}")
print(f"Change: {100*(revised-baseline)/late:.1f} percentage points")
print("Additional late orders flagged:", revised-baseline)
print("Late orders missed:", late-revised)
print(f"Daily queue change: {28.47-28.30:.2f}")
```
