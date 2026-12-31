-- Typed copies of the published tables. Nothing is dropped here except exact duplicates of map points.
DROP SCHEMA IF EXISTS clean CASCADE; CREATE SCHEMA clean;

CREATE TABLE clean.orders AS
SELECT order_id, customer_id, order_status AS status, order_purchase_timestamp::timestamp AS purchased_at, order_approved_at::timestamp AS approved_at,
       order_delivered_carrier_date::timestamp AS handed_over_at, order_delivered_customer_date::timestamp AS delivered_at, order_estimated_delivery_date::date AS promised_on
FROM raw.orders;
ALTER TABLE clean.orders ADD PRIMARY KEY (order_id);

CREATE TABLE clean.items AS
SELECT order_id, order_item_id::int AS item_no, product_id, seller_id, shipping_limit_date::timestamp AS handover_limit_at, price::numeric(10,2) AS price, freight_value::numeric(10,2) AS freight FROM raw.items;
ALTER TABLE clean.items ADD PRIMARY KEY (order_id, item_no), ADD FOREIGN KEY (order_id) REFERENCES clean.orders;

CREATE TABLE clean.payments AS
SELECT order_id, payment_sequential::int AS seq, payment_type, payment_installments::int AS installments, payment_value::numeric(10,2) AS amount FROM raw.payments;
ALTER TABLE clean.payments ADD PRIMARY KEY (order_id, seq);

-- 551 orders have more than one review. The first answer is kept: it is closest to the delivery.
CREATE TABLE clean.reviews AS
SELECT DISTINCT ON (order_id) order_id, review_id, review_score::int AS score, review_creation_date::date AS survey_sent_on, review_answer_timestamp::timestamp AS answered_at,
       review_comment_message IS NOT NULL AS has_comment
FROM raw.reviews ORDER BY order_id, review_answer_timestamp, review_id;
ALTER TABLE clean.reviews ADD PRIMARY KEY (order_id);

-- customer_id is new for every order. customer_unique_id is the person.
CREATE TABLE clean.customers AS SELECT customer_id, customer_unique_id AS person_id, customer_zip_code_prefix::int AS zip, customer_state AS state FROM raw.customers;
ALTER TABLE clean.customers ADD PRIMARY KEY (customer_id);
CREATE TABLE clean.sellers AS SELECT seller_id, seller_zip_code_prefix::int AS zip, seller_state AS state FROM raw.sellers;
ALTER TABLE clean.sellers ADD PRIMARY KEY (seller_id);

CREATE TABLE clean.products AS
SELECT product_id, COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category, product_weight_g::numeric AS weight_g,
       product_length_cm::numeric * product_height_cm::numeric * product_width_cm::numeric AS volume_cm3
FROM raw.products p LEFT JOIN raw.category_names t USING (product_category_name);
ALTER TABLE clean.products ADD PRIMARY KEY (product_id);

-- The map file has many points per postcode, some outside Brazil. The median ignores those.
CREATE TABLE clean.postcodes AS
SELECT geolocation_zip_code_prefix::int AS zip, percentile_cont(0.5) WITHIN GROUP (ORDER BY geolocation_lat::float8) AS lat, percentile_cont(0.5) WITHIN GROUP (ORDER BY geolocation_lng::float8) AS lng
FROM raw.geolocation WHERE geolocation_lat::float8 BETWEEN -34 AND 6 AND geolocation_lng::float8 BETWEEN -74 AND -34 GROUP BY 1;
ALTER TABLE clean.postcodes ADD PRIMARY KEY (zip);

-- Fresh tables have no statistics yet. Without them the next file can pick a plan that runs for many minutes.
ANALYZE clean.orders; ANALYZE clean.items; ANALYZE clean.payments; ANALYZE clean.reviews; ANALYZE clean.customers; ANALYZE clean.sellers; ANALYZE clean.products; ANALYZE clean.postcodes;
