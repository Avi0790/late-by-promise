-- Question: Do customers rate the delivery before they have the product?
-- Limit: People who wait to answer may be more patient, so the difference is not purely an effect of timing.
SELECT CASE WHEN is_late THEN 'Late' ELSE 'On time' END AS delivery, CASE WHEN reviewed_before_arrival THEN 'Reviewed before arrival' ELSE 'Reviewed after arrival' END AS review_time,
       count(*) AS reviews, round(count(*)::numeric / sum(count(*)) OVER (PARTITION BY is_late), 4) AS share, round(avg(score), 2) AS avg_score, round(avg((score = 1)::int), 4) AS one_star_share
FROM mart.delivery WHERE score IS NOT NULL GROUP BY is_late, reviewed_before_arrival ORDER BY 1, 2
