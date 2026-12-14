# Can a procurement review survive a restart?

A supplier offered **128 TB** of storage. The delivery record shows **96 TB**. This local LangGraph workflow flags the 32 TB shortfall, saves the source page numbers and pauses for a decision. Reopening the same review after a restart preserves the evidence. The shortfall can only be referred to the procurement owner.

[Workflow](workflow.py) · [FastAPI service](api.py) · [18 tests](test_review.py) · [Test results](evidence/tests.txt) · [Recorded traces](evidence/traces.json) · [Load results](evidence/load.json)

## Three cases to try

| Case | What the documents say | Permitted decision after checking the sources |
| --- | --- | --- |
| LOT-01 | 128 TB offered, 96 TB received | Refer the shortfall |
| LOT-02 | 64 TB offered, received quantity missing | Refer the missing value |
| LOT-03 | 32 TB offered, 32 TB received | Approve or refer |

See the synthetic [tender](fixtures/tender.pdf), [bid](fixtures/bid.pdf) and [delivery record](fixtures/delivery.pdf). Each lot has its own page. A blank quantity stays unknown.

For a quick tour, download [Review_demo.html](Review_demo.html) and open it locally. Choose a case, expand its trace and reveal the scripted decision. This viewer replays saved results. The Python code runs the actual workflow.

## How the handoff works

1. **Read and compare.** Fixed graph nodes invoke LangChain Core tools directly. The extraction tool reads each document, records the page and file hash, and returns the quantity. The comparison tool checks the minimum, the offer and the delivery. It expects the included PDF layout and does no OCR.
2. **Route and pause.** A conditional edge sends eligible cases to a reviewer and exceptions to the appropriate owner. LangGraph saves state through a SQLite checkpointer. The review node calls `interrupt()` with the evidence and permitted choices. Even a match needs a decision.
3. **Recover and resume.** The review ID is the graph's `thread_id`. Reopen the same database and read that ID to recover the pending review. `Command(resume=...)` re-enters the review node. The earlier extraction and comparison steps stay complete. The [restart test](test_review.py#L74-L84) checks that all four trace entries survive and only the decision is appended.
4. **Prevent duplicate decisions.** A process lock protects the check and write for each decision. A second decision for a closed ID returns HTTP 409. Starting the same lot again creates a separate review. The source checkbox records an acknowledgment and cannot establish what a person actually read.

A second path replays [48 saved decisions](evidence/public_decisions.csv) from a [Thai and English policy evaluation](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/blob/bilingual-policy-validation/policy-validation/README.md). It uses only the [recorded selections](fixtures/recorded.json) to route cases. The reference labels are reserved for scoring and the viewer. The replay sends 27 cases to the policy owner and 21 to a reviewer.

## Run locally

Use Python 3.12 in the root of the `langgraph-review` branch. Install the [dependencies](requirements.txt) in a fresh environment. The demo works offline after installation.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python demo.py LOT-01
python demo.py LOT-03
python demo.py th-08
python demo.py --replay --save my-traces.json
```

On Windows, create the environment with `py -3.12 -m venv .venv` and use `.venv\Scripts\python.exe` for the Python commands. For interactive runs, check the source, type `checked` and select an allowed action. Use a new output filename for each scripted replay. The CLI uses a temporary database.

### Try the local API

Run `python api.py` and enter a temporary random bearer token of at least 32 characters at the hidden prompt. The service listens on 127.0.0.1 port 8765. It uses the local file `reviews.sqlite` across restarts. Use the current token in the Authorization header on all requests and keep tokens and local databases private.

| Method and path | Behavior |
| --- | --- |
| POST /cases/LOT-01 | Creates a paused review with a new ID and cited evidence. |
| GET /reviews/{id} | Returns the trace, pending choices and saved state. |
| POST /reviews/{id} | Accepts a decision such as `{"action":"refer","read_source":true}`. A disallowed decision or a duplicate returns 409. |

## What did the load test measure?

[load_check.py](load_check.py) starts a temporary local server with one worker and a fresh database. After three warm-ups it submits LOT-01 sequentially and in one burst. Each group must produce 100 distinct paused IDs, the correct shortfall and only the referral option.

| Recorded local run | Confirmed pauses | Median | p95 |
| --- | ---: | ---: | ---: |
| One request at a time | 100/100 | 76.44 ms | 102.06 ms |
| 100 concurrent requests | 100/100 | 2,391.52 ms | 3,928.28 ms |

Each timer starts at the HTTP client and stops when the response arrives. It includes queueing, PDF parsing, comparison and SQLite checkpoints. It excludes LLM inference and human decision time. The 95th sorted observation in each group is the p95. Run `python load_check.py > my-load.json` to repeat the experiment. [Recorded timings](evidence/load.json) are from 14 December 2026 and will vary by machine.

Requests queue because a single process serializes graph operations. A sustained load test would need a realistic mix of documents and arrivals. A deployment with multiple workers would also need shared durable state, atomic decisions across workers, user permissions and monitoring.

## Scope and provenance

This is a local workflow exercise using synthetic documents and saved policy outputs. An AI coding assistant generated the original demo implementation and fixtures. The example uses fixed routing and deterministic tools. There is no live model, autonomous planning, cloud deployment or access to business systems. The [51 recorded runs](evidence/traces.json) use scripted decisions. No action affects a real order or customer.
