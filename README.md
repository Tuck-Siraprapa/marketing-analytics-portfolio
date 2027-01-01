# Signal Bench · Synthetic biosignal explorer

A local engineering demo for reviewing time series without patient data. Two generated recordings have three channels each. The burst fixture doubles the main oscillatory component between 1.00 and 1.99 seconds. Can you see where it changes, read the same instant on three channels and check which file you reviewed?

![Three aligned traces with a cursor at one second](docs/viewer.png)

## Try it

Use Python 3.12, Node 24 and npm. From the folder containing api.py, run these commands in a clean environment.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
npm run build
python -m uvicorn api:app --port 8746
```

Open http://127.0.0.1:8746 and choose **Load burst**. Drag the sample slider, toggle channels, switch to a one-second window and advance the start to one second. Compare with **Load steady**. Download and reopen the same CSV. Compare the SHA-256 values under File integrity and Recent runs. Editing one amplitude should trigger rejection and clear the plot. The API reference is at /docs.

Optional container recipe (untested locally): `docker build -t signal-bench .` then `docker run --rm -p 127.0.0.1:8746:8746 signal-bench`. The container discards its history on removal.

## Implementation

React and TypeScript render SVG with one shared sample index. FastAPI serves the UI and GET /sample/{name}. POST /inspect accepts a raw text/csv body. The parser checks structure and values before exact byte comparison against bundled fixtures. SHA-256 identifies a file in the history. A transaction writes only the fixture name, digest, ID and UTC time. GET /history returns the latest eight events. Stop the service and delete runs.sqlite to reset. Set SIGNAL_DB to change the path.

Input format is ASCII with LF endings, header ms,A,B,C and 1,000 rows at 10 ms intervals starting at zero. Values are dimensionless. generate.py produces the fixtures using sums of sinusoids. Use the bundled files unchanged for a reproducible demonstration.

## Verify

With the local server stopped and port 8746 free, install Playwright with `pip install playwright`, run `python -m playwright install chromium`, then `sh verify.sh`. Set CHROMIUM to an existing executable if preferred. The script builds the UI, runs isolated API tests and starts a temporary server for Chromium. The browser test refreshes docs/viewer.png. See [verification and risk record](docs/quality.md) and [local results](docs/results.txt).

## Boundaries

This is an AI-assisted portfolio prototype for a single local user. The traces have no physiological interpretation. No real recordings, clinical decisions, medical predictions, user accounts or external sharing. Never upload sensitive data. Even a rejected request reaches the local server. Do not expose the server publicly. The history is a convenience log, not a protected audit system.
