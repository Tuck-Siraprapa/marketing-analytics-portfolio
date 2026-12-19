"""Try a fresh sensitivity analysis on validation examples, never the test set."""
import numpy as np
import model

train, (x,y,_), _ = model.split()
base, revised = [model.fit(train,a) for a in (False,True)]
print('Light    Baseline   Revised   Drift   Blank')
for level in [1,.85,.65,.45,.25,.18,.10,.05,.02]:
    rows = np.rint(level*x)
    valid = rows.max(axis=1)>0
    if not valid.any():
        print(f'{level:5.0%}    All blank, reject at API boundary')
        continue
    scores = [(model.probabilities(m,rows[valid]).argmax(axis=1)==y[valid]).mean()
              for m in (base,revised)]
    drift = abs(rows[valid].mean()/base['reference']-1)>.30
    print(f'{level:5.0%}    {scores[0]:7.1%}   {scores[1]:7.1%}   {str(drift):5}   {sum(~valid)}')
