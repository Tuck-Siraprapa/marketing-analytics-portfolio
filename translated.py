"""AI-generated Python port of three synthetic SQL business rules."""
import sqlite3


def quote(subtotal, seconds_late, collected, cancelled):
    """Non-negative subtotal in cents. Round a half cent up."""
    rate = 10 if subtotal >= 50_000 else 5 if subtotal >= 10_000 else 0
    discount = (subtotal * rate + 50) // 100
    alert = seconds_late > 86_400 and not (collected or cancelled)
    return discount, int(alert)


def reserve(db, order_id, units, fail_after_debit=False):
    """One isolated transaction per command, including an optional test fault."""
    if units <= 0:
        return "INVALID_QUANTITY"
    previous = db.execute(
        "SELECT units FROM reservations WHERE order_id = ?", (order_id,)
    ).fetchone()
    if previous is not None:
        return "OK" if previous[0] == units else "CONFLICT"

    try:
        with db:
            update = db.execute(
                "UPDATE stock SET units = units - ? WHERE sku = 'A' AND units >= ?",
                (units, units),
            )
            if not update.rowcount:
                return "INSUFFICIENT_STOCK"
            if fail_after_debit:
                raise sqlite3.IntegrityError("POSTING_FAILED")
            db.execute("INSERT INTO reservations VALUES (?, ?)", (order_id, units))
    except sqlite3.IntegrityError as exc:
        if str(exc) != "POSTING_FAILED":
            raise
        return "POSTING_FAILED"
    return "OK"
