# Requirements, risk register and verification record
Version 1.0.0 · 1 January 2027 · Scope: local synthetic demonstration

## Requirements and test traceability

Each API test name below has the prefix test_ in tests/test_api.py. UI checks are in tests/browser.py.

| ID | Acceptance condition | Verification |
|---|---|---|
| R1 | Both files download unchanged, decode as 100 Hz, 1,000 rows, match sample 101 and have matching SHA-256. Unknown name returns 404. | roundtrip, unknown |
| R2 | Reject missing or incorrect header, wrong encoding, incomplete data, extra fields, incorrect media type or >50,000 bytes. | empty, header, encoding, short, extra, type, limit |
| R3 | Reject repeated or irregular time steps, missing, nonfinite or out-of-range amplitudes. | duplicate, gap, missing, nan, inf, range |
| R4 | A valid-looking edited value cannot pass fixture comparison. Rejected data does not create an event. | altered and reject helper |
| R5 | Return newest eight metadata events across clients. Report failed database writes as HTTP 503. | order, storage |
| R6 | Render three traces, hide one, select a 1 s window and advance cursor to 1.00 s. No horizontal page overflow on initial loaded view. | Chromium at 1280 and 390 CSS pixels |
| R7 | Hide stale plot after rejected upload, recover with steady.csv and show latest event after reload. | Chromium at both widths |

## Failure modes and residual risk

| Failure | Control | Remaining limitation |
|---|---|---|
| Wrong recording | Compare exact bytes, show digest and run ID | Relies on trusted local fixtures. Line-ending edits also fail. |
| Time misalignment | Fixed time grid and one shared cursor | No irregular sampling, resampling or live streaming |
| Unintended data retention | Restrict accepted content, store metadata only, cap at 100 rows | Local database can be changed. Do not submit sensitive files. |
| Misread signal | Common scale, arbitrary units, persistent synthetic notice | Small screens compress long windows. Zoom before inspecting. |
| Database unavailable | Return error for failed insert, clear stale results | No failover or multi-user availability guarantees |

## Release record

1.0.0 is the first local demonstration. Initial Chromium verification found a missing React import despite a successful compile. Added the explicit import and reran desktop and mobile-width smoke tests. Release criteria were a strict TypeScript build, all API tests and both browser flows passing. See results.txt. Docker and the remote GitHub Actions runner were outside local verification. The test client emits a dependency deprecation warning with httpx. Review before upgrading the test environment.

For changes to timing, accepted files or amplitude limits, update the fixture specification, repeat negative tests and review the screenshot before release. This record documents engineering checks only. No clinical or regulatory validation was conducted.
