# DigitOps | Operating a digit classifier through a scanner fault

Independent MLOps lab for Siraprapa Sanpa-arsa · Python 3.12 · FastAPI · scikit-learn

A scanner starts sending dimmer images. The API still returns HTTP 200, but its predictions deteriorate. Can the team detect the input change without labels, fix the model without harming normal scans and reverse the release if necessary?

## Results on 360 held-out images

| Input | Baseline accuracy | Revised accuracy |
|---|---:|---:|
| Simulated dim scans | 16.9% | 95.0% |
| Original scans | 95.6% | 96.1% |

The intensity alert stayed active after accuracy recovered because the sensor inputs were still dim. The release passed both validation thresholds. A rollback drill reproduced a known prediction from the previous model before restoring the revised version.

[Training and registry](model.py) · [FastAPI service](api.py) · [Incident replay](demo.py) · [Eight tests](evidence/tests.txt) · [Run metrics](evidence/run.json) · [Drift logs](evidence/drill.txt)

This AI-assisted portfolio exercise uses synthetic degradation of public data. The example run used a local CPU and simulated input degradation. No customer traffic, cloud deployment or hosted build is represented.

## Reproduce the drill

From the root of the digitops branch on a computer with Python 3.12, create an environment and activate it. On Windows use `.venv\Scripts\Activate.ps1` in PowerShell instead of the source command.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python demo.py
python practice.py
```

The demo starts a temporary Uvicorn service on loopback, replays validation examples, checks rollback and shuts down. Use regular Python with assertions enabled. Compare output/report.html and output/run.json to evidence/. The exact timings and SHA-256 versions may vary by host. The bundled sample logs include a test client deprecation warning. All eight tests passed.

## Inspect the service

```sh
python model.py
python -m uvicorn api:app --port 8000
```

In another terminal from the project directory run these commands. On Windows use curl.exe.

```sh
curl -fsS http://127.0.0.1:8000/ready
curl -fsS -H "Content-Type: application/json" -d @example.json http://127.0.0.1:8000/predict
curl -fsS http://127.0.0.1:8000/status
curl -fsS http://127.0.0.1:8000/metrics
```

The example represents a 3. Each request carries 64 row-major integers from 0 to 16. /docs exposes interactive API documentation. Blank scans and malformed input return 422. The review flag uses an illustrative 0.70 confidence cutoff. Softmax scores are uncalibrated and the flag does not trigger an actual human workflow.

## Release design

1. **Split before augmentation.** The [scikit-learn digits data](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html) contain 1,797 labeled 8×8 images. Stratified sampling yields 1,078 training, 359 validation and 360 test images. This is an image split with no claim of writer independence.
2. **Train and register.** The baseline divides by 16. The revised logistic regression divides by each scan's maximum intensity and adds dim copies of training images. The simulated fault multiplies by 0.18 and rounds to integers. The same fault type is deliberately represented in training and testing. The experiment estimates recovery under a known fault, not resilience to every scanner. Both changes were made together, so their separate effects remain unknown.
3. **Detect.** Monitor the last 100 accepted images per version after at least 50. A mean intensity change over 30% against original training images emits a log event and sets a Prometheus-compatible gauge. This heuristic can miss local shifts and may react to digit mix. Rejected blanks are tracked via the 422 counter. Match to later labels independently to measure quality.
4. **Choose.** On validation, normal macro F1 must be at least 0.93 and drop no more than 0.01. Dim macro F1 must reach 0.90 and improve by at least 0.03. These are illustrative tolerances. An unchanged challenger fails. Test labels are scored after the decision.
5. **Switch and recover.** JSON weights are addressed by SHA-256. The loader checks integrity on cache fill. A single operator atomically swaps the local version pointer. The drill switches back, checks a known prediction and version, then restores the candidate. This tests a rollback mechanism, not an actual outage. Prevent unauthorized registry writes separately. Hashing alone cannot authenticate the author.
6. **Audit.** evidence/run.json contains metrics and model identifiers. evidence/drill.txt records state transitions. The 1,078 successful HTTP predictions are three passes over 359 validation images plus one rollback probe. One extra invalid request was intentionally rejected. The holdout was scored offline. Four client threads measure local round-trip latency, not production capacity.

## Failure boundary

The [brightness sweep](evidence/sensitivity.txt) shows revised validation accuracy falling to 88% at 5% brightness. At 2%, rounding removes all signal. Blank scans are rejected. At scale, replicas would need centralized metrics and delayed labels for monitoring predictive quality.

The [CI example](ci-example.yml) and [deployment guide](DEPLOY.md) are templates. This branch does not trigger deployment.
