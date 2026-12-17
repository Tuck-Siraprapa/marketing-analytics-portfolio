"""Rebuild scores from exported points, independently verify WoE and test statistics."""
import numpy as np
from scipy.stats import rankdata
from scorecard import (items,train,test,y,card,base,p,pred,actual,auc,ks,report,loss,adverse,psi)
score=np.full(len(y),base)
for name,(values,cuts) in items.items():
    bins=np.searchsorted(cuts,values,side='left')
    rows=card[card.feature==name]
    good=np.bincount(bins[train][y.loc[train]==0],minlength=len(rows))+.5
    bad=np.bincount(bins[train][y.loc[train]==1],minlength=len(rows))+.5
    np.testing.assert_allclose(np.log(good*bad.sum()/(bad*good.sum())),rows.woe)
    score+=rows.points.to_numpy()[bins]
rebuilt=1/(1+20*2**((score-600)/20))
np.testing.assert_allclose(rebuilt,p)
n=int(actual.sum()); m=len(test)-n
check=(rankdata(pred)[actual==1].sum()-n*(n+1)/2)/(m*n)
grid=np.unique(pred)
def ecdf(target):
    return np.searchsorted(np.sort(pred[actual==target]),grid,side='right')/(n if target else m)
assert np.isclose(check,auc) and np.isclose(abs(ecdf(1)-ecdf(0)).max(),ks)
mid=(pred>report.upper_pd[2])&(pred<=report.upper_pd[3])
assert mid.sum()==1816 and actual[mid].sum()==302
gap=(actual[mid].mean()-pred[mid].mean())*100
assert round(gap,2)==3.16
odds=pred/(1-pred)
assert np.isclose(sum(rebuilt[test])*4500,loss)
assert np.isclose(sum(1/(1+1/(1.5*odds)))*4500,adverse)
assert round(psi,5)==.00032
print('Checks passed. Middle band expected defaults, actual defaults, gap in pp:',pred[mid].sum(),actual[mid].sum(),gap)
