-- Q2 all prereqs (direct and indirect) of a 500 level CSDS course
WITH RECURSIVE target AS (
  SELECT course_id FROM course_v WHERE code LIKE 'CSDS %' ORDER BY number DESC LIMIT 1
), chain(prereq_id, depth, path) AS (
  SELECT p.prereq_id, 1, ARRAY[p.course_id, p.prereq_id]
  FROM prerequisite p JOIN target t ON p.course_id = t.course_id
  UNION ALL
  SELECT p.prereq_id, c.depth + 1, c.path || p.prereq_id
  FROM prerequisite p JOIN chain c ON p.course_id = c.prereq_id
  WHERE NOT p.prereq_id = ANY (c.path)          -- stop if we loop
), shortest AS (
  SELECT DISTINCT ON (prereq_id) prereq_id, depth, path
  FROM chain ORDER BY prereq_id, depth
)
SELECT s.depth, cv.code, cv.title,
       (SELECT string_agg(x.code, ' -> ' ORDER BY u.ord)
        FROM unnest(s.path) WITH ORDINALITY AS u(id, ord)
        JOIN course_v x ON x.course_id = u.id) AS path_from_target
FROM shortest s JOIN course_v cv ON cv.course_id = s.prereq_id
ORDER BY s.depth, cv.code;
