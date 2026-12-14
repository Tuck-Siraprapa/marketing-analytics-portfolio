# Reproduced test results

Run `python3 run_demo.py` from the checked-out branch to regenerate this report.

**14 automated tests passed.** The separate scenario comparisons below use the same 30 fixtures throughout.

| Version | Matches | Mismatches |
| --- | ---: | ---: |
| Original Python translation | 30/30 | 0 |
| Three deliberate faults | 26/30 | 4 |
| After changing posting | 28/30 | 2 |
| After changing tier | 29/30 | 1 |
| After changing pickup | 30/30 | 0 |

## Four mismatches from three faults

The stock checks include every intermediate state. For the prior-commit case, the same error message hides a difference in the final quantity.

| Scenario | SQL reference | Faulty Python |
| --- | --- | --- |
| discount/50000 | 5000 cents | 2500 cents |
| alert/86400/0/0 | No alert | Alert |
| stock/failure_retry | POSTING_FAILED (10 units) → OK (6 units) | POSTING_FAILED (6 units) → OK (2 units) |
| stock/prior_commit | OK (8 units) → POSTING_FAILED (8 units) | OK (8 units) → POSTING_FAILED (5 units) |

## SQL context retrieval

The expected section ranked first on **10/12** hand-written probes. The corpus consists of six labeled sections of a single SQL file. The probes are a diagnostic set, separate from the repair queries.

| Question | Expected | First result | Match |
| --- | --- | --- | --- |
| Which fields define a reservation in the schema? | stock and reservations schema | inventory debit and posting failure | No |
| How many units are initially in stock? | stock and reservations schema | insufficient stock | No |
| Where is the discount rounding formula? | discount tiers and rounding | discount tiers and rounding | Yes |
| Which subtotal qualifies for rate 10? | discount tiers and rounding | discount tiers and rounding | Yes |
| How many seconds late trigger a pickup alert? | late pickup alert | late pickup alert | Yes |
| What if the order is already collected or cancelled? | late pickup alert | late pickup alert | Yes |
| Which rule detects a conflict on replay? | request validation and replay | request validation and replay | Yes |
| Where does an invalid quantity get rejected? | request validation and replay | request validation and replay | Yes |
| What signals insufficient stock? | insufficient stock | insufficient stock | Yes |
| Can a customer reserve more than we have? | insufficient stock | insufficient stock | Yes |
| What happens when posting fails after the debit? | inventory debit and posting failure | inventory debit and posting failure | Yes |
| Where is the stock update before the second write? | inventory debit and posting failure | inventory debit and posting failure | Yes |

[Per-case outputs and stock states](results.json) · [Recorded edits](repair_steps.json) · [Method and limits](README.md)
