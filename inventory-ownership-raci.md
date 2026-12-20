# Daily inventory report | Data ownership and escalation

**Illustrative RACI matrix for synthetic data** · [Field mapping and business glossary](daily-inventory.md)

A missing stock count can make a store look sold out. The report must preserve the difference between an unknown balance and a confirmed zero. This example assigns responsibility for the daily report at the store, product and local business date level.

## Who makes each decision?

**R** performs the work. **A** answers for the decision. **C** provides input before action. **I** receives the outcome.

| Activity | Data owner (inventory lead) | Data steward (inventory analyst) | Data engineer | Store manager |
|---|:---:|:---:|:---:|:---:|
| Approve definitions and release rules | A | R | C | C |
| Maintain the glossary and field mapping | A | R | C | I |
| Run validation and log rejected keys | I | A | R | I |
| Investigate a missing closing balance | I | A | C | R |
| Correct a feed error and rerun checks | I | A | R | C |
| Authorise release after a blocked run | A | R | C | I |

## How to handle an exception

- **Missing snapshot.** Keep the sale, leave closing units null and set the missing-stock flag. The steward asks the store manager to confirm the count. A recorded zero stays zero without a flag.
- **Duplicate snapshot or sales mismatch.** Stop publication and retain the last accepted report. The engineer logs affected keys and corrects the feed. The steward verifies unique keys and zero sales variance before requesting owner approval.
- **Correction.** Record the run ID, source versions, affected dates, reconciliation totals and sign-off. Notify store managers when the corrected report replaces the prior version.

## What the steward reports

Track the share of sales keys missing a closing snapshot, the number of blocked runs and the age of unresolved exceptions. Escalate unresolved items at the next daily review. These are proposed measures for this example.
