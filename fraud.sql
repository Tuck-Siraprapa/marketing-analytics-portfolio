-- GoogleSQL for BigQuery. Run as one script. All objects are temporary.
-- One focal account per transfer. Counterparty IDs are external to this cohort.
-- Day 14 is the review day. Amounts are whole THB. Times are minutes after midnight.
CREATE TEMP TABLE cohort AS
SELECT acct, CASE
  WHEN acct <= 12 THEN 'rapid_relay'
  WHEN acct <= 16 THEN 'fewer_senders'
  WHEN acct <= 20 THEN 'delayed_relay'
  WHEN acct <= 45 THEN 'regular_merchant'
  WHEN acct <= 50 THEN 'group_collection'
  ELSE 'routine' END AS scenario
FROM UNNEST(GENERATE_ARRAY(1,2000)) AS acct;

CREATE TEMP TABLE ledger AS
WITH schedule AS (
 SELECT acct, d, 1000 + MOD(acct*37+d*13,400) AS unit_amt,
 CASE WHEN scenario='regular_merchant' OR (d=14 AND scenario!='routine')
 THEN IF(scenario='fewer_senders',3,5) ELSE 1 END AS n,
 IF(d=14 AND scenario='delayed_relay',75,10) AS lag_min
 FROM cohort CROSS JOIN UNNEST(GENERATE_ARRAY(1,14)) AS d
)
SELECT acct,d,540+k*2 AS minute_no,'in' AS flow,acct*10+k AS party,unit_amt AS amt
FROM schedule CROSS JOIN UNNEST(GENERATE_ARRAY(1,n)) AS k
UNION ALL
SELECT acct,d,540+2*n+lag_min,'out',30000+acct,
 IF(n=1,unit_amt-300,unit_amt*n-100) FROM schedule;

ASSERT (SELECT COUNT(*) FROM ledger)=57492 AS 'Check row count';
ASSERT (SELECT COUNT(*) FROM ledger WHERE amt<=0 OR party IS NULL)=0 AS 'Invalid transfer';

-- No scenario or label fields enter the scoring tables.
CREATE TEMP TABLE daily AS
SELECT acct,d,COUNT(DISTINCT IF(flow='in',party,NULL)) AS senders,
 SUM(IF(flow='in',amt,0)) AS incoming,
 MAX(IF(flow='in',minute_no,NULL)) AS last_in
FROM ledger GROUP BY acct,d;

CREATE TEMP TABLE features AS
WITH history AS (
 SELECT *, AVG(senders) OVER(PARTITION BY acct ORDER BY d
 ROWS BETWEEN 13 PRECEDING AND 1 PRECEDING) AS typical
 FROM daily
)
SELECT h.acct,h.senders,h.typical,h.incoming,h.last_in,
 SUM(IF(l.minute_no>h.last_in AND l.minute_no<=h.last_in+30,l.amt,0)) AS out30
FROM history h JOIN ledger l ON l.acct=h.acct AND l.d=h.d
WHERE h.d=14 AND l.flow='out'
GROUP BY h.acct,h.senders,h.typical,h.incoming,h.last_in;

CREATE TEMP TABLE scores AS
WITH flags AS (
 SELECT *,senders>=4 AND out30*10>=incoming*9 AS base_flag FROM features
)
SELECT *,base_flag AND senders>=3*typical AS review_flag FROM flags;

ASSERT (SELECT COUNT(*) FROM scores)=2000 AS 'Coverage failure';

-- Evaluate only after scoring. Positives are scripted patterns, not proven fraud.
CREATE TEMP TABLE evaluation AS
SELECT s.*, c.scenario, c.scenario IN ('rapid_relay','fewer_senders','delayed_relay') AS target
FROM scores s JOIN cohort c ON s.acct=c.acct;

-- Output 1. Prioritize rapid pass-through for manual review.
SELECT acct,senders,typical,incoming,last_in,out30 FROM scores
WHERE review_flag ORDER BY out30 DESC,acct;
-- Output 2. Compare rules on the identical review day.
WITH variants AS (
 SELECT 'base' AS rule_name,base_flag AS flagged,target FROM evaluation
 UNION ALL SELECT 'history',review_flag,target FROM evaluation
)
SELECT rule_name,COUNTIF(flagged) AS alerts,COUNTIF(flagged AND target) AS hits,
 COUNTIF(flagged AND NOT target) AS false_alerts,COUNTIF(NOT flagged AND target) AS misses
FROM variants GROUP BY rule_name ORDER BY rule_name;
-- Output 3. Investigate misses and benign lookalikes.
SELECT scenario,COUNT(*) AS accounts,COUNTIF(base_flag) AS base_alerts,
 COUNTIF(review_flag) AS history_alerts FROM evaluation GROUP BY scenario ORDER BY scenario;
-- Output 4. Trace a review case, a regular merchant and a benign collection.
SELECT acct,minute_no,flow,party,amt FROM ledger WHERE d=14 AND acct IN (1,21,46)
ORDER BY acct,minute_no;
