"""Run only against an ephemeral loopback instance created by this process."""
import asyncio
import json
import math
import platform
from pathlib import Path
import secrets
import socket
import statistics
import tempfile
import time

import httpx
import uvicorn

from api import create


async def exercise(database):
    key = secrets.token_hex(24)
    # Bind our own loopback socket, without a configurable target URL.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        base = f"http://127.0.0.1:{sock.getsockname()[1]}"
        config = uvicorn.Config(create(key, database), log_level="error", access_log=False, lifespan="on")
        service = uvicorn.Server(config)
        task = asyncio.create_task(service.serve(sockets=[sock]))
        try:
            while not service.started:
                if task.done():
                    raise RuntimeError("Local demo did not start")
                await asyncio.sleep(0.02)
            headers = {"Authorization": "Bearer "+key}
            async with httpx.AsyncClient(base_url=base, trust_env=False, headers=headers,
                                         timeout=90.0, limits=httpx.Limits(max_connections=100)) as client:
                for _ in range(3):
                    (await client.post("/cases/LOT-01")).raise_for_status()
                groups = []
                for concurrency in [1, 100]:
                    sem = asyncio.Semaphore(concurrency)

                    async def issue(n):
                        async with sem:
                            start = time.perf_counter()
                            response = await client.post("/cases/LOT-01")
                            ms = (time.perf_counter()-start)*1000
                            response.raise_for_status()
                            item = response.json()
                            assert response.status_code == 201 and item["status"] == "paused"
                            assert item["result"]["delta_tb"] == -32 and item["pending"]["allowed"] == ["refer"]
                            return item["id"], round(ms,3)

                    start = time.perf_counter()
                    records = await asyncio.gather(*(issue(i) for i in range(100)))
                    elapsed = time.perf_counter() - start
                    assert len(set(i for i,t in records)) == 100
                    timings = [t for i,t in records]
                    groups.append({"concurrency_limit":concurrency, "confirmed_pauses":len(timings),
                                   "median_ms":round(statistics.median(timings),2),
                                   "p95_ms":round(sorted(timings)[math.ceil(len(timings)*.95)-1],2),
                                   "requests_per_second":round(len(timings)/elapsed,2),
                                   "per_request_ms":timings})
                return {"scope":"Loopback, one worker, no LLM. Local PDF extraction to review pause.",
                        "system":platform.system(), "python":platform.python_version(),
                        "fixture":"LOT-01", "warmups":3, "groups":groups}
        finally:
            service.should_exit = True
            await task


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        result = asyncio.run(exercise(Path(tmp)/"local.db"))
    print(json.dumps(result,indent=2))
