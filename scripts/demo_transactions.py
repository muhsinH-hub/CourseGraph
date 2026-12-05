# tests the registration triggers with commit and rollback
# run with: python run.py transactions
#
# tries 3 things for student 3148:
#   1. a normal registration, should commit
#   2. two classes in one transaction where the 2nd is missing prereqs, should roll back both
#   3. a full section, should get rejected by the capacity trigger
# then deletes the row from step 1 so the data goes back to how it was
import os

import psycopg

DB = os.environ.get("CG_DSN", "host=localhost port=5432 user=postgres dbname=coursegraph")
STUDENT = 3148
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "transactions.txt")

lines = []


def log(msg=""):
    print(msg)
    lines.append(msg)


# finds Fall 2026 sections with seats left for courses the student hasn't taken.
# met=True gives ones they have the prereqs for, met=False gives ones they don't
FIND_SECTION = """
WITH passed AS (
  SELECT s.course_id, min(g.rank) AS best_rank
  FROM enrollment e JOIN section s ON s.section_id = e.section_id
  JOIN grade_scale g ON g.grade = e.grade
  WHERE e.student_id = %(sid)s AND g.is_passing
  GROUP BY s.course_id
), open_sections AS (
  SELECT sec.section_id, sec.course_id, cv.code
  FROM section sec
  JOIN term tm ON tm.term_id = sec.term_id AND tm.year = 2026 AND tm.season = 'Fall'
  JOIN course_v cv ON cv.course_id = sec.course_id
  WHERE (SELECT count(*) FROM enrollment e WHERE e.section_id = sec.section_id) < sec.capacity
    AND NOT EXISTS (SELECT 1 FROM enrollment e JOIN section s2 ON s2.section_id = e.section_id
                    WHERE e.student_id = %(sid)s AND s2.course_id = sec.course_id)
    AND EXISTS (SELECT 1 FROM prerequisite p WHERE p.course_id = sec.course_id)
)
SELECT DISTINCT ON (o.code) o.section_id, o.code
FROM open_sections o
WHERE %(met)s = NOT EXISTS (
        SELECT 1 FROM prerequisite p
        JOIN grade_scale need ON need.grade = p.min_grade
        LEFT JOIN passed ps ON ps.course_id = p.prereq_id
        WHERE p.course_id = o.course_id
          AND (ps.course_id IS NULL OR ps.best_rank > need.rank))
ORDER BY o.code, o.section_id
LIMIT 2
"""

FIND_FULL = """
SELECT sec.section_id, cv.code, sec.capacity
FROM section sec JOIN course_v cv ON cv.course_id = sec.course_id
JOIN term tm ON tm.term_id = sec.term_id AND tm.year = 2026 AND tm.season = 'Fall'
WHERE (SELECT count(*) FROM enrollment e WHERE e.section_id = sec.section_id) >= sec.capacity
  AND NOT EXISTS (SELECT 1 FROM enrollment e WHERE e.student_id = %(sid)s AND e.section_id = sec.section_id)
ORDER BY sec.section_id
LIMIT 1
"""

COUNT_MINE = "SELECT count(*) FROM enrollment WHERE student_id = %s AND grade IS NULL"
INSERT = "INSERT INTO enrollment (student_id, section_id, grade) VALUES (%s, %s, NULL)"


def main():
    with psycopg.connect(DB) as conn:
        cur = conn.cursor()
        ok, ok2 = cur.execute(FIND_SECTION, {"sid": STUDENT, "met": True}).fetchall()
        bad = cur.execute(FIND_SECTION, {"sid": STUDENT, "met": False}).fetchone()
        full = cur.execute(FIND_FULL, {"sid": STUDENT}).fetchone()
        before = cur.execute(COUNT_MINE, (STUDENT,)).fetchone()[0]
        conn.commit()

        log(f"student {STUDENT} has {before} in-progress registrations to start with\n")

        # 1. normal registration
        log(f"1) register for section {ok[0]} ({ok[1]}), prereqs are met")
        try:
            with conn.transaction():
                conn.execute(INSERT, (STUDENT, ok[0]))
            log("   -> COMMIT")
        except psycopg.Error as e:
            log(f"   -> ROLLBACK: {e.diag.message_primary}")
        log(f"   in-progress registrations now: {cur.execute(COUNT_MINE, (STUDENT,)).fetchone()[0]}\n")

        # 2. two registrations in one transaction, the second one fails
        log(f"2) one transaction: section {ok2[0]} ({ok2[1]}, prereqs met) and")
        log(f"   section {bad[0]} ({bad[1]}, missing prereqs)")
        try:
            with conn.transaction():
                conn.execute(INSERT, (STUDENT, ok2[0]))
                log(f"   inserted section {ok2[0]}")
                conn.execute(INSERT, (STUDENT, bad[0]))
                log(f"   inserted section {bad[0]}")
            log("   -> COMMIT")
        except psycopg.Error as e:
            log(f"   trigger error: {e.diag.message_primary}")
            log("   -> ROLLBACK (the whole transaction is undone)")
        n = cur.execute(COUNT_MINE, (STUDENT,)).fetchone()[0]
        kept = cur.execute("SELECT count(*) FROM enrollment WHERE student_id = %s AND section_id = %s",
                           (STUDENT, ok2[0])).fetchone()[0]
        conn.commit()
        log(f"   in-progress registrations now: {n} (section {ok2[0]} saved: {bool(kept)})\n")

        # 3. full section
        if full:
            log(f"3) register for section {full[0]} ({full[1]}), which has all {full[2]} seats taken")
            try:
                with conn.transaction():
                    conn.execute(INSERT, (STUDENT, full[0]))
                log("   -> COMMIT")
            except psycopg.Error as e:
                log(f"   trigger error: {e.diag.message_primary}")
                log("   -> ROLLBACK")
        else:
            log("3) no full Fall 2026 section found, skipped")
        log()

        # put the data back the way it was
        with conn.transaction():
            conn.execute("DELETE FROM enrollment WHERE student_id = %s AND section_id = %s", (STUDENT, ok[0]))
        after = cur.execute(COUNT_MINE, (STUDENT,)).fetchone()[0]
        log(f"cleanup: removed the step 1 registration, back to {after} (started with {before})")

    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("saved", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
