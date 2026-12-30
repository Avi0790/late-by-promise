-- Question: What is wrong with the raw data?
-- Limit: These rows stay in the data. Each count says how much a result could be affected.
SELECT 'Orders without items' AS problem, count(*) AS rows FROM clean.orders o WHERE NOT EXISTS (SELECT 1 FROM clean.items i WHERE i.order_id = o.order_id)
UNION ALL SELECT 'Delivered, but no delivery date', count(*) FROM clean.orders WHERE status = 'delivered' AND delivered_at IS NULL
UNION ALL SELECT 'Handed to carrier before approval', count(*) FROM clean.orders WHERE handed_over_at < approved_at
UNION ALL SELECT 'Delivered before handed to carrier', count(*) FROM clean.orders WHERE delivered_at < handed_over_at
UNION ALL SELECT 'Orders with several reviews', count(*) FROM (SELECT order_id FROM raw.reviews GROUP BY 1 HAVING count(*) > 1) x
UNION ALL SELECT 'Products without a category', count(*) FROM clean.products WHERE category = 'unknown'
UNION ALL SELECT 'Delivered orders without distance', count(*) FROM mart.delivery WHERE distance_km IS NULL
UNION ALL SELECT 'Delivered orders without review', count(*) FROM mart.delivery WHERE score IS NULL
ORDER BY rows DESC, problem
