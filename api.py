"""Single-process demo. Metrics reset on restart and never store images."""
import json
import logging
from collections import Counter, deque
from time import perf_counter
from typing import Annotated

import numpy as np
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field

import model

app = FastAPI(title="DigitOps", version="1.0")
counts = Counter()
windows = {}
cache = {}
log = logging.getLogger("uvicorn.error")


class Scan(BaseModel):
    model_config = ConfigDict(extra='forbid')
    pixels: list[Annotated[int, Field(strict=True, ge=0, le=16)]] = Field(min_length=64, max_length=64)


@app.middleware('http')
async def count_status(request, call_next):
    response = await call_next(request)
    if request.url.path == '/predict':
        counts[response.status_code] += 1
    return response


def active():
    try:
        key = model.current()
        if key not in cache:
            cache.clear()
            cache[key] = model.load(key)
        return key, cache[key]
    except (OSError, ValueError):
        raise HTTPException(503, "Model unavailable")


@app.get('/ready')
async def ready():
    return {'version': active()[0]}


def monitor(window, ref):
    mean = float(np.mean(window)) if window else None
    return dict(samples=len(window), mean_intensity=mean, reference=ref,
                drift=len(window) >= 50 and abs(mean / ref - 1) > .30)


@app.post('/predict')
async def predict(scan: Scan):
    start = perf_counter()
    key, m = active()
    x = np.array(scan.pixels)
    if not x.any():
        raise HTTPException(422, 'Blank scan')
    p = model.probabilities(m, x)
    w = windows.setdefault(key, deque(maxlen=100))
    before = monitor(w, m['reference'])['drift']
    w.append(float(x.mean()))
    state = monitor(w, m['reference'])
    if state['drift'] != before:
        log.warning(json.dumps(dict(event='drift_transition', version=key, **state)))
    return dict(digit=int(p.argmax()), confidence=float(p.max()), version=key,
                review=bool(p.max() < .70), elapsed_ms=(perf_counter()-start)*1000)


@app.get('/status')
async def status():
    key, m = active()
    return dict(version=key, requests=dict(counts), **monitor(windows.get(key, []), m['reference']))


@app.get('/metrics')
async def metrics():
    s = await status()
    lines = [f'digitops_requests_total{{status="{k}"}} {v}' for k, v in counts.items()]
    lines += [f'digitops_input_drift {int(s["drift"])}', f'digitops_window_samples {s["samples"]}']
    return Response('\n'.join(lines)+'\n', media_type='text/plain')
