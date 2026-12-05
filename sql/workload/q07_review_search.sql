-- Q7 search reviews for heavy workload from people who wouldn't recommend
SELECT cv.code, cv.title, r.rating,
       round(ts_rank(r.body_tsv, q)::numeric, 3) AS relevance,
       r.meta->>'hours_per_week' AS hrs_per_week,
       left(r.body, 90) AS snippet
FROM course_review r
JOIN section s   ON s.section_id = r.section_id
JOIN course_v cv ON cv.course_id = s.course_id
CROSS JOIN websearch_to_tsquery('english', 'heavy workload') q
WHERE r.body_tsv @@ q
  AND r.meta @> '{"would_recommend": false}'
ORDER BY relevance DESC, r.review_id
LIMIT 15;
