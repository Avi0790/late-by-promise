-- Question: When an order is late, had the seller handed it over in time?
-- Limit: The pattern says where time was lost, not who is to blame. Orders with several sellers cannot be attributed.
SELECT delay_pattern AS situation, count(*) AS late_orders, round(count(*)::numeric / sum(count(*)) OVER (), 4) AS share_of_late_orders,
       round(avg((extract(epoch FROM handed_over_at - handover_limit_at) / 86400 >= days_late)::int) FILTER (WHERE delay_pattern = 'late handover'), 4) AS share_where_handover_overrun_covers_the_delay
FROM mart.delivery WHERE is_late GROUP BY 1 ORDER BY 2 DESC
