-- Baseline for experiments: only PK / UNIQUE indexes remain.
SET search_path = cg;
DROP INDEX IF EXISTS ix_enrollment_section, ix_section_course_term, ix_section_term,
    ix_section_instructor, ix_prereq_prereq, ix_review_tsv, ix_review_section,
    ix_review_meta, ix_course_details;
