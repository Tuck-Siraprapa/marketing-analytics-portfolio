"""Run an isolated incident drill over real loopback HTTP."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import httpx
import numpy as np
import model


def replay(client, rows, labels, version):
    def one(item):
        start = time.perf_counter()
        r = client.post('/predict', json={'pixels':item.astype(int).tolist()})
        duration = 1000 * (time.perf_counter()-start)
        body = r.raise_for_status().json()
        if body['version'] != version:
            raise RuntimeError('Unexpected model')
        return body['digit'], duration, body['review']
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(one, rows))
    digits, times, flags = zip(*results)
    s = client.get('/status').raise_for_status().json()
    return dict(n=len(rows), correct=int((digits == labels).sum()), review=sum(flags),
                p95_ms=round(float(np.percentile(times,95)),2), monitor=s)


def drill(client):
    train, val, test = model.split()
    base = model.fit(train, False)
    old = model.register(base)
    model.activate(old)
    for _ in range(150):
        try:
            if client.get('/ready').status_code == 200:
                break
        except httpx.ConnectError:
            pass
        time.sleep(.1)
    else:
        raise RuntimeError('Server startup failed')
    x, y, _ = val
    normal = replay(client, x, y, old)
    fault = replay(client, model.dim(x), y, old)
    assert not normal['monitor']['drift'] and fault['monitor']['drift']
    candidate = model.fit(train, True)
    new = model.register(candidate)
    a, b = model.score(base,val), model.score(candidate,val)
    assert not model.passes(a,a)
    if not model.passes(a,b):
        raise RuntimeError('Release blocked, baseline still active')
    model.activate(new)
    fixed = replay(client, model.dim(x), y, new)
    # Exercise rollback and verify a known prediction before restoring the release.
    model.activate(old)
    probe = client.post('/predict', json={'pixels':x[0].astype(int).tolist()}).json()
    assert probe['version']==old and probe['digit']==int(model.probabilities(base,x[0]).argmax())
    model.activate(new)
    assert client.get('/ready').json()['version']==new
    assert client.post('/predict',json={'pixels':[99]*64}).status_code == 422
    print(client.get('/metrics').text)
    return dict(sizes=[len(i[1]) for i in (train,val,test)], baseline=old, candidate=new,
                validation=[a,b], held_out=[model.score(m,test) for m in (base,candidate)],
                replay=[normal,fault,fixed], rollback=True, restored=True, invalid_rejected=True,
                final=client.get('/status').json())


def main():
    with tempfile.TemporaryDirectory() as d:
        model.ROOT = Path(d)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            port = sock.getsockname()[1]
        proc = subprocess.Popen([sys.executable,'-m','uvicorn','api:app','--port',str(port),
                                 '--host','127.0.0.1','--no-access-log'],
                                env=dict(os.environ,REGISTRY=d))
        try:
            with httpx.Client(base_url=f'http://127.0.0.1:{port}',trust_env=False,timeout=10) as c:
                result = drill(c)
        finally:
            proc.terminate()
            proc.wait(timeout=15)
    out = Path('output')
    out.mkdir(exist_ok=True)
    (out/'run.json').write_text(json.dumps(result,indent=2))
    print(result['held_out'])
    from report import render
    render(result,out/'report.html')


if __name__=='__main__':
    main()
