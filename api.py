"""Single-user, local synthetic waveform bench."""
import os
import sqlite3
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from math import isfinite

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Signal bench", version="1.0.0")
LIMIT = 50000
SAMPLES = {p.stem:p.read_bytes() for p in Path("samples").glob("*.csv")}

def parse(data):
    try:
        lines = data.decode('ascii').splitlines()
    except UnicodeError:
        raise HTTPException(422, 'Expected an ASCII CSV.')
    if not lines or lines[0] != 'ms,A,B,C':
        raise HTTPException(422, 'Expected columns ms,A,B,C.')
    if len(lines) != 1001:
        raise HTTPException(422, 'Expected 1,000 samples.')
    rows = []
    for i,line in enumerate(lines[1:]):
        fields = line.split(',')
        if len(fields) != 4 or fields[0] != str(i*10):
            raise HTTPException(422, f'Check timestamp or channel count at sample {i}.')
        try:
            values = list(map(float, fields[1:]))
        except ValueError:
            raise HTTPException(422, f'Missing or nonnumeric value at sample {i}.')
        if not all(isfinite(v) and abs(v)<=40 for v in values):
            raise HTTPException(422, f'Invalid amplitude at sample {i}.')
        rows.append(values)
    return rows

def connect():
    db = sqlite3.connect(os.getenv('SIGNAL_DB','runs.sqlite'))
    db.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, stamp TEXT DEFAULT CURRENT_TIMESTAMP, fixture TEXT, digest TEXT)')
    return db

@app.get('/sample/{name}')
def sample(name:str):
    if name not in SAMPLES:
        raise HTTPException(404,'Unknown sample.')
    return Response(SAMPLES[name],media_type='text/csv',headers={'Content-Disposition':f'attachment; filename="{name}.csv"'})

@app.get('/history')
def history():
    with closing(connect()) as db:
        db.row_factory = sqlite3.Row
        return [dict(r) for r in db.execute('SELECT * FROM events ORDER BY id DESC LIMIT 8')]

@app.post('/inspect')
async def inspect(request:Request):
    if request.headers.get('content-type') != 'text/csv':
        raise HTTPException(415,'Send raw text/csv.')
    data = bytearray()
    async for chunk in request.stream():
        if len(data)+len(chunk)>LIMIT:
            raise HTTPException(413,'File exceeds 50 KB.')
        data.extend(chunk)
    rows = parse(data)
    name = next((n for n,v in SAMPLES.items() if data == v),None)
    if not name:
        raise HTTPException(422,'Use an unmodified demo CSV. External recordings are disabled.')
    digest = sha256(data).hexdigest()
    try:
        with closing(connect()) as db, db:
            key = db.execute('INSERT INTO events(fixture,digest) VALUES (?,?)',(name,digest)).lastrowid
            db.execute('DELETE FROM events WHERE id <= ?', (key-100,))
    except sqlite3.Error:
        raise HTTPException(503,'History unavailable. Run not saved.')
    return dict(name=name,digest=digest,rows=rows,hz=100,id=key)

app.mount('/',StaticFiles(directory='web',html=True))
