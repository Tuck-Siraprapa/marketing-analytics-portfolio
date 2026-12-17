"""AI-assisted educational work sample. Run with Python from the project directory.
Data: I. Yeh (2009), UCI Default of Credit Card Clients, doi:10.24432/C55S3H, CC BY 4.0.
"""
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, brier_score_loss
from scipy.stats import ks_2samp

d=pd.read_csv('UCI_Credit_Card.csv')
y=d['default.payment.next.month']
assert d.shape==(30000,25) and d.ID.nunique()==30000 and y.sum()==6636
assert set(y)=={0,1} and not d.isna().any().any()
train,test=train_test_split(d.index,test_size=.3,random_state=42,stratify=y)
assert not set(train)&set(test)
# Fixed cutoffs. No IDs, demographics or forward-looking payment data enter the score.
items={'September repayment code':(d.PAY_0,[-2,-1,0,1,2]),
'Worst April to August code':(d[['PAY_'+str(i) for i in range(2,7)]].max(axis=1),[-2,-1,0,1,2]),
'Credit limit (NTD)':(d.LIMIT_BAL,[30000,60000,100000,200000,300000]),
'September bill / limit':(d.BILL_AMT1/d.LIMIT_BAL,[0,.1,.3,.6,.9,1]),
'September payment (NTD)':(d.PAY_AMT1,[0,1000,3000,5000,10000])}
X=pd.DataFrame(index=d.index)
tables=[]
for name,(values,cuts) in items.items():
    bins=pd.cut(values,[-np.inf]+cuts+[np.inf])
    counts=pd.crosstab(bins.loc[train],y.loc[train]).reindex(bins.cat.categories,fill_value=0)
    shares=(counts+.5)/(counts.sum()+.5*len(counts))
    woe=np.log(shares[0]/shares[1])
    X[name]=bins.map(woe.to_dict()).astype(float)
    tables.append(pd.DataFrame(dict(feature=name,interval=counts.index.astype(str),good=counts[0],bad=counts[1],woe=woe,iv_component=(shares[0]-shares[1])*woe)))
assert X.notna().all().all()
model=LogisticRegression(C=1,max_iter=1000,tol=1e-9).fit(X.loc[train],y.loc[train])
factor=20/np.log(2)
base=600-factor*np.log(20)-factor*model.intercept_[0]
card=pd.concat(tables,ignore_index=True)
card['points']=-factor*card.woe*card.feature.map(dict(zip(X.columns,model.coef_[0])))
card.to_csv('points.csv',index=False)
card.groupby('feature').iv_component.sum().to_csv('information_value.csv')
p=pd.Series(model.predict_proba(X)[:,1])
points=base-factor*(X@model.coef_[0])
assert np.allclose(points,600+factor*np.log((1-p)/p/20))
actual=y.loc[test]; pred=p.loc[test]
auc=roc_auc_score(actual,pred)
ks=ks_2samp(pred[actual==0],pred[actual==1]).statistic
brier=brier_score_loss(actual,pred)
# Compare fixed train-derived score bands. Ties remain together.
edges=np.r_[-np.inf,p.loc[train].quantile([.2,.4,.6,.8]).values,np.inf]
bands=pd.cut(p,edges,labels=False)+1
report=pd.DataFrame(dict(band=bands.loc[test],pd=pred,default=actual)).groupby('band').agg(n=('pd','size'),expected=('pd','mean'),observed=('default','mean'),defaults=('default','sum'))
a=bands.loc[train].value_counts(normalize=True).sort_index()
b=bands.loc[test].value_counts(normalize=True).sort_index()
assert len(a)==len(b)==5
report['train_share']=a
report['test_share']=b
report['upper_pd']=edges[1:]
report['psi_component']=(b-a)*np.log(b/a)
psi=report.psi_component.sum()
report.to_csv('calibration.csv')
# Hypothetical level exposures. No discounting, IFRS 9 staging or fitted recoveries.
ead=10000
lgd=.45
loss=pred.sum()*ead*lgd
stress=1.5*pred/(1-pred+1.5*pred)
adverse=stress.sum()*ead*lgd
print('base points',base,'auc',auc,'gini',2*auc-1,'KS',ks,'brier',brier,'PSI',psi)
print(pred.mean(),actual.mean(),loss,adverse)
print(report.to_string())
print(card.groupby('feature').iv_component.sum())
