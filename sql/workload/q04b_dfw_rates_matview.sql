-- Q4b same as Q4 but using the materialized view
SELECT cv.code, cv.title, cs.graded, cs.avg_gpa, cs.dfw_pct
FROM course_stats cs JOIN course_v cv USING (course_id)
WHERE cs.graded >= 200
ORDER BY cs.dfw_pct DESC
LIMIT 10;
