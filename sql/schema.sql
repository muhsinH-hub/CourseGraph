-- CourseGraph tables (all in the cg schema)
-- the extra (performance) indexes are in indexes.sql so they can be turned
-- on and off for the index experiment

DROP SCHEMA IF EXISTS cg CASCADE;
CREATE SCHEMA cg;
SET search_path = cg;

CREATE TYPE season AS ENUM ('Spring', 'Summer', 'Fall');

-- letter grade -> grade points. rank is used for "minimum grade" checks (1 = best)
CREATE TABLE grade_scale (
    grade        VARCHAR(2) PRIMARY KEY,
    points       NUMERIC(2,1),               -- null for W
    is_passing   BOOLEAN NOT NULL,
    rank         SMALLINT NOT NULL UNIQUE
);

CREATE TABLE department (
    dept_id   SERIAL PRIMARY KEY,
    code      VARCHAR(6)  NOT NULL UNIQUE,
    name      TEXT        NOT NULL UNIQUE
);

CREATE TABLE instructor (
    instructor_id SERIAL PRIMARY KEY,
    dept_id       INT  NOT NULL REFERENCES department(dept_id),
    full_name     TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE CHECK (email LIKE '%@%')
);

CREATE TABLE course (
    course_id   SERIAL PRIMARY KEY,
    dept_id     INT      NOT NULL REFERENCES department(dept_id),
    number      SMALLINT NOT NULL CHECK (number BETWEEN 100 AND 599),
    title       TEXT     NOT NULL,
    credits     SMALLINT NOT NULL CHECK (credits BETWEEN 1 AND 6),
    description TEXT,
    -- stuff that's different for each course (format, workload, tags, lab info...)
    details     JSONB    NOT NULL DEFAULT '{}'::jsonb
                CHECK (jsonb_typeof(details) = 'object'),
    UNIQUE (dept_id, number)
);

-- the prereq graph: each row is an edge, course_id requires prereq_id
CREATE TABLE prerequisite (
    course_id  INT NOT NULL REFERENCES course(course_id) ON DELETE CASCADE,
    prereq_id  INT NOT NULL REFERENCES course(course_id) ON DELETE CASCADE,
    min_grade  VARCHAR(2) NOT NULL DEFAULT 'D' REFERENCES grade_scale(grade),
    PRIMARY KEY (course_id, prereq_id),
    CHECK (course_id <> prereq_id)
);

CREATE TABLE term (
    term_id    SERIAL PRIMARY KEY,
    year       SMALLINT NOT NULL CHECK (year BETWEEN 2000 AND 2100),
    season     season   NOT NULL,
    start_date DATE     NOT NULL,
    end_date   DATE     NOT NULL,
    UNIQUE (year, season),
    CHECK (end_date > start_date)
);

-- one offering of a course in a term
CREATE TABLE section (
    section_id    SERIAL PRIMARY KEY,
    course_id     INT NOT NULL REFERENCES course(course_id),
    term_id       INT NOT NULL REFERENCES term(term_id),
    section_no    SMALLINT NOT NULL CHECK (section_no >= 1),
    instructor_id INT NOT NULL REFERENCES instructor(instructor_id),
    capacity      INT NOT NULL CHECK (capacity > 0),
    UNIQUE (course_id, term_id, section_no)
);

CREATE TABLE student (
    student_id  SERIAL PRIMARY KEY,
    full_name   TEXT NOT NULL,
    email       TEXT NOT NULL UNIQUE CHECK (email LIKE '%@%'),
    major_id    INT  REFERENCES department(dept_id),   -- null = undeclared
    entry_year  SMALLINT NOT NULL CHECK (entry_year BETWEEN 2000 AND 2100)
);

CREATE TABLE enrollment (
    student_id  INT NOT NULL REFERENCES student(student_id),
    section_id  INT NOT NULL REFERENCES section(section_id),
    grade       VARCHAR(2) REFERENCES grade_scale(grade),  -- null = still in progress
    PRIMARY KEY (student_id, section_id)
);

CREATE TABLE course_review (
    review_id   SERIAL PRIMARY KEY,
    student_id  INT NOT NULL,
    section_id  INT NOT NULL,
    rating      SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    body        TEXT NOT NULL,
    meta        JSONB NOT NULL DEFAULT '{}'::jsonb,
    -- you can only review a section you were actually in
    FOREIGN KEY (student_id, section_id) REFERENCES enrollment(student_id, section_id),
    UNIQUE (student_id, section_id),
    -- for full text search, postgres keeps this updated automatically
    body_tsv    TSVECTOR GENERATED ALWAYS AS (to_tsvector('english', body)) STORED
);
