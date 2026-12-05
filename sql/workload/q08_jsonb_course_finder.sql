-- Q8 machine learning courses with 14 or fewer hours a week
SELECT cv.code, cv.title, cv.details->>'format' AS format,
       (cv.details->>'workload_hours')::int AS workload_hours,
       round(avg(r.rating), 2) AS avg_rating, count(r.review_id) AS reviews
FROM course_v cv
LEFT JOIN section s       ON s.course_id = cv.course_id
LEFT JOIN course_review r ON r.section_id = s.section_id
WHERE cv.details @> '{"tags": ["machine-learning"]}'
  AND (cv.details->>'workload_hours')::int <= 14
GROUP BY cv.code, cv.title, cv.details
ORDER BY avg_rating DESC NULLS LAST;
