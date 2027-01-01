import os
import tempfile
import unittest
from unittest.mock import patch
from hashlib import sha256
from fastapi.testclient import TestClient
import api

class Bench(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(patch.dict(os.environ,SIGNAL_DB=temp.name+'/db'))
        self.c=TestClient(api.app)
        self.b=api.SAMPLES['burst']

    def send(self,data):
        return self.c.post('/inspect',content=data,headers={'Content-Type':'text/csv'})

    def reject(self,data,status=422):
        self.assertEqual(self.send(data).status_code,status)
        self.assertEqual(self.c.get('/history').json(),[])

    def test_roundtrip(self):
        for name,data in api.SAMPLES.items():
            self.assertEqual(self.c.get('/sample/'+name).content,data)
            r=self.send(data).json()
            self.assertEqual(r['digest'],sha256(data).hexdigest())
            self.assertEqual(r['name'],name)
            self.assertEqual(len(r['rows']),1000)
            self.assertEqual(r['rows'][101],list(map(float,data.splitlines()[102].split(b',')[1:])))
            self.assertEqual(r['hz'],100)
    def test_unknown(self):
        self.assertEqual(self.c.get('/sample/unknown').status_code,404)
    def test_order(self):
        for n in range(10):self.send(self.b)
        rows=TestClient(api.app).get('/history').json()
        self.assertEqual([r['id'] for r in rows],list(range(10,2,-1)))
        self.assertEqual(set(rows[0]),{'fixture','stamp','id','digest'})
    def test_storage(self):
        with patch('api.connect',side_effect=api.sqlite3.Error):
            self.assertEqual(self.send(self.b).status_code,503)
    def test_empty(self):self.reject(b'')
    def test_limit(self):self.reject(b'x'*50001,413)
    def test_type(self):self.assertEqual(self.c.post('/inspect',json={}).status_code,415)
    def test_encoding(self):self.reject(b'\xff')
    def test_header(self):self.reject(self.b.replace(b'A,B',b'B,A'))
    def test_short(self):self.reject(self.b[:-40])
    def test_duplicate(self):self.reject(self.b.replace(b'\n10,',b'\n0,',1))
    def test_gap(self):self.reject(self.b.replace(b'\n10,',b'\n15,',1))
    def test_extra(self):self.reject(self.b.replace(b'\n10,',b'\n10,5,',1))
    def mutate(self,value):return self.b.replace(b'\n0,0.000,',b'\n0,'+value+b',',1)
    def test_nan(self):self.reject(self.mutate(b'nan'))
    def test_inf(self):self.reject(self.mutate(b'inf'))
    def test_missing(self):self.reject(self.mutate(b''))
    def test_range(self):self.reject(self.mutate(b'41'))
    def test_altered(self):
        changed=self.mutate(b'1.000')
        self.assertEqual(api.parse(changed)[0][0],1)
        self.reject(changed)
