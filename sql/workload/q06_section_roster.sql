-- Q6 class lists for every Fall 2026 section of an intro course
SELECT sec.section_no, i.full_name AS instructor, st.student_id, st.full_name, d.code AS major
FROM section sec
JOIN term tm        ON tm.term_id = sec.term_id AND tm.year = 2026 AND tm.season = 'Fall'
JOIN instructor i   ON i.instructor_id = sec.instructor_id
JOIN enrollment e   ON e.section_id = sec.section_id
JOIN student st     ON st.student_id = e.student_id
LEFT JOIN department d ON d.dept_id = st.major_id
WHERE sec.course_id = (SELECT course_id FROM course_v WHERE code LIKE 'CSDS 1%' ORDER BY number LIMIT 1)
ORDER BY sec.section_no, st.full_name;
