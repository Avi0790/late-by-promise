-- Question: Is lateness a problem of a few sellers?
-- Limit: Only orders with one seller. A seller can have many late orders simply because it sells a lot.
WITH s AS (SELECT sole_seller_id, count(*) AS n, count(*) FILTER (WHERE is_late) AS late FROM mart.delivery WHERE sellers = 1 GROUP BY 1), r AS (SELECT *, row_number() OVER (ORDER BY late DESC, sole_seller_id) AS rk FROM s)
SELECT g.top AS top_sellers, round(g.top::numeric / (SELECT count(*) FROM s), 4) AS share_of_sellers, round(sum(late) / (SELECT sum(late) FROM s), 4) AS share_of_late_orders, round(sum(n) / (SELECT sum(n) FROM s), 4) AS share_of_all_orders
FROM (VALUES (10), (50), (100), (200)) g(top) JOIN r ON r.rk <= g.top GROUP BY g.top ORDER BY 1
