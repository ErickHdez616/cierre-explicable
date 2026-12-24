-- One invoice per row. Aggregate partial postings before joining invoices.
-- Snapshot means that the day of the event and its capture are both in scope.
WITH movements AS (
  SELECT e.invoice,
    sum(CASE e.kind WHEN 'payment' THEN e.cents
                    WHEN 'reverse' THEN -e.cents ELSE 0 END) AS paid,
    sum(CASE WHEN e.kind = 'credit' THEN e.cents ELSE 0 END) AS credits,
    count(*) AS n
  FROM events AS e
  WHERE e.recorded <= :day AND e.posted <= :day
  GROUP BY e.invoice
), documents AS (
  SELECT i.*, coalesce(m.paid, 0) AS paid, coalesce(m.credits, 0) AS credits,
    coalesce(m.n, 0) AS entries,
    CAST(julianday(:day) - julianday(i.due) AS INTEGER) AS days
  FROM invoices AS i
  LEFT JOIN movements AS m ON m.invoice = i.id
  WHERE i.issued <= :day
), residual AS (
  SELECT *, cents - paid - credits AS net FROM documents
)
SELECT *,
  max(net, 0) AS balance,
  max(-net, 0) AS excess,
  CASE WHEN days > 0 AND net > 0 THEN net ELSE 0 END AS overdue,
  CASE WHEN net < 0 THEN 'excess'
       WHEN net = 0 THEN 'settled'
       WHEN days <= 0 THEN 'current'
       WHEN days <= 30 THEN '1-30'
       WHEN days <= 60 THEN '31-60'
       WHEN days <= 90 THEN '61-90'
       ELSE '91+' END AS band
FROM residual
ORDER BY id;
