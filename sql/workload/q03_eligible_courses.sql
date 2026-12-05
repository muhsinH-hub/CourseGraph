-- Q3 Fall 2026 courses student 3148 can still sign up for
WITH passed AS (
  SELECT s.course_id, min(g.rank) AS best_rank
  FROM enrollment e
  JOIN section s     ON s.section_id = e.section_id
  JOIN grade_scale g ON g.grade = e.grade
  WHERE e.student_id = 3148 AND g.is_passing
  GROUP BY s.course_id
)
SELECT cv.code, cv.title, cv.credits, cv.details->>'format' AS format,
       count(*) AS open_sections
FROM course_v cv
JOIN section sec ON sec.course_id = cv.course_id
JOIN term tm     ON tm.term_id = sec.term_id AND tm.year = 2026 AND tm.season = 'Fall'
WHERE cv.course_id NOT IN (SELECT course_id FROM passed)
  AND NOT EXISTS (                     -- not taking it right now
        SELECT 1 FROM enrollment e2 JOIN section s2 ON s2.section_id = e2.section_id
        WHERE e2.student_id = 3148 AND e2.grade IS NULL AND s2.course_id = cv.course_id)
  AND NOT EXISTS (                     -- no prereq they haven't passed
        SELECT 1
        FROM prerequisite p
        JOIN grade_scale need ON need.grade = p.min_grade
        LEFT JOIN passed ps   ON ps.course_id = p.prereq_id
        WHERE p.course_id = cv.course_id
          AND (ps.course_id IS NULL OR ps.best_rank > need.rank))
  AND (SELECT count(*) FROM enrollment e WHERE e.section_id = sec.section_id) < sec.capacity
GROUP BY cv.code, cv.title, cv.credits, cv.details->>'format', cv.number
ORDER BY cv.number DESC, cv.code
LIMIT 25;
