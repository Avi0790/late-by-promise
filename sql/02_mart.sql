DROP SCHEMA IF EXISTS mart CASCADE; CREATE SCHEMA mart;

-- GRAIN: one row per seller within an order.
-- handed_over_at belongs to the ORDER. The source has no handover time per seller, so for orders with several sellers
-- seller_missed_limit stays NULL: nobody can tell whose parcel was late. `attributable` marks the rows where one can.
CREATE TABLE mart.seller_order AS
SELECT i.order_id, i.seller_id, s.state AS seller_state, count(*) AS items, sum(i.price) AS goods_value, sum(i.freight) AS freight, max(i.handover_limit_at) AS handover_limit_at,
       count(*) OVER (PARTITION BY i.order_id) AS sellers_in_order, o.handed_over_at AS order_handed_over_at,
       count(*) OVER (PARTITION BY i.order_id) = 1 AND o.handed_over_at IS NOT NULL AS attributable,
       CASE WHEN count(*) OVER (PARTITION BY i.order_id) = 1 THEN o.handed_over_at > max(i.handover_limit_at) END AS seller_missed_limit,
       6371 * 2 * asin(sqrt(power(sin(radians(cp.lat - sp.lat) / 2), 2) + cos(radians(cp.lat)) * cos(radians(sp.lat)) * power(sin(radians(cp.lng - sp.lng) / 2), 2))) AS distance_km
FROM clean.items i JOIN clean.orders o USING (order_id) JOIN clean.customers c USING (customer_id) JOIN clean.sellers s USING (seller_id)
LEFT JOIN clean.postcodes cp ON cp.zip = c.zip LEFT JOIN clean.postcodes sp ON sp.zip = s.zip
GROUP BY i.order_id, i.seller_id, s.state, o.handed_over_at, cp.lat, cp.lng, sp.lat, sp.lng;
ALTER TABLE mart.seller_order ADD PRIMARY KEY (order_id, seller_id);
CREATE INDEX ON mart.seller_order (seller_id);

-- GRAIN: one row per delivered order. Items and sellers are summed BEFORE joining, so nothing is counted twice.
-- delivery_all holds January 2017 to August 2018. Recorded deliveries almost stop after 31 August 2018 (about 365 a day before,
-- about 5 after), so slow orders bought in August are missing and that month looks faster than it was. The analysis table
-- mart.delivery therefore ends with orders bought in July: at least 31 days in which to see them arrive.
-- lead_seller: the seller furthest from the customer, because an order is complete when its last parcel arrives.
-- It is used for route and distance only, never to assign responsibility. For the 98.7% with one seller it is that seller.
CREATE TABLE mart.delivery_all AS
WITH item AS (
  SELECT i.order_id, count(*) AS items, sum(p.weight_g) AS weight_g, sum(p.volume_cm3) AS volume_cm3, (array_agg(p.category ORDER BY i.price DESC, i.item_no))[1] AS category
  FROM clean.items i LEFT JOIN clean.products p USING (product_id) GROUP BY 1),
sel AS (
  SELECT order_id, count(*) AS sellers, sum(goods_value) AS goods_value, sum(freight) AS freight, max(handover_limit_at) AS last_limit_at, bool_and(seller_missed_limit) AS seller_missed_limit, bool_or(attributable) AS attributable
  FROM mart.seller_order GROUP BY 1),
lead AS (SELECT DISTINCT ON (order_id) order_id, seller_id, seller_state, distance_km FROM mart.seller_order ORDER BY order_id, distance_km DESC NULLS LAST, seller_id)
SELECT o.order_id, c.person_id, c.state AS customer_state, l.seller_state, l.seller_id AS lead_seller_id, CASE WHEN x.sellers = 1 THEN l.seller_id END AS sole_seller_id, x.sellers, x.sellers > 1 AS multi_seller,
       i.items, i.category, x.goods_value, x.freight, i.weight_g, i.volume_cm3, l.distance_km,
       o.purchased_at, date_trunc('month', o.purchased_at)::date AS month, o.approved_at, o.handed_over_at, x.last_limit_at AS handover_limit_at, o.delivered_at, o.promised_on,
       o.promised_on - o.purchased_at::date AS promised_days, o.delivered_at::date - o.purchased_at::date AS actual_days, o.delivered_at::date - o.promised_on AS days_late,
       o.delivered_at::date > o.promised_on AS is_late, x.seller_missed_limit,
       extract(epoch FROM o.handed_over_at - o.purchased_at) / 86400 AS handling_days, extract(epoch FROM o.delivered_at - o.handed_over_at) / 86400 AS transit_days,
       CASE WHEN o.delivered_at::date <= o.promised_on THEN 'not late' WHEN NOT x.attributable OR o.delivered_at < o.handed_over_at THEN 'cannot be attributed'
            WHEN x.seller_missed_limit THEN 'late handover' ELSE 'late after timely handover' END AS delay_pattern,
       COALESCE(o.handed_over_at < o.approved_at, false) AS handover_before_approval, COALESCE(o.delivered_at < o.handed_over_at, false) AS delivery_before_handover,
       r.score, r.survey_sent_on, r.answered_at, r.answered_at < o.delivered_at AS reviewed_before_arrival
FROM clean.orders o JOIN item i USING (order_id) JOIN sel x USING (order_id) JOIN lead l USING (order_id) JOIN clean.customers c USING (customer_id) LEFT JOIN clean.reviews r USING (order_id)
WHERE o.status = 'delivered' AND o.delivered_at IS NOT NULL AND o.purchased_at >= '2017-01-01' AND o.purchased_at < '2018-09-01';
ALTER TABLE mart.delivery_all ADD PRIMARY KEY (order_id);

CREATE TABLE mart.delivery AS SELECT * FROM mart.delivery_all WHERE purchased_at < '2018-08-01';
ALTER TABLE mart.delivery ADD PRIMARY KEY (order_id);
CREATE INDEX ON mart.delivery (person_id); CREATE INDEX ON mart.delivery (sole_seller_id); CREATE INDEX ON mart.delivery (purchased_at);

-- Orders that were shipped, whose promised date has passed, and that never got a delivery date. The main late rate leaves
-- them out because no arrival is known. Counting them as late gives the upper reading of the late rate.
CREATE TABLE mart.never_recorded AS
SELECT o.order_id, date_trunc('month', o.purchased_at)::date AS month, c.state AS customer_state, o.promised_on FROM clean.orders o JOIN clean.customers c USING (customer_id)
WHERE o.status = 'shipped' AND o.delivered_at IS NULL AND o.promised_on < '2018-08-31' AND o.purchased_at >= '2017-01-01' AND o.purchased_at < '2018-08-01';
ANALYZE mart.seller_order; ANALYZE mart.delivery_all; ANALYZE mart.delivery;
