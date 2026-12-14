-- Synthetic source rules. Integer cents, elapsed seconds, one SKU.
-- A caller inserts a command into a view. Only the business tables persist.
CREATE TABLE stock (sku TEXT PRIMARY KEY, units INTEGER NOT NULL CHECK(units >= 0));
INSERT INTO stock VALUES ('A', 10);
CREATE TABLE reservations (
    order_id TEXT PRIMARY KEY, units INTEGER NOT NULL CHECK (units > 0)
);

CREATE TABLE orders (
    subtotal INTEGER, seconds_late INTEGER, collected INTEGER, cancelled INTEGER
);
CREATE VIEW quote AS
WITH amounts AS (
    SELECT *,
        CASE WHEN subtotal >= 50000 THEN 10
             WHEN subtotal >= 10000 THEN 5 ELSE 0 END AS rate
    FROM orders
)
SELECT (subtotal * rate + 50) / 100 AS discount_cents,
       CASE WHEN seconds_late > 86400 AND collected = 0 AND cancelled = 0
            THEN 1 ELSE 0 END AS alert
FROM amounts;

CREATE VIEW request AS
    SELECT NULL AS order_id, NULL AS units, NULL AS fail_after_debit;
CREATE TRIGGER reserve INSTEAD OF INSERT ON request BEGIN
    SELECT CASE
        WHEN NEW.units <= 0 THEN RAISE(ABORT, 'INVALID_QUANTITY')
        WHEN EXISTS (SELECT 1 FROM reservations
                     WHERE order_id = NEW.order_id AND units != NEW.units)
            THEN RAISE(ABORT, 'CONFLICT')
        WHEN EXISTS (SELECT 1 FROM reservations WHERE order_id = NEW.order_id)
            THEN RAISE(IGNORE)
        WHEN NEW.units > (SELECT units FROM stock WHERE sku = 'A')
            THEN RAISE(ABORT, 'INSUFFICIENT_STOCK')
    END;
    UPDATE stock SET units = units - NEW.units WHERE sku = 'A';
    -- Fault injection between the two writes tests statement atomicity.
    SELECT CASE WHEN NEW.fail_after_debit THEN RAISE(ABORT, 'POSTING_FAILED') END;
    INSERT INTO reservations VALUES (NEW.order_id, NEW.units);
END;
