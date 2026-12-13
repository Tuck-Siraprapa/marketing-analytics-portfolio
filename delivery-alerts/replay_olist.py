"""Evaluate the existing daily alert rule against Olist public order and item files.

Use the dates and hours as printed in the source. The demo clock preserves the
same local 09:00 cutoff and calendar dates, without converting Brazilian events
to a different time of day. The output contains only aggregate statistics.
"""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path
from statistics import mean, median

from delivery_alert import BANGKOK, Order, rank

DAY = timedelta(days=1)


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        yield from csv.DictReader(source)


def stamp(value):
    # Tag both orders and snapshots with the same fixed clock. Never shift wall time.
    return datetime.fromisoformat(value).replace(tzinfo=BANGKOK)


def eligible(folder):
    groups = defaultdict(set)
    for item in rows(folder / "olist_order_items_dataset.csv"):
        groups[item["order_id"]].add((item["seller_id"], item["shipping_limit_date"]))
    seen, orders, late = set(), [], set()
    for row in rows(folder / "olist_orders_dataset.csv"):
        key = row["order_id"]
        if key in seen:
            raise ValueError("Repeated order ID")
        seen.add(key)
        if row["order_status"] != "delivered" or len(groups[key]) != 1:
            continue
        seller, deadline = next(iter(groups[key]))
        fields = [row[k] for k in ("order_purchase_timestamp", "order_approved_at",
                  "order_delivered_carrier_date", "order_delivered_customer_date",
                  "order_estimated_delivery_date")]
        if not all([seller, deadline, *fields]):
            continue
        created, approved, scanned, delivered, estimated = map(stamp, fields)
        due = stamp(deadline)
        if not (created <= approved <= scanned <= delivered and
                approved <= due and due.date() <= estimated.date()):
            continue
        orders.append(Order(key, created, due, estimated.date(), scanned, None))
        # Final delivery is reserved for scoring, never an input to rank().
        if delivered.date() > estimated.date():
            late.add(key)
    if not orders:
        raise ValueError("No eligible deliveries")
    return len(seen), orders, late


def replay(orders, hour=9):
    # Advance the clock one day at a time. Only add orders once they exist.
    pending = sorted(orders, key=lambda o: o.created, reverse=True)
    day = pending[-1].created.date()
    last = max(o.pickup.date() for o in pending)
    first = {k: {} for k in ("immediate", "wait_24h", "priority")}
    daily = []
    active = {}
    while day <= last:
        cutoff = datetime.combine(day, time(hour), tzinfo=BANGKOK)
        while pending and pending[-1].created <= cutoff:
            order = pending.pop()
            active[order.key] = order
        active = {k: o for k, o in active.items() if o.pickup > cutoff}
        counts, queue = rank(list(active.values()), cutoff)
        flagged = {"immediate": [k for k, o in active.items() if o.due < cutoff],
                   "wait_24h": [k for k, o in active.items() if o.due + DAY < cutoff],
                   "priority": [item["order_id"] for item in queue]}
        assert counts["overdue"] == len(flagged["immediate"])
        assert counts["past_grace"] == len(flagged["wait_24h"])
        daily.append({"day": day, **{k: len(ids) for k, ids in flagged.items()}})
        for policy, ids in flagged.items():
            for key in ids:
                first[policy].setdefault(key, day)
        day += DAY
    return daily, first


def evaluate(folder):
    source, orders, late = eligible(folder)
    print(f"{source:,} source orders, {len(orders):,} eligible, {len(late):,} late")
    for hours in (0, 24):
        subset = {o.key for o in orders if o.pickup > o.due + timedelta(hours=hours)}
        print(f"Continuous >{hours}h | {len(subset):,} flagged, {len(subset & late):,} late, "
              f"{len(subset - late):,} on time")
    daily, first = replay(orders)
    promises = {o.key: o.promise for o in orders}
    print(f"Daily 09:00 | {daily[0]['day']} through {daily[-1]['day']} | {len(daily)} calendar days")
    for policy, alerts in first.items():
        counts = [r[policy] for r in daily]
        on_time = {k for k, day in alerts.items() if day <= promises[k]}
        early = {k for k, day in alerts.items() if day < promises[k]}
        print(f"{policy} | queue mean {mean(counts):.2f} per day, median {median(counts)}, peak {max(counts)}")
        print(f"  {sum(counts):,} order-days, {len(alerts):,} unique orders, {len(late & alerts.keys()):,} eventually late")
        print(f"  {len(on_time):,} first flagged by promised date, {len(on_time & late):,} late "
              f"({len(on_time & late)/len(late):.2%} of all late deliveries)")
        print(f"  {len(early & late):,} late deliveries flagged before the promised date")
    return daily, first


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Folder with the extracted Olist orders and items CSVs")
    evaluate(parser.parse_args().folder)
