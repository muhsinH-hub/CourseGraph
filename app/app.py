# CourseGraph web app (Flask)
# run:  python app/app.py   then go to http://127.0.0.1:5000
import json
import os
import time

import psycopg
from flask import Flask, redirect, render_template, request
from psycopg.rows import dict_row

app = Flask(__name__)

DB = os.environ.get("CG_DSN", "host=localhost port=5432 user=postgres dbname=coursegraph")
DEMO_STUDENT = 3148


def run_query(sql, params=None, log=None, label=""):
    # runs a query and saves the sql + time so the page can show it at the bottom
    with psycopg.connect(DB, row_factory=dict_row) as conn:
        conn.execute("SET search_path = cg")
        start = time.perf_counter()
        rows = conn.execute(sql, params).fetchall()
        ms = (time.perf_counter() - start) * 1000
    if log is not None:
        log.append({"label": label, "sql": " ".join(sql.split()), "ms": ms, "n": len(rows)})
    return rows


def show(template, log, **data):
    return render_template(template, log=log, demo_student=DEMO_STUDENT, **data)


@app.route("/")
def home():
    log = []
    counts = run_query("""
        SELECT (SELECT count(*) FROM student) AS students,
               (SELECT count(*) FROM course) AS courses,
               (SELECT count(*) FROM enrollment) AS enrollments,
               (SELECT count(*) FROM course_review) AS reviews
    """, log=log, label="Table sizes")[0]

    # recursive query: for each course, every course that depends on it
    bottle = run_query("""
        WITH RECURSIVE reach(root, course_id) AS (
            SELECT prereq_id, course_id FROM prerequisite
            UNION
            SELECT r.root, p.course_id
            FROM reach r JOIN prerequisite p ON p.prereq_id = r.course_id
        )
        SELECT cv.course_id, cv.code, cv.title, count(*) AS unlocked
        FROM reach r JOIN course_v cv ON cv.course_id = r.root
        GROUP BY cv.course_id, cv.code, cv.title
        ORDER BY unlocked DESC
        LIMIT 8
    """, log=log, label="Bottleneck courses (recursive CTE)")

    dfw = run_query("""
        SELECT cv.course_id, cv.code, cv.title, cs.graded, cs.avg_gpa, cs.dfw_pct
        FROM course_stats cs JOIN course_v cv USING (course_id)
        WHERE cs.graded >= 200
        ORDER BY cs.dfw_pct DESC
        LIMIT 8
    """, log=log, label="Weed-out courses (materialized view)")

    return show("home.html", log, k=counts, bottle=bottle, dfw=dfw)


@app.route("/student")
def student_search():
    sid = request.args.get("id", "").strip()
    if not sid.isdigit():
        sid = DEMO_STUDENT
    return redirect(f"/student/{sid}")


@app.route("/student/<int:sid>")
def student(sid):
    log = []
    found = run_query("""
        SELECT s.*, d.code AS major
        FROM student s LEFT JOIN department d ON d.dept_id = s.major_id
        WHERE s.student_id = %(sid)s
    """, {"sid": sid}, log, "Student info")
    if not found:
        return show("student.html", log, s=None, sid=sid)

    # cumulative gpa = running sum of (points * credits) / running sum of credits
    transcript = run_query("""
        SELECT t.year, t.season::text AS season, cv.course_id, cv.code, cv.title, cv.credits,
               coalesce(e.grade, 'IP') AS grade,
               round(sum(g.points * cv.credits) OVER w
                     / nullif(sum(cv.credits) FILTER (WHERE g.points IS NOT NULL) OVER w, 0), 2) AS cum_gpa
        FROM enrollment e
        JOIN section s ON s.section_id = e.section_id
        JOIN term t ON t.term_id = s.term_id
        JOIN course_v cv ON cv.course_id = s.course_id
        LEFT JOIN grade_scale g ON g.grade = e.grade
        WHERE e.student_id = %(sid)s
        WINDOW w AS (ORDER BY t.term_id)
        ORDER BY t.term_id, cv.code
    """, {"sid": sid}, log, "Transcript with cumulative GPA (window function)")

    # courses they can take: not passed yet, not taking it now, a section has seats,
    # and there is no prerequisite they haven't passed with the minimum grade
    eligible = run_query("""
        WITH passed AS (
            SELECT s.course_id, min(g.rank) AS best_rank
            FROM enrollment e
            JOIN section s ON s.section_id = e.section_id
            JOIN grade_scale g ON g.grade = e.grade
            WHERE e.student_id = %(sid)s AND g.is_passing
            GROUP BY s.course_id
        )
        SELECT cv.course_id, cv.code, cv.title, cv.credits, cv.details->>'format' AS format,
               (SELECT count(*) FROM prerequisite p WHERE p.course_id = cv.course_id) AS n_prereqs
        FROM course_v cv
        WHERE cv.course_id NOT IN (SELECT course_id FROM passed)
          AND NOT EXISTS (SELECT 1 FROM enrollment e2 JOIN section s2 ON s2.section_id = e2.section_id
                          WHERE e2.student_id = %(sid)s AND e2.grade IS NULL AND s2.course_id = cv.course_id)
          AND EXISTS (SELECT 1 FROM section sec JOIN term t ON t.term_id = sec.term_id
                      WHERE sec.course_id = cv.course_id AND t.year = 2026 AND t.season = 'Fall'
                        AND (SELECT count(*) FROM enrollment e WHERE e.section_id = sec.section_id) < sec.capacity)
          AND NOT EXISTS (SELECT 1 FROM prerequisite p
                          JOIN grade_scale need ON need.grade = p.min_grade
                          LEFT JOIN passed ps ON ps.course_id = p.prereq_id
                          WHERE p.course_id = cv.course_id
                            AND (ps.course_id IS NULL OR ps.best_rank > need.rank))
        ORDER BY n_prereqs DESC, cv.number DESC
        LIMIT 15
    """, {"sid": sid}, log, "Courses they can take next (NOT EXISTS)")

    gpa = "-"
    for row in transcript:
        if row["cum_gpa"] is not None:
            gpa = row["cum_gpa"]

    return show("student.html", log, s=found[0], sid=sid, transcript=transcript, eligible=eligible, gpa=gpa)


@app.route("/course/<int:cid>")
def course(cid):
    log = []
    found = run_query("SELECT * FROM course_v WHERE course_id = %(c)s", {"c": cid}, log, "Course + JSONB details")
    if not found:
        return show("course.html", log, c=None)

    # walk down the prereq graph, path array stops cycles
    chain = run_query("""
        WITH RECURSIVE chain(prereq_id, depth, path) AS (
            SELECT prereq_id, 1, ARRAY[course_id, prereq_id]
            FROM prerequisite WHERE course_id = %(c)s
            UNION ALL
            SELECT p.prereq_id, ch.depth + 1, ch.path || p.prereq_id
            FROM prerequisite p JOIN chain ch ON p.course_id = ch.prereq_id
            WHERE NOT p.prereq_id = ANY (ch.path)
        )
        SELECT DISTINCT ON (cv.course_id) cv.course_id, cv.code, cv.title, ch.depth
        FROM chain ch JOIN course_v cv ON cv.course_id = ch.prereq_id
        ORDER BY cv.course_id, ch.depth
    """, {"c": cid}, log, "Prerequisite chain (recursive CTE)")
    chain.sort(key=lambda r: (r["depth"], r["code"]))

    unlocks = run_query("""
        SELECT cv.course_id, cv.code, cv.title, p.min_grade
        FROM prerequisite p JOIN course_v cv ON cv.course_id = p.course_id
        WHERE p.prereq_id = %(c)s
        ORDER BY cv.code
    """, {"c": cid}, log, "Courses this one unlocks")

    stats = run_query("SELECT * FROM course_stats WHERE course_id = %(c)s", {"c": cid}, log, "Grade stats (materialized view)")

    reviews = run_query("""
        SELECT r.rating, r.body, t.season::text || ' ' || t.year AS term
        FROM course_review r
        JOIN section s ON s.section_id = r.section_id
        JOIN term t ON t.term_id = s.term_id
        WHERE s.course_id = %(c)s
        ORDER BY t.term_id DESC, r.review_id
        LIMIT 8
    """, {"c": cid}, log, "Latest reviews")

    return show("course.html", log, c=found[0], chain=chain, unlocks=unlocks,
                stats=stats[0] if stats else None, reviews=reviews)


@app.route("/search")
def search():
    log = []
    text = request.args.get("q", "heavy workload")
    rec = request.args.get("rec", "")

    params = {"q": text}
    extra = ""
    if rec in ("true", "false"):
        extra = "AND r.meta @> %(meta)s::jsonb"
        params["meta"] = json.dumps({"would_recommend": rec == "true"})

    rows = run_query(f"""
        SELECT cv.course_id, cv.code, cv.title, r.rating,
               ts_headline('english', r.body, query, 'StartSel=<mark>,StopSel=</mark>') AS snippet,
               ts_rank(r.body_tsv, query) AS rank
        FROM course_review r
        JOIN section s ON s.section_id = r.section_id
        JOIN course_v cv ON cv.course_id = s.course_id
        CROSS JOIN websearch_to_tsquery('english', %(q)s) query
        WHERE r.body_tsv @@ query {extra}
        ORDER BY rank DESC, r.review_id
        LIMIT 25
    """, params, log, "Full-text search on reviews")

    agg = run_query(f"""
        SELECT cv.course_id, cv.code, cv.title, count(*) AS hits, round(avg(r.rating), 2) AS avg_rating
        FROM course_review r
        JOIN section s ON s.section_id = r.section_id
        JOIN course_v cv ON cv.course_id = s.course_id
        CROSS JOIN websearch_to_tsquery('english', %(q)s) query
        WHERE r.body_tsv @@ query {extra}
        GROUP BY cv.course_id, cv.code, cv.title
        ORDER BY hits DESC
        LIMIT 10
    """, params, log, "Courses with the most matching reviews")

    return show("search.html", log, rows=rows, agg=agg, text=text, rec=rec)


@app.route("/courses")
def courses():
    log = []
    tag = request.args.get("tag", "").strip().lower()
    fmt = request.args.get("format", "")
    dept = request.args.get("dept", "")
    maxh = request.args.get("maxh", "")
    maxh = int(maxh) if maxh.isdigit() else 30

    depts = run_query("SELECT code, name FROM department ORDER BY code", log=log, label="Departments")

    # is it a real tag? then use JSONB containment (uses the GIN index)
    exact = False
    if tag:
        exact = len(run_query("SELECT 1 FROM course WHERE details @> %(f)s::jsonb LIMIT 1",
                              {"f": json.dumps({"tags": [tag]})}, log, "Check if tag exists")) > 0

    filters = {}
    if exact:
        filters["tags"] = [tag]
    if fmt:
        filters["format"] = fmt
    params = {"f": json.dumps(filters), "h": maxh, "d": dept}

    # not a real tag: every word has to show up in the title, a tag, or the department name
    keyword_sql = ""
    if tag and not exact:
        for i, word in enumerate(tag.replace("-", " ").split()[:5]):
            params[f"w{i}"] = "%" + word.rstrip("s") + "%"
            keyword_sql += f"""
              AND (cv.title ILIKE %(w{i})s OR dep.name ILIKE %(w{i})s
                   OR EXISTS (SELECT 1 FROM jsonb_array_elements_text(cv.details->'tags') t
                              WHERE t ILIKE %(w{i})s))"""

    rows = run_query(f"""
        SELECT cv.course_id, cv.code, cv.title, cv.details, cs.avg_gpa, cs.dfw_pct
        FROM course_v cv
        JOIN department dep USING (dept_id)
        LEFT JOIN course_stats cs USING (course_id)
        WHERE cv.details @> %(f)s::jsonb
          AND (cv.details->>'workload_hours')::int <= %(h)s
          AND (%(d)s = '' OR dep.code = %(d)s)
          {keyword_sql}
        ORDER BY cv.code
    """, params, log, "Course search (JSONB)")

    tags = run_query("""
        SELECT t AS tag, count(*) AS n
        FROM course c
        JOIN department dep USING (dept_id)
        CROSS JOIN jsonb_array_elements_text(c.details->'tags') t
        WHERE %(d)s = '' OR dep.code = %(d)s
        GROUP BY t
        ORDER BY n DESC, t
        LIMIT 40
    """, {"d": dept}, log, "Tag list (jsonb_array_elements_text)")

    return show("courses.html", log, rows=rows, tags=tags, tag=tag, fmt=fmt, maxh=maxh,
                dept=dept, depts=depts, exact=exact)


if __name__ == "__main__":
    app.run(port=5000)
