import tempfile
import unittest
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
import model
import api


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train, cls.val, cls.testset = model.split()
        cls.a, cls.b = [model.fit(cls.train,v) for v in (False,True)]

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.addCleanup(setattr,model,'ROOT',model.ROOT)
        model.ROOT = Path(d.name)
        api.cache.clear()
        api.windows.clear()
        api.counts.clear()
        self.client = TestClient(api.app)
        self.addCleanup(self.client.close)

    def test_disjoint(self):
        ids = np.concatenate([x[2] for x in (self.train,self.val,self.testset)])
        self.assertEqual(len(set(ids)),len(ids))

    def test_gate(self):
        a,b = [model.score(m,self.val) for m in (self.a,self.b)]
        self.assertTrue(model.passes(a,b))
        self.assertFalse(model.passes(a,a))
        b['normal']['macro_f1'] = .92
        self.assertFalse(model.passes(a,b))

    def test_tamper(self):
        key = model.register(self.a)
        (model.ROOT/(key+'.json')).write_text('{}')
        with self.assertRaises(ValueError):
            model.activate(key)

    def test_no_release(self):
        self.assertEqual(self.client.get('/ready').status_code,503)

    def test_contract(self):
        model.activate(model.register(self.b))
        for p in [[0]*64,[1]*63,[17]*64,[-1]*64,[True]*64,[.4]*64]:
            self.assertEqual(self.client.post('/predict',json={'pixels':p}).status_code,422)
        self.assertIn('status="422"} 6',self.client.get('/metrics').text)

    def test_switch(self):
        a,b = map(model.register,[self.a,self.b])
        for k in [a,b,a]:
            model.activate(k)
            r=self.client.post('/predict',json={'pixels':self.val[0][0].astype(int).tolist()})
            self.assertEqual(r.json()['version'],k)

    def test_alert(self):
        self.assertFalse(api.monitor([1]*49,5)['drift'])
        self.assertTrue(api.monitor([1]*50,5)['drift'])
        self.assertFalse(api.monitor([5]*100,5)['drift'])

    def test_roundtrip(self):
        x=self.val[0]
        p=model.probabilities(model.load(model.register(self.b)),x)
        np.testing.assert_allclose(p.sum(axis=1),1)
        np.testing.assert_allclose(p,model.probabilities(self.b,x))
