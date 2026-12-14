# Can a migration return the right error and still lose stock?

Yes. Start with 10 units, reserve two, then simulate a failure while reserving another three. Both versions report `POSTING_FAILED`. The reference keeps **8 units**. A version that commits the debit too early leaves **5**. A test that checks only the return value misses the loss.

This AI-assisted work sample compares [three synthetic SQL rules](reference.sql) with an [AI-generated Python translation](translated.py). Each inventory scenario runs in a fresh in-memory SQLite database for each implementation. The comparison checks the status, remaining units and all reservation rows after every command, including retries.

## Results

| Rule | Cases | Python matches | Matches with seeded defects |
| --- | ---: | ---: | ---: |
| Discount tiers and rounding | 10 | 10 | 9 |
| Late pickup alerts | 10 | 10 | 9 |
| Stock reservation and rollback | 10 | 10 | 8 |
| **Total** | **30** | **30 (100%)** | **26 (86.7%)** |

[Compare the implementations](compare.py) · [Inspect the tests](test_migration.py) · [See every input case and result](results.json) · [View CI runs](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/actions/workflows/migration-checks.yml?query=branch%3Amigration-validation)

## What the tests catch

- **Discount threshold.** A subtotal of 50,000 cents earns 10%. Changing `>=` to `>` halves the discount at that exact amount. Amounts use integer cents with half-up rounding.
- **Pickup deadline.** An open, nonurgent order triggers an alert only after 86,400 seconds. A comparison using `>=` fires one second too early. Collected and cancelled orders stay out of the queue.
- **Transaction rollback.** If posting fails after the stock debit, the transaction must undo that debit and preserve earlier commits. Two cases exercise this rule, one with a retry and one with a previous reservation.

The three defects are deliberate negative controls in the comparison script. They demonstrate which failures the tests can detect. The two scores compare code variants. They do not estimate model accuracy or measure the effect of a prompt change.

## Run locally

Use Python 3.11 or newer with SQLite support. The local commands use only the standard library.

```bash
python -m unittest -v
python compare.py
```

The first command runs eight tests, including independent expectations for the reference and checks for stock conservation. The second prints mismatches and regenerates `results.json`. CI runs the same suite with pytest and checks that the tracked results reproduce exactly.

## Scope

The synthetic source rules, translation and test suite were prepared with AI assistance. The fixtures are fixed and use no customer data. The example covers one item, serial requests and one database engine. A real migration would also need domain-approved fixtures, cross-module calls, concurrent transactions and comparison against the actual source platform. A passing run establishes agreement only on the cases shown here.
