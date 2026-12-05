-- write cost of ix_enrollment_section: copy all enrollments into a table with only the PK,
-- then into one that also has the section index. run with psql -f, three runs each
SET search_path = cg;
DROP TABLE IF EXISTS wc_pk, wc_ix;
CREATE TABLE wc_pk (LIKE enrollment); ALTER TABLE wc_pk ADD PRIMARY KEY (student_id, section_id);
CREATE TABLE wc_ix (LIKE enrollment); ALTER TABLE wc_ix ADD PRIMARY KEY (student_id, section_id);
CREATE INDEX ON wc_ix (section_id) INCLUDE (grade);
\timing on
\echo run1 pk
INSERT INTO wc_pk SELECT * FROM enrollment;
\echo run1 ix
INSERT INTO wc_ix SELECT * FROM enrollment;
\timing off
TRUNCATE wc_pk; TRUNCATE wc_ix;
\timing on
\echo run2 pk
INSERT INTO wc_pk SELECT * FROM enrollment;
\echo run2 ix
INSERT INTO wc_ix SELECT * FROM enrollment;
\timing off
TRUNCATE wc_pk; TRUNCATE wc_ix;
\timing on
\echo run3 pk
INSERT INTO wc_pk SELECT * FROM enrollment;
\echo run3 ix
INSERT INTO wc_ix SELECT * FROM enrollment;
\timing off
SELECT pg_size_pretty(pg_relation_size('wc_pk')) heap, pg_size_pretty(pg_indexes_size('wc_pk')) pk_idx, pg_size_pretty(pg_indexes_size('wc_ix')) both_idx;
DROP TABLE wc_pk, wc_ix;
