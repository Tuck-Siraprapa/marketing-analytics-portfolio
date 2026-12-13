"""Rank pending handoffs at a Bangkok reporting cutoff. No messages are sent."""
import argparse
import csv
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import re

BANGKOK = timezone(timedelta(hours=7))
EXAMPLE = "2026-12-13T09:00+07:00"
SCHEMA = ("order_id", "created_at", "handoff_due", "promised_date", "pickup_at", "canceled_at")


def local_time(value):
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise ValueError("Each timestamp needs a UTC offset")
    return stamp.astimezone(BANGKOK)


@dataclass(frozen=True)
class Order:
    key: str
    created: datetime
    due: datetime
    promise: date
    pickup: datetime | None
    canceled: datetime | None


def read_orders(path):
    orders = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        if tuple(rows.fieldnames or ()) != SCHEMA:
            raise ValueError("Use the column names and order in orders.csv")
        for line, row in enumerate(rows, 2):
            try:
                if None in row or None in row.values():
                    raise ValueError("Inconsistent number of fields")
                key = row["order_id"]
                if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,49}", key):
                    raise ValueError("Invalid order ID")
                if key in orders:
                    raise ValueError("Duplicate order ID")
                order = Order(key, local_time(row["created_at"]), local_time(row["handoff_due"]),
                              date.fromisoformat(row["promised_date"]),
                              local_time(row["pickup_at"]) if row["pickup_at"] else None,
                              local_time(row["canceled_at"]) if row["canceled_at"] else None)
                if order.created > order.due or order.due.date() > order.promise:
                    raise ValueError("Expected creation, handoff deadline and promise in that order")
                if any(stamp and stamp < order.created for stamp in (order.pickup, order.canceled)):
                    raise ValueError("Event predates order")
                orders[key] = order
            except ValueError as exc:
                raise ValueError(f"Row {line} — {exc}") from exc
    if not orders:
        raise ValueError("No orders in source. Check the export before reporting a clear queue")
    return list(orders.values())


def rank(orders, cutoff, grace=24):
    """Only use events visible at the cutoff. A scan at the cutoff closes the handoff."""
    if cutoff.tzinfo is None or grace < 0:
        raise ValueError("Supply an offset-aware cutoff and nonnegative grace hours")
    cutoff = cutoff.astimezone(BANGKOK)
    counts = dict(source=len(orders), future=0, canceled=0, collected=0, not_due=0,
                  overdue=0, past_grace=0, urgent=0, waiting=0)
    ranked = []
    for order in orders:
        if order.created > cutoff:
            counts["future"] += 1
        elif order.canceled and order.canceled <= cutoff:
            counts["canceled"] += 1
        elif order.pickup and order.pickup <= cutoff:
            counts["collected"] += 1
        elif order.due >= cutoff:
            counts["not_due"] += 1
        else:
            counts["overdue"] += 1
            delay = cutoff - order.due
            past_grace = delay > timedelta(hours=grace)
            counts["past_grace"] += int(past_grace)
            days = (order.promise - cutoff.date()).days
            if days <= 1:
                counts["urgent"] += 1
                action = "Escalate missed promise" if days < 0 else "Confirm pickup now"
            elif past_grace:
                action = "Verify pickup history"
            else:
                counts["waiting"] += 1
                continue
            ranked.append((order.promise, order.due, order.key, delay, action))
    ranked.sort(key=lambda item: item[:3])
    queue = [dict(rank=i, order_id=key, promised_date=promise.isoformat(),
                  hours_past_handoff=round(delay.total_seconds() / 3600, 2), action=action)
             for i, (promise, _, key, delay, action) in enumerate(ranked, 1)]
    return counts, queue


def report(orders, cutoff, grace, output):
    counts, queue = rank(orders, cutoff, grace)
    stamp = cutoff.astimezone(BANGKOK).strftime("%d %b %Y, %H:%M Bangkok")
    alert = (f"{stamp} | {len(queue)} orders to review. "
             f"{counts['urgent']} due by tomorrow.")
    if queue:
        top = queue[0]
        alert += f" {top['order_id']} first. {top['action']} (promised {top['promised_date']})."
    else:
        alert = f"{stamp} | No orders require review under this rule."
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    columns = ("rank", "order_id", "promised_date", "hours_past_handoff", "action")
    with (output / "queue.csv").open("w", newline="", encoding="utf-8") as dest:
        writer = csv.DictWriter(dest, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(queue)
    lines = ["# Carrier handoff review", "", "> " + alert, "",
             "| Rank | Order | Promised date | Hours past handoff | Action |",
             "| ---: | --- | --- | ---: | --- |"]
    for item in queue:
        lines.append("| {rank} | {order_id} | {promised_date} | {hours_past_handoff:g} | {action} |".format(**item))
    lines += ["", "## Review volume", "",
              f"- Immediate review would flag all {counts['overdue']} open orders past the handoff deadline.",
              f"- Waiting more than {grace} hours would flag {counts['past_grace']}.",
              f"- Adding a delivery-date check brings the queue to {len(queue)}. "
              f"Another {counts['waiting']} remain on watch.", "",
              "## Input reconciliation", "",
              "{source} rows = {future} future + {canceled} canceled + {collected} collected + "
              "{not_due} with handoff still on time + {overdue} overdue.".format(**counts), "",
              "Confirm pickup records before attributing a delay to a seller."]
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (output / "alert.txt").write_text(alert + "\n", encoding="utf-8")
    return alert


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orders", type=Path, default=Path(__file__).with_name("orders.csv"))
    parser.add_argument("--as-of", default=EXAMPLE, help="ISO timestamp with UTC offset, or now")
    parser.add_argument("--grace", type=int, default=24, help="Hours to wait for nonurgent orders")
    parser.add_argument("--output", type=Path, default=Path("output"))
    args = parser.parse_args()
    try:
        cutoff = datetime.now(BANGKOK) if args.as_of == "now" else local_time(args.as_of)
        print(report(read_orders(args.orders), cutoff, args.grace, args.output))
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
