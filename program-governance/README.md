# Control Room · AI-assisted program governance

**Would you spend THB 120,000 to protect a launch date?** At three days of supplier delay, a THB 70,000 change also protects the date. At four days, it fails. At six days, neither intervention is enough.

[Download the offline dashboard](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/raw/refs/heads/master/program-governance/Control_Room.html) and open it in a browser. No installation, API key or upload is needed. GitHub displays the source if you open the file in the repository.

This independent, AI-assisted prototype uses a **synthetic** customer support rollout, seven workstreams and a 20 June launch target. The figures are scenario estimates. No savings or improvements in live operations have been measured.

## The steering decision

The base budget is THB 6.40M. The current forecast already uses THB 170k of the THB 300k contingency. The sponsor must approve any draw. I would first obtain a written delivery commitment and confirm that the privacy team allows work on synthetic inputs.

| Delay | Wait · THB 6.57M | Expedite · THB 6.69M | Parallel build · THB 6.64M | Cheapest on-time option |
|---|---|---|---|---|
| 2 days | 20 Jun | 20 Jun | 20 Jun | Wait |
| 3 days | 21 Jun | 20 Jun | 20 Jun | Parallel build |
| 4 days | 22 Jun | 20 Jun | 21 Jun | Expedite |
| 6 days | 24 Jun | 21 Jun | 23 Jun | Escalate and replan |

**Why the recommendation flips.** Parallel work accelerates engineering only. At four days, policy review finishes on 15 June. Acceptance needs three more days, then release needs another three. Even an earlier build leaves launch on 21 June. Accelerating access helps both paths, but leaves only THB 10k of reserve. A new supplier quote or extra testing cost could overturn that decision.

```mermaid
flowchart TD
 A[Vendor access] --> B[Data controls]
 A --> C[Workflow build]
 B --> D[Policy review]
 D --> E[Acceptance tests]
 C --> E
 C --> F[Staff training]
 E --> G[Pilot launch]
 F --> G
```

## Try the controls in one minute

1. Select **Parallel build**. Move the delay from three to four days. Follow driver D in the acceptance row. At six days the dashboard escalates.
2. Enter “No longer blocked” in a status note. The classifier flags it because it mishandles negation. Review the evidence and correct the label. An uncertain score always stays visible.
3. Review all seven notes and enter an owner, decision and follow-up date in the rationale field. Approve and export the steering brief. Edit a note or delay to see approval revoked. Downloaded copies cannot be recalled.

## What the model contributes

A local multinomial naive Bayes classifier prioritizes English status notes. It uses word counts, equal priors, Laplace smoothing and a fixed abstention band of ±0.55 log odds. Hover over a label for the matched tokens and score. The score is uncalibrated.

The classifier learned from 32 authored examples. A separate set of 20 synthetic notes contained 10 risks and 10 routine updates. No exact training examples were reused. The keyword baseline looks for blocked, failed, missing, pending or rejected.

| Method | Risks flagged | Risks marked unsure | Risks marked routine | False alarms | Routine notes marked unsure |
|---|---:|---:|---:|---:|---:|
| Keywords | 4 | 0 | 6 | 1 | 0 |
| Classifier | 6 | 4 | 0 | 2 | 3 |

The classifier surfaced two additional risks at the cost of one additional false alarm. Seven notes remained uncertain. The test is small and shares vocabulary with training. All notes require human review. This exercise cannot estimate labor savings or generalization to other teams.

**Decision boundaries.** Fixed formulas compute dates, spend and the cheapest feasible plan. Editing text cannot silently move the budget or schedule. The brief uses a template, shows source IDs and records reviewer choices. A human approves only the brief. This local audit trail is editable and disappears on refresh. It provides no authentication or spending authority.

## Reproduce the results

Run in this folder with Node.js 18+ and Python 3.

```sh
node test.js
python build.py
```

The tests compare all 33 combinations of three interventions and 11 delays against independent closed-form expectations, check dependency drivers and invalid inputs, and reproduce both confusion matrices. The build embeds core.js in ui.html. The generated Control_Room.html runs offline. Optional browser checks use Python Playwright with CHROME set to a Chromium executable and run via python check.py.

The model assumes calendar days, fixed quotes, no extra cost of waiting and sufficient staff. Before a live pilot, validate those assumptions, add authenticated review and durable logs, then compare blinded reviewers with and without triage on real, permissioned updates. Track missed critical risks, false alarms, review time and overrides. Pause the pilot if a critical issue is incorrectly cleared.
