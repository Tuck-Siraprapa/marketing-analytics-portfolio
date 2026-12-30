# Should three hospitals invest in appointment reminders?

**Siraprapa Sanpa-arsa · Independent, AI-assisted strategy case · Thailand**

Fictional hospital network. All volumes, scores, costs and thresholds are assumptions. No patient data or internal hospital information was used. The proposal has not been implemented.

**Decision requested** — Authorize up to THB 120,000 for discovery. Hold the remaining THB 960,000 until all three sites agree on what counts as a completed visit, verify outreach permissions and show that a controlled pilot can distinguish a worthwhile lift from noise.

The proposed pilot compares a simple reminder and rescheduling option with usual practice. Defer predictive targeting. A model can identify likely absences without identifying who will respond to a reminder. First establish whether outreach changes attendance at all.

[Download the interactive financial model](Hospital_Strategy.html) and open the saved HTML in a browser. It runs offline. [Review the proposed patient identity controls](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/blob/health-data-brd/patient-match.md).

## 1. What would pay for the pilot?

Assume 30,000 eligible bookings per month across three hospitals. Over six months, 90,000 bookings receive the intervention and 90,000 receive usual care. At THB 1,200 contribution per additional visit, **900 additional visits cover THB 1.08M**, equivalent to a 1.00 percentage point increase in the intervention arm.

| Attendance lift | Extra visits | Net contribution after costs | ROI |
|---|---:|---:|---:|
| 0.60 pp | 540 | −THB 432,000 | −40% |
| 1.00 pp | 900 | THB 0 | 0% |
| 1.30 pp | 1,170 | THB 324,000 | 30% |
| 1.60 pp | 1,440 | THB 648,000 | 60% |

**Cost assumptions.** Discovery costs THB 120,000. Integration, testing and training cost THB 600,000. Operations cost THB 60,000 per month for six months. Include the full setup cost in the pilot decision. These figures exclude future rollout costs.

**Stress test.** At 1.30 pp, the projected surplus disappears if contribution falls below THB 923.08 per visit. At THB 900, the pilot loses THB 27,000. Finance should verify contribution after variable costs, payer adjustments and displaced visits before approval. If a replacement patient would have filled the slot anyway, do not count the original attendance as a full incremental visit.

At 600 avoided manual calls per month and three minutes per call, the team could reclaim 30 hours per month. Track time separately and assign no cash savings unless staffing costs actually change.

## 2. Where to invest first

Score each option from 1 to 5. Higher scores mean greater value, easier delivery, more reliable inputs or lower residual risk. Weights reflect a first pilot with limited staff. Clinical and privacy leads can veto an unsafe proposal regardless of score.

| Use case | Value 40% | Feasibility 25% | Readiness 20% | Safety 15% | Weighted score |
|---|---:|---:|---:|---:|---:|
| Reminders and rescheduling | 5 | 4 | 4 | 4 | 4.40 |
| Waiting-time dashboard | 4 | 5 | 3 | 5 | 4.20 |
| Billing reconciliation | 4 | 3 | 4 | 4 | 3.75 |
| Capacity forecasting | 4 | 3 | 3 | 4 | 3.55 |
| AI documentation support | 5 | 2 | 2 | 1 | 3.05 |

The lead is fragile. Reducing reminder readiness from 4 to 3 produces a tie. If contact permissions cannot be verified, pause outreach and prioritize waiting-time reporting after validating arrival and service timestamps. Billing needs a common adjustment codebook. Forecasting needs comparable capacity histories. Clinical documentation requires a separate review of accuracy and oversight.

## 3. Data maturity assessment

Use a four-level scale, from 1 for ad hoc work through 2 for repeatable site practice, 3 for a shared standard and 4 for monitored performance. Scores below are hypotheses for discovery. Require evidence from each hospital before accepting a network score.

| Capability | Assumed → target at month 12 | Evidence to request and gap to close |
|---|---|---|
| Data ownership | 1 → 3 | Review issue logs and appoint one accountable owner per domain. |
| Data quality | 2 → 4 | Reconcile booking totals daily and monitor unresolved statuses. |
| Architecture and integration | 2 → 3 | Map local status codes to one versioned appointment contract. |
| Analytics | 2 → 3 | Recalculate attendance from source extracts and resolve denominator differences. |
| AI readiness | 1 → 2 | Check label availability and record a baseline before fitting any model. |
| Privacy and access | 2 → 4 | Test role permissions, suppression lists, revocation and audit coverage. |
| Data literacy | 2 → 3 | Ask site leads to interpret the same report and explain discrepancies. |

## 4. Architecture and accountability

**Source systems.** Each hospital retains contact details in its own scheduling system. A site service checks current outreach eligibility immediately before sending. Hold ambiguous identities, duplicate requests and missing permissions for local review. Send no diagnosis in reminders.

**Integration.** Map local events to site ID, tokenized booking and patient keys, event time, status and contract version. Deduplicate retries by site and event ID. Link reschedules to the original booking. Quarantine unknown codes and reconcile source totals before refreshing the shared warehouse.

**Consumption.** Restrict tokenized events to approved analysts. Join site-level contribution estimates from finance and publish aggregate attendance, cost and exception rates. Log access, review permissions monthly and agree on retention with privacy leads before ingestion.

| Decision | Accountable | Responsible | Consulted | Informed |
|---|---|---|---|---|
| Attendance definition | Operations director | Site data stewards | Clinical leads | Data council |
| Data contract and reconciliation | IT director | Data engineering | Stewards | Operations |
| Outreach controls | Privacy lead | Site administrators | Clinical leads | Data council |
| Pilot economics | Finance director | Analysts | Operations | Executive sponsor |
| Expansion | Executive sponsor | Data council | Finance, privacy, clinical leads | Site managers |

**Escalation.** A wrong-recipient incident stops outreach immediately. Notify privacy and operations leads, preserve audit evidence and require approval before restarting. If completeness falls below 99.5% or totals disagree, withhold the affected report. The site steward investigates within one working day. Escalate unresolved exceptions to the data council after two working days.

## 5. Twelve-month roadmap

| Period | Deliverable | Release condition |
|---|---|---|
| Months 1–3 | Discovery, maturity interviews and baseline | All sites sign the KPI definition. Finance validates margin and analysts check sample size. |
| Months 4–6 | Common data contract, controls and staff training | Pass two weeks of daily reconciliation, retry tests and permission checks. |
| Months 7–9 | Start randomized pilot across sites | Monitor safety weekly. Check delivery failures and staff workload without selecting winners early. |
| Months 10–12 | Complete six months of enrollment and prepare the investment review | Freeze the analysis after the last 14-day follow-up. Defer expansion until outcomes mature. |

## 6. Measure the decision

Randomize patients 1:1 within site and specialty. Keep returning patients in the same arm. Freeze eligible bookings before outreach and count one completed visit per original booking within 14 days of its scheduled date. Include failed message deliveries in the assigned arm. Monitor cross-site duplicates and compare total visits per available slot to detect displacement.

**Primary KPI.** Subtract the control completion rate from the intervention completion rate. Report the absolute difference and a 95% interval clustered by patient. Before launch, use baseline repeat visits and site mix to simulate power. At 85% baseline attendance and 90,000 independent bookings per arm, the approximate 95% half-width is 0.33 pp. Even a 1.30 pp estimate could leave the lower bound below 1.00 pp. Repeated bookings may widen it further.

**Decision rule.** Expand only if the lower bound exceeds the recalculated break-even lift, capacity checks support incremental volume, safety checks pass and rollout economics remain positive. Stop for futility if the upper bound falls below break-even. Otherwise hold funding and reassess precision and cost. Review complaints, opt-outs, staff minutes, access incidents and completion gaps by site and language alongside attendance.
