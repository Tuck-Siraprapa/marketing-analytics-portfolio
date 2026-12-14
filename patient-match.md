# When one lookup matches two patients

**Business requirements document (BRD) · Health data exchange · Version 1.0**

Independent, AI-assisted work sample. The hospitals, identifiers and test cases are fictional. The requirements are proposed and the tests have not been run.

## Decision for the partner hospitals

Hospital A requests a record from Hospital B. Two candidates match the lookup. Choosing the first result could disclose the wrong record. Repeating the search could also create duplicate work for Hospital B.

**Proposed rule.** Withhold both records. Give the requester a case reference and send one case to an authorized identity reviewer at Hospital B. Resolving the identity question does not grant permission to view a clinical record.

The scope begins after an authorized lookup returns two matches and ends with a review decision. Matching algorithms, emergency access and the release of clinical data are outside this example.

## Requirements

| ID | Owner | Required behavior |
| --- | --- | --- |
| R1 | Requesting hospital | For a new case, show “Identity review pending” and the case ID. The API returns only the case ID and status. Both interfaces withhold candidate details. |
| R2 | Exchange service | Create one case per request ID. A retry with the same ID must return the same case and its current status, including after a timeout. |
| R3 | Reviewing hospital | Allow only an authorized identity reviewer at Hospital B to record a decision. Deny other users and leave the case unchanged. |
| R4 | Reviewing hospital | Mark the case confirmed or unresolved. An unresolved case stays on hold. Confirmation permits a separate access check. Neither outcome releases data in this workflow. |
| R5 | Exchange service | Log case creation, denied actions and review decisions. Record the request and case IDs, actor reference, event, outcome and UTC time. Exclude names, identity documents and clinical content. |

## Decisions to settle before development

- **Hospital staff** walk through a disputed match. Who owns the queue, and when should an unresolved case escalate?
- **Privacy and governance leads** confirm the permitted evidence, reviewer roles and retention period before a pilot.
- **System analysts and developers** agree on status codes and the retry rule, then demonstrate the same outcome in the portal and API.

## Data dictionary

| Field | Meaning | Synthetic example |
| --- | --- | --- |
| request_id | Unique lookup reference reused on retries | REQ-017 |
| case_id | Stable reference for the review case | CASE-204 |
| status | Current review state | PENDING, CONFIRMED or UNRESOLVED |
| actor_ref | Service or user reference held in the audit log | REVIEWER-08 |
| event | Action recorded in the audit log | CREATED, DENIED or DECIDED |
| outcome | Result of the action | PENDING, FORBIDDEN, CONFIRMED or UNRESOLVED |
| occurred_at | Time of the action in UTC | 2026-11-03T09:15:00Z |

## Partner user acceptance testing (UAT)

Reset the synthetic data before each test. Configure REQ-017 to return two candidates and create CASE-204. Hospital A checks the screen, the technical team captures the API response, and Hospital B checks the queue and audit trail.

| Test | Setup and action | Pass criteria | Traces to |
| --- | --- | --- | --- |
| T1 | Return two matches for REQ-017. | Both interfaces return only CASE-204 and pending status. Verify one case and one creation event. | R1, R2, R5 |
| T2 | Drop the first response after case creation. Retry REQ-017 twice. | Both retries return CASE-204. The queue and creation log each contain one entry for REQ-017. | R2, R5 |
| T3 | A user without the reviewer role tries to confirm a pending case. | Deny the action, keep the status pending and record one denied event. | R3, R5 |
| T4 | An authorized reviewer cannot establish identity. | Set the case to unresolved, keep both records on hold and log the decision. | R3, R4, R5 |
| T5 | An authorized reviewer confirms the match. | Record confirmation and log the decision. Return no clinical data. A separate access check is still required. | R3, R4, R5 |

**Proposed sign-off.** Require all five tests to pass, zero disclosures and complete audit entries for each event in R5. Both hospital leads review the evidence with the privacy lead. Any failed check blocks sign-off until the team fixes the defect and repeats the affected tests.
