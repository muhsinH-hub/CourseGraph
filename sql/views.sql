SET search_path = cg;

-- course with a readable code like 'CSDS 341'
CREATE OR REPLACE VIEW course_v AS
SELECT c.*, d.code || ' ' || c.number AS code
FROM course c JOIN department d USING (dept_id);

-- enrollments that have a grade, with grade points (W has no points so it's left out of GPA)
CREATE OR REPLACE VIEW graded_enrollment AS
SELECT e.student_id, e.section_id, s.course_id, s.term_id, s.instructor_id,
       e.grade, g.points, g.is_passing, c.credits
FROM enrollment e
JOIN section s     ON s.section_id = e.section_id
JOIN course c      ON c.course_id  = s.course_id
JOIN grade_scale g ON g.grade      = e.grade;

-- grade stats per course. this reads every enrollment so an index doesn't help,
-- instead it's saved as a materialized view and refreshed once grades are posted
DROP MATERIALIZED VIEW IF EXISTS course_stats;
CREATE MATERIALIZED VIEW course_stats AS
SELECT ge.course_id,
       count(*) AS graded,
       round(avg(ge.points), 2) AS avg_gpa,
       round(100.0 * avg((ge.grade IN ('D','F','W'))::int), 1) AS dfw_pct
FROM graded_enrollment ge
GROUP BY ge.course_id;

-- needed for REFRESH MATERIALIZED VIEW CONCURRENTLY
CREATE UNIQUE INDEX ON course_stats (course_id);
