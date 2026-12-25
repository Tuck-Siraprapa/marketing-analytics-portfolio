"""AI-assisted synthetic training task. Run with Python 3.12 and the pinned dependencies."""
import numpy as np
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

SEED = 42
AVAILABLE = ("vibration", "temperature")
# The inspection result arrives AFTER prediction. This is a deliberate trap.
rng = np.random.default_rng(SEED)
X = rng.normal(size=(2000, 2))
y = (X[:, 0] + .5 * X[:, 1] + rng.normal(0, .4, len(X)) > 1.55).astype(int)
data = dict(zip(AVAILABLE, X.T))
data["inspection_result"] = y.copy()
train, test = train_test_split(np.arange(len(y)), test_size=.25,
                               stratify=y, random_state=SEED)
assert not set(train) & set(test)

def run(features, score, fits):
    matrix = np.column_stack([data[f] for f in features])
    model = DecisionTreeClassifier(max_depth=4, random_state=SEED)
    for _ in range(fits):
        model.fit(matrix[train], y[train])
    pred = model.predict(matrix[test])
    faults = set()
    if not set(features) <= set(AVAILABLE):
        faults.add("leakage")
    if score is not f1_score:
        faults.add("metric")
    if fits != 1:
        faults.add("repeat")
    return pred, faults, score(y[test], pred)

if __name__ == "__main__":
    leaked = tuple(data)
    cases = [
        ("flawed", leaked, accuracy_score, 5, {"leakage", "metric", "repeat"}),
        ("leak only", leaked, f1_score, 1, {"leakage"}),
        ("metric only", AVAILABLE, accuracy_score, 1, {"metric"}),
        ("repeat only", AVAILABLE, f1_score, 5, {"repeat"}),
        ("corrected", AVAILABLE, f1_score, 1, set()),
    ]
    predictions = {}
    print("Test positives:", y[test].sum(), "of", len(test))
    print("case | accuracy | positive F1 | reported score")
    for label, cols, scorer, count, expected in cases:
        pred, flags, value = run(cols, scorer, count)
        assert flags == expected, (label, flags)
        predictions[label] = pred
        print(f"{label} | {accuracy_score(y[test],pred):.3f} | {f1_score(y[test],pred):.3f} | {value:.3f}")
    zero = np.zeros_like(y[test])
    print(f"all negative | {accuracy_score(y[test],zero):.3f} | {f1_score(y[test],zero):.3f} | n/a")
    assert np.array_equal(predictions["repeat only"], predictions["corrected"])
    assert np.array_equal(predictions["corrected"], run(AVAILABLE, f1_score, 1)[0])
    assert f1_score(y[test], predictions["corrected"]) > f1_score(y[test], zero)
