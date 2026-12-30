-- Question: Which destinations are late most often, and are they promised enough time?
-- Limit: States with fewer than 300 orders are left out.
SELECT customer_state AS state, count(*) AS orders, round(avg(is_late::int), 4) AS late_rate, round(avg(promised_days), 1) AS avg_promised_days, round(avg(actual_days), 1) AS avg_actual_days, round(percentile_cont(0.9) WITHIN GROUP (ORDER BY actual_days)::numeric, 0) AS days_for_90_percent
FROM mart.delivery GROUP BY 1 HAVING count(*) >= 300 ORDER BY late_rate DESC
