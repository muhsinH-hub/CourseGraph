-- Q10 how full each department's Fall 2026 sections are
SELECT d.code AS dept,
       count(*) AS sections,
       sum(sec.capacity) AS seats,
       sum(x.enrolled) AS enrolled,
       round(100.0 * sum(x.enrolled) / sum(sec.capacity), 1) AS fill_pct,
       count(*) FILTER (WHERE x.enrolled >= 0.9 * sec.capacity) AS nearly_full_sections
FROM section sec
JOIN term tm      ON tm.term_id = sec.term_id AND tm.year = 2026 AND tm.season = 'Fall'
JOIN course c     ON c.course_id = sec.course_id
JOIN department d ON d.dept_id = c.dept_id
CROSS JOIN LATERAL (SELECT count(*) AS enrolled FROM enrollment e WHERE e.section_id = sec.section_id) x
GROUP BY d.code
ORDER BY fill_pct DESC;
