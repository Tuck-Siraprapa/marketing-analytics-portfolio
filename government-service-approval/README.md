# Government digital service request and approval system

**Dataset access • Fictional public agency • AI-assisted portfolio simulation • No production deployment or client sign-off**

**Decision in brief**  
Use one case ID for retries and corrections. Keep the original deadline, block self-approval and roll back a decision if the audit trail fails.

## Who can approve a dataset request?

Business requirements document (BRD)  /  A fictional Thai public agency needs a reliable way to review requests for internal datasets. All roles, rules and examples are illustrative.

### Decision for the service owner

Pilot a single request register with independent approval. Replace email forwarding with one case ID, one assigned owner and a record of each decision. Keep access provisioning manual until the agency can verify that permissions match approved requests.

### What changes for each stakeholder

| Owner | Assumed problem | Business requirement |
| --- | --- | --- |
| B1  Requester | Lost replies lead staff to resend requests. | Track one request through retries and corrections without losing its history. |
| B2  Data owner | A forwarded message can reach someone without decision authority. | Allow only the assigned owner to decide. Prevent self-approval. |
| B3  Auditor | Mailbox searches do not reliably reconstruct a decision. | Show who acted, what changed and when, without copying the purpose into logs. |
| B4  Service lead | A corrected request can hide its original age. | Flag overdue cases using the original submission time. |

### Pilot scope and success measures

Start with one unit and two datasets. Include request intake, correction, status, decision and audit review. Exclude external applicants, automated provisioning and bulk approval. A decision records permission to proceed with a separate fulfilment step.

Measure duplicate cases per distinct submission key, the share of open cases aged 48 hours or more and decisions missing an audit event. Establish the baseline from a manual sample before launch. Proposed release gates appear in the release section.

### Discovery questions before build

Ask owners who covers absences, whether weekends count and which retention schedule applies. Walk through a returned case with a requester and an auditor before approving the workflow.

## From a mailbox to a case register

Process analysis  /  Flowcharts adapted from simplified BPMN diagrams show the assumed current workflow and the proposed review cycle. Each step names the person or system responsible.

### As-Is   /   Email handoffs



```mermaid
flowchart TD
    S((Start)) --> A["Requester • Email request"]
    A --> B["Clerk • Forward email"]
    B --> C{"Owner review"}
    C -->|Return for correction| A
    C -->|Approve or reject| D["Clerk • File reply"]
    D --> E((End))
```

### To-Be   /   One ID across every revision



```mermaid
flowchart TD
    S((Start)) --> A["Requester • Submit or correct request"]
    A --> B["Portal • Save under one case ID"]
    B --> C{"Owner review"}
    C -->|Return for correction| A
    C -->|Approve or reject| D["Portal • Record decision and audit event"]
    D --> E((End))
```

The decision gateway selects one path. A return keeps the case open. Approve and reject both end the review. Validation and access exceptions are detailed in the specifications and test scripts.

### What the workflow must preserve

A correction replaces the submitted purpose under the same ID and increments the version. Keep the original deadline. A change to the dataset requires a new request because the responsible owner may change.

## From tender clauses to test cases

Simulated terms of reference (TOR)  /  The compliance matrix connects each proposed clause to a business need, a functional requirement and its user acceptance testing (UAT) evidence. All clauses are mandatory in this exercise.

| TOR / BRD | Proposed clause | Functional specification (FSD) | UAT |
| --- | --- | --- | --- |
| T1 / B1 | Collect only the data needed for review. | F1  Accept a listed dataset and a purpose of 10–300 trimmed characters. Require the current notice version. | 01, 02 |
| T2 / B1 | Avoid duplicate submissions. | F2  Scope the key to requester and payload. Replay the same response for a retry. Reject changed content under the same key. | 03, 04 |
| T3 / B2 | Restrict reads and decisions. | F3  Requester reads own case. Only the assigned owner may decide. Block self-approval even for a dual-role user. | 05, 06 |
| T4 / B1 | Support corrections. | F4  Return with a reason code. Only the requester can revise a returned purpose. Keep ID and deadline. | 07, 08 |
| T5 / B2 | Prevent competing decisions. | F5  Require the current version and a pending case for a decision. Only one write may succeed. | 09, 10 |
| T6 / B3 | Preserve a decision trail. | F6  Save each change and its audit event together. If the audit write fails, roll back the change. | 11, 12 |
| T7 / B4 | Surface ageing requests. | F7  Flag open cases at 48 elapsed hours. Exclude terminal cases. Show aggregate counts to the service lead. | 13, 14 |
| T8 / B3 | Separate optional consent. | F8  Default survey consent to off. Permit withdrawal independently of the case decision. | 15, 16 |

### Requirements traceability matrix (RTM)

Read each row from left to right for coverage. For a failed test, trace back to the clause and business owner. For example, a stale approval in UAT 09 blocks T5 acceptance and requires a retest of both F5 scenarios.

### Privacy review before pilot

Treat these as proposed PDPA design controls. Ask the privacy lead to confirm lawful basis, notice wording, retention, deletion and access to logs. Acknowledging the notice does not grant survey consent.

## API and data contract

Software requirements specification (SRS)  /  Proposed REST interface. The portal derives requester identity from the authenticated session and owner identity from the dataset register. Clients cannot set either field.

### Operations and failure responses

| Method and route | Contract |
| --- | --- |
| POST /requests | Require Idempotency-Key. Return 201 with id, state and version. Replay the original result for identical retries. Return 409 for key reuse with different data and 422 for invalid input. |
| GET /requests/{id} | Return 200 for requester or assigned owner. Deny other users with 403. Return 401 if unauthenticated. |
| POST /requests/{id}/events | Send action (approve, reject, return or revise), version and required reason or corrected purpose. Return 200 with new state and version. Use 403 for role violations, 409 for stale or invalid transitions, 422 for missing values and 503 for audit failure. |
| PUT /requests/{id}/survey | Requester sends consent as a boolean. Return 200 and record a separate consent event. Do not alter the case version. |

### Data dictionary and source mapping

| Field | Source / type | Rule and destination |
| --- | --- | --- |
| dataset, purpose | Form / strings | Dataset catalogue code and trimmed text → case. Exclude purpose from audit events. |
| notice, consent | Form / string, bool | Notice N1 required. Optional consent defaults to false → consent register. |
| id, version | Portal / string, int | Stable case ID and revision starting at 1. Increment once per workflow change. |
| state, reason | Workflow / enums | PENDING → RETURNED → PENDING or PENDING → APPROVED / REJECTED. Require CLARIFY for return or POLICY for rejection. |
| createdAt, dueAt | Portal / UTC | Set dueAt to createdAt plus 48 hours. Never reset on a correction. |
| actor, action, at | Session and clock | Append actor ID, action, UTC time, case ID, version and resulting state to the audit log. |

### Example exchange   /   synthetic data

POST /requests with key K1 and body {"dataset":"D1","purpose":"Annual review","notice":"N1"} returns 201 {"id":"R1","state":"PENDING","version":1}. The key is retained for the life of the case.

## User acceptance test scripts

Test design only  /  No live system was tested. Reset fixtures for each row. A is the requester, B the assigned owner and C an unrelated user. Start with the example exchange unless a different state is specified.

| UAT | Given and when | Then verify |
| --- | --- | --- |
| 01 | A submits the example exchange to an empty register. | 201, one pending R1 at version 1. |
| 02 | Repeat on fresh fixtures with a blank purpose, unknown dataset or stale notice. | 422 in each run. No case or survey record. |
| 03 | A resends the same K1 request after a timeout. | Same 201 response and ID. No extra case or event. |
| 04 | A reuses K1 with a different valid purpose. | 409. Original purpose unchanged. |
| 05 | C reads R1, then tries to approve it. | 403 twice. No case data or change. |
| 06 | Assign A as owner of A’s own case. A attempts approval. | 403. Case stays pending. Escalate for reassignment. |
| 07 | B returns R1 with CLARIFY. A edits the purpose at version 2. | RETURNED then PENDING at version 3. Original ID and deadline remain. |
| 08 | B requests return without a reason. | 422. No change to state or version. |
| 09 | B sends approve and reject with POLICY concurrently at version 1. | One 200 and one 409. Exactly one terminal decision at version 2. |
| 10 | B approves, then tries to return the approved case at version 2. | 409 on return. Case stays approved. |
| 11 | B rejects with POLICY. Auditor inspects events. | One rejection event with actor B, case, action, time, version and state. No purpose text. |
| 12 | Simulate audit storage failure as B approves. | 503. Neither approval nor event persists. |
| 13 | Read the pending queue at 47h 59m and again at 48h. | Overdue count changes from zero to one. |
| 14 | At 49h inspect one returned and one closed case. | Only the returned case counts as overdue. |
| 15 | Omit survey consent at intake. B approves. | Consent remains false. Approval succeeds. |
| 16 | A opts in, then withdraws after approval. | Consent history shows both events. No survey eligibility or case change after withdrawal. |

## Release and handover

Decision record  /  Proposed controls for a pilot. This is an unexecuted template. No agency, reviewer or supplier has signed off.

### User stories and acceptance criteria

<b>Requester · F2</b>   I want to retry a submission after a connection failure so I can recover my case number. Given an accepted request, when I retry with the same key and content, then the portal returns the original receipt without creating another case.

<b>Owner · F5</b>   I need a decision to stay final when two tabs are open. Given two reviews of the same version, when the first commits, then the second receives a conflict and must reload the case.

### Defect register   /   illustrative entry only

| Reference | Hypothetical failure | Disposition |
| --- | --- | --- |
| D01 • Critical | UAT 12 returns success despite a missing audit event. | Block release. Engineering checks transaction boundaries. QA reruns 11 and 12. |
| New defect | ID, build, test ID, steps, actual vs expected and evidence link | Severity, owner, fix build, retest result, date and reviewer |

### Change request   /   CR01 • pending

Service lead proposes pausing the clock during corrections. This could hide delayed cases. Retain elapsed time for the pilot and report requester waiting time separately. If approved, revise F4 and F7, add pause timestamps, update the queue and rerun 07, 13 and 14.

### Acceptance and sign-off form

Record the build, environment, tester, execution date, actual result and evidence for each UAT row. Require all 16 scenarios to pass, zero open critical or major defects and documented privacy review. Roll back to manual intake if approvals lose their audit trail. Reconcile open case IDs before resuming.

| Approver | Evidence to review | Decision / name / date |
| --- | --- | --- |
| Service owner | Workflow and queue results | Pending / ____ / ____ |
| Privacy lead | Access, notice and retention | Pending / ____ / ____ |
| Acceptance panel | RTM, defect log and retest results | Pending / ____ / ____ |