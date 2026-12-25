# ML task audit • Can a perfect score survive a feature check?

**Verdict — reject the original task and accept the corrected exercise.** The original solution reads a result that arrives after prediction. Its perfect score gives no evidence of predictive skill.

**Task.** Flag equipment faults before inspection using current vibration and temperature. Train one depth-four decision tree and report positive-class F1 on a fixed, stratified 25% holdout. A valid solution must beat the all-negative F1 baseline without using future information. This is a solvable screening exercise on 2,000 independent synthetic records. It cannot establish field performance.

| Finding | Evidence from the controlled run | Required change |
|---|---|---|
| Blocking • target leakage | The inspection result copies the label. With only this flaw present, F1 is 1.000. | Allow only the two available sensor readings. Reject any extra field before training. |
| Major • wrong metric | Only 54 of 500 test rows are faults. Always predicting no fault earns 89.2% accuracy and zero positive F1. | Score class 1 with F1. Keep accuracy as a diagnostic only. |
| Minor • redundant training | Five identical fits gave the same predictions as one. | Fit once per split. If measuring variability, vary the split and report the distribution. |

**Retest.** With only the two sensor readings, accuracy was 94.0% and positive F1 was 0.674. The lower F1 reflects a valid task. The tests check the combined defects, each defect in isolation, a clean control, disjoint indices and repeat predictions. They check this explicit feature contract, not arbitrary hidden proxies.

**Reproduce** with Python 3.12 in a fresh virtual environment. Run `python -m pip install -r requirements.txt` and then `python audit.py` without optimization. Compare the output with [the recorded run](results.txt). The [script](audit.py) fixes seed 42 for generation, splitting and fitting.

*AI-assisted portfolio demonstration. The flaws were deliberately introduced. No client data or production model was used.*
