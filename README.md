# Signal Bench · Biosignal explorer

[![Checks](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/actions/workflows/check.yml/badge.svg?branch=signal-bench-v1)](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/actions/workflows/check.yml?query=branch%3Asignal-bench-v1)

A local viewer for comparing three channels at one instant. The most important test is what happens after a bad upload. The previous recording must disappear so it cannot be mistaken for the new one.

![Signal Bench showing the first three EEG channels from the public PhysioNet S001R01 recording](docs/viewer.png)

## Reproduce the review

Use Python 3.12, Node 24 and npm in a clean environment. Run from the branch root. Use an ASCII password of at least 12 characters, unique to the demo.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
npm run build
python fetch_sample.py
read -rs -p "Local reviewer password: " BENCH_PASSWORD
export BENCH_PASSWORD
python -m uvicorn api:app --host 127.0.0.1 --port 8746
```

Open http://127.0.0.1:8746 in a private browser window. Sign in as **reviewer** with your local password. Close the private window after testing and unset BENCH_PASSWORD in your shell.

1. Load the generated burst recording. At 1–2 seconds the generator doubles the main oscillation. Compare with the steady recording.
2. Select the downloaded S001R01.edf. The viewer shows the first 10 seconds of Fc5, Fc3 and Fc1 at 160 Hz. At sample 160, expect −32, −58 and −53 µV.
3. Change one amplitude in a downloaded CSV and reopen it. The plot clears. The recent accepted runs stay unchanged. The local audit log records a rejection. Reopen a valid file to recover.

## How it works

React and TypeScript render aligned SVG traces. A shared sample index uses the recording rate for the cursor and window bounds. FastAPI accepts raw CSV or EDF at POST /inspect. Two generated CSVs have 1,000 rows each at 100 Hz. Each must match the trusted fixture after structure and range checks. A SHA-256 allowlist restricts EDF parsing to the original reference file. edfio converts the selected channels to physical units. SQLite stores run IDs, timestamps, sample names and digests. GET /history shows the last eight of 100 accepted runs. GET /audit shows the last 50 recorded events.

## Traceability at a glance

| Requirement | Evidence |
|---|---|
| R1–R4 · CSV format, time grid, finite values and exact identity | Positive and negative API tests |
| R5 · Run history and write failure | Ordering and database failure tests |
| R6–R7 · Shared cursor, error clearing and recovery | Chromium at 390 and 1,280 px |
| R8 · EDF reference and time base | Channel labels, sample 160, modified file rejection and browser cursor |
| R9 · Authenticated access | Missing configuration and invalid or absent credentials |
| R10 · Event history | Accepted and rejected actions, reviewer and status |

[Full matrix and risk register](docs/quality.md) · [Test output](docs/results.txt) · [Tests](tests)

With the server stopped, install Playwright using pip, run `python -m playwright install chromium`, then `sh verify.sh`. The script uses a temporary database and random process password. It fetches the reference if absent and refreshes the screenshot. A Dockerfile is included. After setting BENCH_PASSWORD, run `docker build -t signal-bench .` and `docker run --rm -e BENCH_PASSWORD -p 127.0.0.1:8746:8746 signal-bench`. History is ephemeral in this container.

## Data and scope

Source for the plotted EEG and optional download: Schalk et al., [EEG Motor Movement/Imagery Dataset v1.0.0](https://doi.org/10.13026/C28G6P), PhysioNet, record S001R01. See [dataset citation and terms](https://physionet.org/content/eegmmidb/1.0.0/). No raw EDF is distributed. The download is separate from the generated CSV examples. Do not use patient files.

AI-assisted research prototype for one local reviewer. HTTP Basic is limited to loopback. Never expose this server to a network. The event log is editable by the machine owner and has no independent retention or tamper protection. No diagnostic use, clinical validation or claim of compliance.
