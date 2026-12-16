# Daily inventory report | Source-to-target mapping

**Illustrative specification · Synthetic data**  
A store manager needs sales and closing stock side by side, including days with stock but no sales. The report must distinguish missing stock data from zero stock.

**Target** `daily_inventory` contains one row per store, product and local business date. Inputs are completed sales lines and daily closing snapshots. Each store supplies a local business date. Returns are outside this example.

| Source field | Transformation | Target field | Quality check |
|---|---|---|---|
| Both feeds: `store_id`, `product_id`, `business_date` | Take the union of distinct keys from both feeds. Left join each prepared dataset on all three fields. | Same three fields | Reject null keys. Enforce a unique composite key. |
| `sales.line_id`, `version`, `qty` | Keep the latest version per line, then sum quantity per key. Use zero for absent sales only after the sales feed is complete. | `units_sold` | Block conflicting versions. Reconcile units by store and date against current source lines. |
| `stock.on_hand` | Keep one closing snapshot per key. Never sum stock across sales lines or dates. | `closing_units` | Block duplicate snapshots. Preserve a missing balance as null. |
| Presence of a stock row | Flag a missing snapshot for review. | `stock_missing` | A recorded zero must have a false flag. |

## Acceptance tests

| Scenario | Expected result |
|---|---|
| Two sales of 4 and 7 units, closing balance 19 | One row with 11 sold and 19 remaining. A balance of 38 fails. |
| A late correction changes 7 to 5 | Rebuild affected keys and replace prior totals. The row shows 9 sold and 19 remaining. Replaying the backfill changes no rows. |
| Stock only, with a complete sales feed | Retain the key with zero sold. An incomplete sales feed blocks publication. |
| Sale with no snapshot | Keep the sale, leave closing units null and flag the exception. |
| Duplicate closing snapshot or unmatched sales total | Stop publication, log the failing keys and retain the last accepted report. |

**Business glossary**  
**Units sold** counts completed units for the day after corrections. **Closing units** measures stock at day end. **Backfill** recomputes prior dates from corrected inputs. If a correction changes a key, rebuild both the old and new keys and remove obsolete rows.

**Release checks** · Require unique keys and no sales variance. Record the run ID, source versions, affected dates, rejected keys and reconciliation totals. Publish the validated replacement in one transaction.
