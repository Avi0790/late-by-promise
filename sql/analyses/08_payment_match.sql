-- Question: Do payments equal goods plus freight?
-- Limit: Small differences can be installment interest, which the data does not show separately.
WITH i AS (SELECT order_id, sum(price + freight) AS due FROM clean.items GROUP BY 1), p AS (SELECT order_id, sum(amount) AS paid, max(installments) AS inst FROM clean.payments GROUP BY 1)
SELECT CASE WHEN p.order_id IS NULL THEN 'No payment recorded' WHEN abs(paid - due) <= 0.02 THEN 'Equal' WHEN paid > due THEN 'Paid more' ELSE 'Paid less' END AS result, count(*) AS orders, round(count(*)::numeric / sum(count(*)) OVER (), 5) AS share,
       round(sum(COALESCE(paid, 0) - due), 2) AS difference_brl, round(avg((inst > 1)::int), 3) AS share_in_installments
FROM i LEFT JOIN p USING (order_id) GROUP BY 1 ORDER BY orders DESC
