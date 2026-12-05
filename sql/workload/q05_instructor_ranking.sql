-- Q5 top 3 easiest graders in each department
SELECT * FROM (
  SELECT d.code AS dept, i.full_name,
         count(*) AS students_graded,
         round(avg(g.points), 2) AS avg_grade_points,
         rank() OVER (PARTITION BY d.code ORDER BY avg(g.points) DESC) AS rnk
  FROM enrollment e
  JOIN section s     ON s.section_id = e.section_id
  JOIN instructor i  ON i.instructor_id = s.instructor_id
  JOIN department d  ON d.dept_id = i.dept_id
  JOIN grade_scale g ON g.grade = e.grade
  WHERE g.points IS NOT NULL
  GROUP BY d.code, i.instructor_id, i.full_name
  HAVING count(*) >= 100
) ranked
WHERE rnk <= 3
ORDER BY dept, rnk;
