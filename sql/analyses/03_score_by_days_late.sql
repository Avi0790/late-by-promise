-- Question: How does the review score change with each day of delay?
-- Limit: Describes a link. Late orders also differ in distance, season and product.
SELECT CASE WHEN days_late <= -7 THEN '1: 7+ days early' WHEN days_late < 0 THEN '2: 1-6 days early' WHEN days_late = 0 THEN '3: on the promised day' WHEN days_late <= 3 THEN '4: 1-3 days late' WHEN days_late <= 7 THEN '5: 4-7 days late'
            WHEN days_late <= 14 THEN '6: 8-14 days late' ELSE '7: 15+ days late' END AS arrival, count(score) AS reviews, round(avg(score), 2) AS avg_score, round(avg((score = 1)::int), 4) AS one_star_share
FROM mart.delivery WHERE score IS NOT NULL GROUP BY 1 ORDER BY 1
