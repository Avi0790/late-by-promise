DROP SCHEMA IF EXISTS mart CASCADE; CREATE SCHEMA mart;

-- One row per delivered order. Items are summed BEFORE joining, so an order with three items counts once.
-- Period: January 2017 to August 2018. Before that there are gaps, after it only 20 orders.
CREATE TABLE mart.delivery AS
WITH item AS (
  SELECT i.order_id, count(*) AS items, count(DISTINCT i.seller_id) AS sellers, min(i.seller_id) AS seller_id, max(i.handover_limit_at) AS handover_limit_at, sum(i.price) AS goods_value, sum(i.freight) AS freight,
         sum(p.weight_g) AS weight_g, sum(p.volume_cm3) AS volume_cm3, min(p.category) AS category
  FROM clean.items i LEFT JOIN clean.products p USING (product_id) GROUP BY 1)
SELECT o.order_id, c.person_id, c.state AS customer_state, s.state AS seller_state, i.seller_id, i.sellers, i.items, i.category, i.goods_value, i.freight, i.weight_g, i.volume_cm3,
       o.purchased_at, date_trunc('month', o.purchased_at)::date AS month, o.approved_at, o.handed_over_at, i.handover_limit_at, o.delivered_at, o.promised_on,
       o.promised_on - o.purchased_at::date AS promised_days, o.delivered_at::date - o.purchased_at::date AS actual_days, o.delivered_at::date - o.promised_on AS days_late,
       o.delivered_at::date > o.promised_on AS is_late,
       CASE WHEN o.handed_over_at IS NULL THEN NULL ELSE o.handed_over_at > i.handover_limit_at END AS seller_missed_limit,
       6371 * 2 * asin(sqrt(power(sin(radians(cp.lat - sp.lat) / 2), 2) + cos(radians(cp.lat)) * cos(radians(sp.lat)) * power(sin(radians(cp.lng - sp.lng) / 2), 2))) AS distance_km,
       r.score, r.survey_sent_on, r.answered_at, r.answered_at < o.delivered_at AS reviewed_before_arrival
FROM clean.orders o JOIN item i USING (order_id) JOIN clean.customers c USING (customer_id) JOIN clean.sellers s ON s.seller_id = i.seller_id
LEFT JOIN clean.postcodes cp ON cp.zip = c.zip LEFT JOIN clean.postcodes sp ON sp.zip = s.zip LEFT JOIN clean.reviews r USING (order_id)
WHERE o.status = 'delivered' AND o.delivered_at IS NOT NULL AND o.purchased_at >= '2017-01-01' AND o.purchased_at < '2018-09-01';
ALTER TABLE mart.delivery ADD PRIMARY KEY (order_id);
CREATE INDEX ON mart.delivery (person_id); CREATE INDEX ON mart.delivery (seller_id);
ANALYZE mart.delivery;
