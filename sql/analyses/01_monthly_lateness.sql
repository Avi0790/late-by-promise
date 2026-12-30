-- Question: How often are orders late, and how much slack is in the promise?
-- Limit: November 2017 is Black Friday. The February and March 2018 peak has no explanation in the data.
SELECT to_char(month, 'YYYY-MM') AS month, count(*) AS orders, round(avg(is_late::int), 4) AS late_rate, round(avg(promised_days), 1) AS avg_promised_days, round(avg(actual_days), 1) AS avg_actual_days
FROM mart.delivery GROUP BY month ORDER BY month
