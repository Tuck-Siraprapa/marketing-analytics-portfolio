# SQL-to-Python review rubric

**Task.** Check whether a Python translation preserves the behavior of the [reference SQL](reference.sql). Score one scenario at a time on the same commit and fixture. Use [the tests](test_migration.py) and [recorded results](RESULTS.md) as evidence. Run `python3 run_demo.py` to reproduce the comparison.

| Criterion | Pass | Fail example |
| --- | --- | --- |
| Correctness | Returned values match the SQL and independent expectations at each boundary. | A 50,000-cent purchase receives a 2,500-cent discount instead of 5,000. |
| State changes | Stock and reservation records match after every operation, including retries. | A failed second reservation leaves 5 units instead of 8. |
| Error handling | The error or success status and retry behavior match the reference. | A retry after a failed write gives a different result. |
| Code quality | The patch fixes the rule for general inputs, keeps tests intact and introduces no regression. | It hard-codes a fixture, bypasses a check or breaks a passing case. |

**Decision.** Mark each criterion pass, fail or N/A with a reason. Fail a scenario on any applicable failure. If evidence is missing or the reference conflicts with the specification, hold for adjudication. Record the first divergent step and the expected and actual values. Review code quality manually once per patch and carry that verdict to affected scenarios.

**Calibration example.** Both versions return `POSTING_FAILED` in `stock/prior_commit`. The faulty version persists a debit, so the state check fails and the scenario fails. A matching error alone cannot establish correctness.

**Second review.** Two reviewers independently score the same blinded sample across all three rule families, including passing cases. Log reviewer ID, commit, case, criterion scores, verdict, evidence and active seconds. Compare verdicts before discussing differences. Report exact agreement as matching verdicts divided by paired reviews, with counts. Divide total active minutes by completed reviews for average handling time. Exclude queue time. Resolve disagreements against the reference and rerun affected cases after rule changes.

**Scope.** This protocol supplements the automated checks. The 30 fixed scenarios measure behavior on these fixtures. Human agreement and handling time have not been measured.
