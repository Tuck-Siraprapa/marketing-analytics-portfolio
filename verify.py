"""Translate the GoogleSQL statements and run in an isolated DuckDB database."""
from pathlib import Path
import duckdb, sqlglot, csv
root=Path(__file__).resolve().parent
db=duckdb.connect()
out=root/'results'
out.mkdir(exist_ok=True)
names=iter(['queue','comparison','segments','traces'])
for statement in sqlglot.parse((root/'fraud.sql').read_text(),read='bigquery'):
    if not statement: continue
    sql=statement.sql(dialect='duckdb',unsupported_level=sqlglot.ErrorLevel.RAISE,comments=False)
    if sql.startswith('ASSERT'): continue  # equivalent checks below
    result=db.execute(sql)
    if statement.key in ('select','union'):
        name=next(names)
        rows=result.fetchall()
        with (out/(name+'.csv')).open('w',newline='') as f:
            w=csv.writer(f)
            w.writerow([i[0] for i in result.description])
            w.writerows(rows)
        print(name,rows[:2])
        if name=='comparison': assert rows==[('base',42,12,30,8),('history',17,12,5,8)]
        if name=='queue': assert {i[0] for i in rows}==set(range(1,13))|set(range(46,51))
        if name=='traces': assert len(rows)==18
assert next(names,None) is None
def check(q, expected):
    actual=db.execute(q).fetchone()
    assert actual==expected,(q,actual)
check('SELECT count(*),count(distinct (acct,d,minute_no)),min(amt)>0,count(party) FROM ledger',(57492,57492,True,57492))
check('SELECT count(*),count(distinct acct),count(typical) FROM scores',(2000,2000,2000))
check('SELECT senders,typical,incoming,last_in,out30 FROM scores WHERE acct=1',(5,1,6095,550,5995))
check('SELECT count(*) FROM scores WHERE acct BETWEEN 17 AND 20 AND out30=0',(4,))
check('SELECT count(*) FROM scores WHERE acct BETWEEN 21 AND 45 AND typical=5 AND NOT review_flag',(25,))
print('All checks passed')
