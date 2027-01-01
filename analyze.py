"""Offline synthetic case. Run from this folder with Python 3.11+."""
import sqlite3,json
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
r=np.random.default_rng(2701)
events=[]
for i in range(12000):
    month=i//2000+1
    channel=r.choice(['Organic','Referral','Paid'])
    def add(day,event,amount=0):
        events.append((i,month,channel,day,event,amount))
    add(0,'registration')
    if r.random()>.86: continue
    add(1,'verified')
    if r.random()>{'Organic':.78,'Referral':.83,'Paid':.68}[channel]: continue
    add(2,'funded')
    intent=r.beta(2,2)
    for day in range(3,91):
        if r.random()<.025+.27*intent:
            add(day,'login')
            if r.random()<.38*intent:
                add(day,'trade',round(r.lognormal(10,.7),2))
        if day in (30,60) and r.random()<.25: intent*=.18
e=pd.DataFrame(events,columns=['id','cohort','channel','age','event','amount'])
db=sqlite3.connect(':memory:')
e.to_sql('events',db,index=False)
a=pd.read_sql(Path('funnel.sql').read_text(),db)
assert len(a)==12000 and a.id.is_unique and (a.verified>=a.funded).all() and (a.funded>=a.activated).all()
assert np.isclose(a.turnover.sum(),e.amount.sum())
assert set(a.loc[a.activated==1,'id'])==set(e.loc[e.event=='trade','id'])
e.to_csv('events.csv',index=False)
a.to_csv('accounts.csv',index=False)
# Day-30 score predicts absence of trades during days 61-90.
t=a[a.m1==1].copy()
x=t[['visits30','trades30','last30']]
y=1-t.m3
train=t.cohort<=2
test=t.cohort>=5
model=LogisticRegression().fit(x[train],y[train])
score=model.predict_proba(x[test])[:,1]
print('Test',test.sum(),'AUC',roc_auc_score(y[test],score))
print(a[['verified','funded','activated','m1','m2','m3']].sum(),len(e),a.segment.value_counts())
print(a[a.funded==1].groupby('channel').activated.agg(['size','sum','mean']))
print(a[a.m1==1].m3.mean())
# Dashboard cells carry counts. Retention always uses first-month traders.
cells=[]
for (m,ch),g in a.groupby(['cohort','channel']):
    h=g[g.m1==1]
    cells.append([int(m),str(ch),len(g),int(g.verified.sum()),int(g.funded.sum()),int(g.activated.sum()),len(h),int(h.m2.sum()),int(h.m3.sum()),round(float(g.turnover.sum()),2)])
Path('Investor_Dashboard.html').write_text(Path('dashboard.template').read_text().replace('CELLS',json.dumps(cells)))
