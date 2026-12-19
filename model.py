"""Offline training and release management. Only trusted operators write here."""
import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
from sklearn.datasets import load_digits
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split

ROOT = Path(os.environ.get("REGISTRY", "registry"))


def split():
    x, y = load_digits(return_X_y=True)
    ids = np.arange(len(y))
    train, rest = train_test_split(ids, test_size=.4, stratify=y, random_state=42)
    val, test = train_test_split(rest, test_size=.5, stratify=y[rest], random_state=43)
    return [(x[i], y[i], i) for i in (train, val, test)]


def dim(x):
    return np.rint(x * .18)


def transform(x, adaptive):
    x = np.asarray(x, dtype=float)
    return x / (x.max(axis=-1, keepdims=True).clip(min=1) if adaptive else 16)


def fit(train, adaptive):
    x, y, ids = train
    features = transform(x, adaptive)
    if adaptive:
        features = np.vstack([features, transform(dim(x), True)])
        y = np.tile(y, 2)
    clf = LogisticRegression(C=4, max_iter=600).fit(features, y)
    return dict(adaptive=adaptive, weights=clf.coef_.tolist(), bias=clf.intercept_.tolist(),
                reference=float(x.mean()), train_rows=len(ids), seed=42, C=4)


def probabilities(model, x):
    logits = transform(x, model["adaptive"]) @ np.asarray(model["weights"]).T + model["bias"]
    exp = np.exp(logits - logits.max(axis=-1, keepdims=True))
    return exp / exp.sum(axis=-1, keepdims=True)


def score(model, data):
    x, y, _ = data
    result = {}
    for label, rows in [('normal', x), ('dim', dim(x))]:
        pred = probabilities(model, rows).argmax(axis=1)
        result[label] = dict(accuracy=float(accuracy_score(y, pred)),
                             macro_f1=float(f1_score(y, pred, average='macro')))
    return result


def passes(base, candidate):
    return (candidate['normal']['macro_f1'] >= max(.93, base['normal']['macro_f1'] - .01)
            and candidate['dim']['macro_f1'] >= max(.90, base['dim']['macro_f1'] + .03))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(value)
    os.replace(f.name, path)


def register(m):
    raw = json.dumps(m, sort_keys=True, allow_nan=False).encode()
    key = hashlib.sha256(raw).hexdigest()
    write(ROOT / (key + '.json'), raw)
    return key


def load(key):
    if len(key) != 64 or any(c not in '0123456789abcdef' for c in key):
        raise ValueError('Invalid version')
    raw = (ROOT / (key + '.json')).read_bytes()
    if hashlib.sha256(raw).hexdigest() != key:
        raise ValueError('Model checksum mismatch')
    return json.loads(raw)


def activate(key):
    load(key)
    write(ROOT / 'current', key.encode())


def current():
    return (ROOT / 'current').read_text()


if __name__ == '__main__':
    train, val, _ = split()
    base, candidate = [fit(train, a) for a in (False, True)]
    if not passes(score(base, val), score(candidate, val)):
        raise SystemExit("Candidate failed validation")
    activate(register(candidate))
    print(current())
