-- Q9 courses that the most other courses depend on
WITH RECURSIVE reach(root, course_id) AS (
  SELECT prereq_id, course_id FROM prerequisite
  UNION                                   -- UNION removes duplicates so it stops
  SELECT r.root, p.course_id
  FROM reach r JOIN prerequisite p ON p.prereq_id = r.course_id
)
SELECT cv.code, cv.title,
       count(*) AS courses_unlocked,
       (SELECT count(*) FROM prerequisite p WHERE p.prereq_id = r.root) AS direct_dependents
FROM reach r
JOIN course_v cv ON cv.course_id = r.root
GROUP BY r.root, cv.code, cv.title
ORDER BY courses_unlocked DESC
LIMIT 10;
