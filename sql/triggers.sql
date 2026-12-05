-- triggers that check new registrations
-- these only run on new rows after the data is loaded (run.py load turns them off
-- during the bulk load, since the generator already follows these rules)
SET search_path = cg;

-- 1) a section can't go over capacity
-- the section row is locked with FOR UPDATE so two people registering for the last
-- seat at the same time can't both get in (the second one waits, then sees it's full)
CREATE OR REPLACE FUNCTION check_capacity() RETURNS trigger AS $$
DECLARE
    cap   INT;
    taken INT;
BEGIN
    SELECT capacity INTO cap FROM section WHERE section_id = NEW.section_id FOR UPDATE;
    SELECT count(*) INTO taken FROM enrollment WHERE section_id = NEW.section_id;
    IF taken >= cap THEN
        RAISE EXCEPTION 'section % is full (% of % seats taken)', NEW.section_id, taken, cap;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS enrollment_capacity ON enrollment;
CREATE TRIGGER enrollment_capacity
    BEFORE INSERT ON enrollment
    FOR EACH ROW EXECUTE FUNCTION check_capacity();


-- 2) you can only register for a course if you passed its prereqs with the minimum grade
-- only checked for new registrations (grade is null), not for old grades being loaded
CREATE OR REPLACE FUNCTION check_prereqs() RETURNS trigger AS $$
DECLARE
    missing TEXT;
BEGIN
    IF NEW.grade IS NOT NULL THEN
        RETURN NEW;
    END IF;

    SELECT string_agg(cv.code || ' (min ' || p.min_grade || ')', ', ') INTO missing
    FROM section s
    JOIN prerequisite p   ON p.course_id = s.course_id
    JOIN grade_scale need ON need.grade = p.min_grade
    JOIN course_v cv      ON cv.course_id = p.prereq_id
    WHERE s.section_id = NEW.section_id
      AND NOT EXISTS (
            SELECT 1
            FROM enrollment e
            JOIN section s2    ON s2.section_id = e.section_id
            JOIN grade_scale g ON g.grade = e.grade
            WHERE e.student_id = NEW.student_id
              AND s2.course_id = p.prereq_id
              AND g.is_passing
              AND g.rank <= need.rank);

    IF missing IS NOT NULL THEN
        RAISE EXCEPTION 'student % is missing prerequisites: %', NEW.student_id, missing;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS enrollment_prereqs ON enrollment;
CREATE TRIGGER enrollment_prereqs
    BEFORE INSERT ON enrollment
    FOR EACH ROW EXECUTE FUNCTION check_prereqs();
