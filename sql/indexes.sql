-- extra indexes for the workload queries
-- postgres only makes indexes for primary keys and unique constraints,
-- foreign key columns don't get one automatically
SET search_path = cg;

-- q03, q06, q10 look up enrollments by section. the PK is (student_id, section_id)
-- so it can't be used for that. INCLUDE grade so it can do index-only scans
CREATE INDEX IF NOT EXISTS ix_enrollment_section ON enrollment (section_id) INCLUDE (grade);

-- sections of a course in a term (q03, q06)
CREATE INDEX IF NOT EXISTS ix_section_course_term ON section (course_id, term_id);

-- all sections in a term (q10)
CREATE INDEX IF NOT EXISTS ix_section_term ON section (term_id);

-- sections by instructor
CREATE INDEX IF NOT EXISTS ix_section_instructor ON section (instructor_id);

-- going backwards in the prereq graph, what needs this course (q09)
CREATE INDEX IF NOT EXISTS ix_prereq_prereq ON prerequisite (prereq_id);

-- full text search on reviews (q07)
CREATE INDEX IF NOT EXISTS ix_review_tsv ON course_review USING GIN (body_tsv);

-- reviews for a section
CREATE INDEX IF NOT EXISTS ix_review_section ON course_review (section_id);

-- jsonb @> searches (q07, q08)
CREATE INDEX IF NOT EXISTS ix_review_meta ON course_review USING GIN (meta jsonb_path_ops);
CREATE INDEX IF NOT EXISTS ix_course_details ON course USING GIN (details jsonb_path_ops);
