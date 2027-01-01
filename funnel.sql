WITH account AS (
 SELECT id, cohort, channel,
 max(event='verified') verified, max(event='funded') funded,
 max(event='trade') activated,
 sum(event='trade' and age<=30) trades30,
 max(case when event='trade' and age<=30 then age end) last30,
 sum(event='login' and age<=30) visits30,
 max(event='trade' and age between 1 and 30) m1,
 max(event='trade' and age between 31 and 60) m2,
 max(event='trade' and age between 61 and 90) m3,
 sum(amount) turnover
 FROM events GROUP BY id,cohort,channel
)
SELECT *, CASE WHEN verified=0 THEN 'Awaiting verification'
 WHEN funded=0 THEN 'Verified, unfunded'
 WHEN activated=0 THEN 'Funded, no trade'
 WHEN m3=0 THEN 'Inactive'
 WHEN m1+m2+m3=3 THEN 'Consistent'
 ELSE 'Occasional' END AS segment
FROM account ORDER BY id;
