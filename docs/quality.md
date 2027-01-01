# Requirements, risk register and verification record
Version 1.1.0 · 1 January 2027 · Scope: local research demonstration

## Requirements and test traceability

Each API test name below has the prefix test_ in tests/test_api.py. UI checks are in tests/browser.py.

| ID | Acceptance condition | Verification |
|---|---|---|
| R1 | Both CSV files download unchanged, decode as 100 Hz, 1,000 rows, match sample 101 and have matching SHA-256. Unknown name returns 404. | roundtrip, unknown |
| R2 | Reject missing or incorrect header, wrong encoding, incomplete data, extra fields, incorrect media type or >50,000 CSV bytes. | empty, header, encoding, short, extra, type, limit |
| R3 | Reject repeated or irregular time steps, missing, nonfinite or out-of-range amplitudes. | duplicate, gap, missing, nan, inf, range |
| R4 | A valid-looking edited value cannot pass fixture comparison. Rejected data does not create an event. | altered and reject helper |
| R5 | Return newest eight metadata events across clients. Report failed database writes as HTTP 503. | order, storage |
| R6 | Render three traces, hide one, select a 1 s window and advance cursor to 1.00 s. No horizontal page overflow on initial loaded view. | Chromium at 1280 and 390 CSS pixels |
| R7 | Hide stale plot after rejected upload, recover with steady.csv and show latest event after reload. | Chromium at both widths |
| R8 | Read only the designated EDF, check 1,600 rows, first three labels and values at sample 160. Browser shows sample 100 at 0.62500 s. | reference_edf, invalid_edf, Chromium |
| R9 | Require login for UI and data. Fail closed if no password is configured. | login, unconfigured |
| R10 | Record reviewer, UTC, endpoint and response status for accepted and rejected uploads. Omit credentials. | audit |

## Failure modes and residual risk

| Failure | Control | Remaining limitation |
|---|---|---|
| Wrong recording | Compare exact bytes, show digest and run ID | Relies on trusted local fixtures. Line-ending edits also fail. |
| Time misalignment | Fixed time grid and one shared cursor | No irregular sampling, resampling or live streaming |
| Unintended data retention | Restrict accepted content, store metadata only, cap at 100 rows | Local database can be changed. Do not submit sensitive files. |
| Misread signal | Common scale, arbitrary units, persistent synthetic notice | Small screens compress long windows. Zoom before inspecting. |
| Database unavailable | Return error for failed insert, clear stale results | No failover or multi-user availability guarantees |
| Cached credentials | Loopback only, private browsing and no-store responses | One HTTP Basic account, no per-person attribution or logout endpoint |
| Incomplete audit history | Separate SQLite events for authentication failures, page access, history, audit and uploads | Audit write is separate from accepted-run commit. A 503 can follow a saved run. No automatic expiry. |
| Unsupported EDF | Verify reference digest before decoding | Only one recording. No arbitrary EDF support, diagnostic interpretation or patient use. |

## Standards for further study

[IEC 62304](https://www.iso.org/standard/38421.html) covers medical device software life cycle processes. [ISO 14971](https://www.iso.org/standard/72704.html) covers medical device risk management. [ISO 13485](https://www.iso.org/standard/13485) addresses medical device quality management systems. [ISO/IEC 42001](https://www.iso.org/standard/42001) addresses AI management systems. This small matrix shows engineering practice only. It does not establish conformity to these standards.

## Release record

1.1.0 adds a public EEG reference, browser login and an event log. Release checks include the 23 local API tests and desktop and mobile-width browser flows. See the linked workflow for remote build status.


1.0.0 is the first local demonstration. Initial Chromium verification found a missing React import despite a successful compile. Added the explicit import and reran desktop and mobile-width smoke tests. Release criteria were a strict TypeScript build, all API tests and both browser flows passing. See results.txt. Docker and the remote GitHub Actions runner were outside local verification. The test client emits a dependency deprecation warning with httpx. Review before upgrading the test environment.

For changes to timing, accepted files or amplitude limits, update the fixture specification, repeat negative tests and review the screenshot before release. This record documents engineering checks only. No clinical or regulatory validation was conducted.
