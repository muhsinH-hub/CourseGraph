-- Q4 courses with the highest D/F/W rate
SELECT cv.code, cv.title,
       count(*) AS graded,
       round(avg(g.points), 2) AS avg_gpa,
       round(100.0 * avg((e.grade IN ('D','F','W'))::int), 1) AS dfw_pct
FROM enrollment e
JOIN section s     ON s.section_id = e.section_id
JOIN course_v cv   ON cv.course_id = s.course_id
JOIN grade_scale g ON g.grade = e.grade
GROUP BY cv.code, cv.title
HAVING count(*) >= 200
ORDER BY dfw_pct DESC
LIMIT 10;
