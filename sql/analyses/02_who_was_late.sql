-- Question: When an order is late, did the seller or the carrier lose the time?
-- Limit: 'Seller' means handed to the carrier after the seller's own limit. Both can contribute; the seller is named first.
SELECT CASE WHEN seller_missed_limit THEN 'Seller missed the handover limit' WHEN seller_missed_limit IS NULL THEN 'Unknown' ELSE 'Seller on time, late afterwards' END AS situation,
       count(*) AS late_orders, round(count(*)::numeric / sum(count(*)) OVER (), 4) AS share_of_late_orders
FROM mart.delivery WHERE is_late GROUP BY 1 ORDER BY 2 DESC
