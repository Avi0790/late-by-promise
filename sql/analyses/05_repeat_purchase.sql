-- Question: Do customers whose first order was late come back less often?
-- Limit: Only 180 days after delivery are observed. The regression in results/findings.json adds state and month.
WITH first_order AS (SELECT DISTINCT ON (person_id) person_id, delivered_at, is_late FROM mart.delivery ORDER BY person_id, purchased_at, order_id),
returned AS (  -- one row per person who ordered again in the window, whatever the later order's status
  SELECT DISTINCT f.person_id FROM first_order f JOIN clean.customers c USING (person_id) JOIN clean.orders o USING (customer_id)
  WHERE o.purchased_at > f.delivered_at AND o.purchased_at <= f.delivered_at + interval '180 days')
SELECT CASE WHEN is_late THEN 'First order late' ELSE 'First order on time' END AS first_order, count(*) AS customers, round(avg((r.person_id IS NOT NULL)::int), 4) AS returned_within_180_days
FROM first_order f LEFT JOIN returned r USING (person_id) WHERE f.delivered_at < '2018-03-01' GROUP BY 1 ORDER BY 1
