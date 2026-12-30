-- Question: How far from the promised day do orders arrive?
-- Limit: The ends are grouped: 30 or more days early, 20 or more days late.
SELECT greatest(least(days_late, 20), -30) AS days_after_promise, count(*) AS orders FROM mart.delivery GROUP BY 1 ORDER BY 1
