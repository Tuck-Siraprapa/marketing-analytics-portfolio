"""Local waveform bench for selected public and synthetic samples."""

import os
import sqlite3
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from math import isfinite

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

app = FastAPI(
    title="Signal bench",
    version="1.1.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
LIMIT = 50000
SAMPLES = {p.stem: p.read_bytes() for p in Path("samples").glob("*.csv")}

from fastapi.security import HTTPBasic
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from secrets import compare_digest
from io import BytesIO
import edfio
from fetch_sample import DIGEST

login = HTTPBasic(auto_error=False)


@app.middleware("http")
async def gate(request, call_next):
    # Loopback-only HTTP Basic for a single reviewer, never deploy as a public service.
    password = os.getenv("BENCH_PASSWORD", "").encode()
    if len(password) < 12:
        return JSONResponse({"detail": "Configure a local reviewer password."}, 503)
    try:
        auth = await login(request)
    except HTTPException:
        auth = None
    allowed = (
        auth
        and auth.username == "reviewer"
        and compare_digest(auth.password.encode(), password)
    )
    response = (
        await call_next(request)
        if allowed
        else JSONResponse(
            {"detail": "Sign in."},
            401,
            headers={"WWW-Authenticate": 'Basic realm="Signal Bench"'},
        )
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Frame-Options"] = "DENY"
    if not allowed or request.url.path in ["/history", "/inspect", "/audit", "/"]:
        action = request.url.path if allowed else "authentication"
        try:
            with closing(connect()) as db, db:
                db.execute(
                    "INSERT INTO audit(actor,action,status) VALUES (?,?,?)",
                    (
                        "reviewer" if allowed else "anonymous",
                        action,
                        response.status_code,
                    ),
                )
        except sqlite3.Error:
            return JSONResponse({"detail": "Event log unavailable."}, 503)
    return response


app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)


@app.get("/audit")
def trail():
    with closing(connect()) as db:
        db.row_factory = sqlite3.Row
        return [
            dict(r) for r in db.execute("SELECT * FROM audit ORDER BY id DESC LIMIT 50")
        ]


def parse(data):
    try:
        lines = data.decode("ascii").splitlines()
    except UnicodeError:
        raise HTTPException(422, "Expected an ASCII CSV.")
    if not lines or lines[0] != "ms,A,B,C":
        raise HTTPException(422, "Expected columns ms,A,B,C.")
    if len(lines) != 1001:
        raise HTTPException(422, "Expected 1,000 samples.")
    rows = []
    for i, line in enumerate(lines[1:]):
        fields = line.split(",")
        if len(fields) != 4 or fields[0] != str(i * 10):
            raise HTTPException(422, f"Check timestamp or channel count at sample {i}.")
        try:
            values = list(map(float, fields[1:]))
        except ValueError:
            raise HTTPException(422, f"Missing or nonnumeric value at sample {i}.")
        if not all(isfinite(v) and abs(v) <= 40 for v in values):
            raise HTTPException(422, f"Invalid amplitude at sample {i}.")
        rows.append(values)
    return rows


def connect():
    db = sqlite3.connect(os.getenv("SIGNAL_DB", "runs.sqlite"))
    db.execute(
        "CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, stamp TEXT DEFAULT CURRENT_TIMESTAMP, fixture TEXT, digest TEXT)"
    )
    db.execute(
        "CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY, stamp TEXT DEFAULT CURRENT_TIMESTAMP, actor TEXT, action TEXT, status INTEGER)"
    )
    return db


@app.get("/sample/{name}")
def sample(name: str):
    if name not in SAMPLES:
        raise HTTPException(404, "Unknown sample.")
    return Response(
        SAMPLES[name],
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{name}.csv"'},
    )


@app.get("/history")
def history():
    with closing(connect()) as db:
        db.row_factory = sqlite3.Row
        return [
            dict(r) for r in db.execute("SELECT * FROM events ORDER BY id DESC LIMIT 8")
        ]


@app.post("/inspect")
async def inspect(request: Request):
    media = request.headers.get("content-type")
    if media not in ("text/csv", "application/edf"):
        raise HTTPException(415, "Expected CSV or EDF.")
    limit = 1275936 if media == "application/edf" else LIMIT
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > limit:
            raise HTTPException(413, "File exceeds the demo limit.")
        data.extend(chunk)
    digest = sha256(data).hexdigest()
    if media == "application/edf":
        if digest != DIGEST:
            raise HTTPException(
                422, "Only the unchanged public S001R01.edf is accepted."
            )
        recording = edfio.read_edf(BytesIO(data))
        rows = list(
            zip(*(signal.data[:1600].tolist() for signal in recording.signals[:3]))
        )
        name, hz, labels, scale = "S001R01", 160, ["Fc5", "Fc3", "Fc1"], 200
    else:
        rows = parse(data)
        name = next((n for n, v in SAMPLES.items() if data == v), None)
        if not name:
            raise HTTPException(422, "Use an unmodified demo CSV.")
        hz, labels, scale = 100, ["A", "B", "C"], 40
    try:
        with closing(connect()) as db, db:
            key = db.execute(
                "INSERT INTO events(fixture,digest) VALUES (?,?)", (name, digest)
            ).lastrowid
            db.execute("DELETE FROM events WHERE id <= ?", (key - 100,))
    except sqlite3.Error:
        raise HTTPException(503, "History unavailable. Run not saved.")
    return dict(
        name=name, digest=digest, rows=rows, hz=hz, id=key, labels=labels, scale=scale
    )


app.mount("/", StaticFiles(directory="web", html=True))
