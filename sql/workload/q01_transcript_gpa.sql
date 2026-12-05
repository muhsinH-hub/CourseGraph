-- Q1 transcript for one student with term GPA and cumulative GPA
WITH t AS (
  SELECT tm.term_id, tm.year, tm.season, cv.code, cv.title, cv.credits, e.grade, g.points
  FROM enrollment e
  JOIN section s       ON s.section_id = e.section_id
  JOIN term tm         ON tm.term_id   = s.term_id
  JOIN course_v cv     ON cv.course_id = s.course_id
  LEFT JOIN grade_scale g ON g.grade   = e.grade
  WHERE e.student_id = 3148
)
SELECT year, season, code, title, credits, coalesce(grade, 'IP') AS grade,
       round(sum(points * credits) OVER (PARTITION BY term_id)
             / nullif(sum(credits) FILTER (WHERE points IS NOT NULL) OVER (PARTITION BY term_id), 0), 2) AS term_gpa,
       round(sum(points * credits) OVER (ORDER BY term_id)
             / nullif(sum(credits) FILTER (WHERE points IS NOT NULL) OVER (ORDER BY term_id), 0), 2) AS cumulative_gpa
FROM t
ORDER BY term_id, code;
