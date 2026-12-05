# CourseGraph setup script
#
#   python run.py all            create db, generate + load data, views, then benchmark
#   python run.py init           create the database and tables
#   python run.py generate [N]   make the csv files (N students, default 50000)
#   python run.py load           load the csv files
#   python run.py views          create the views + materialized view
#   python run.py triggers       create the registration triggers
#   python run.py transactions   commit/rollback demo using the triggers
#   python run.py indexes on|off add or drop the extra indexes
#   python run.py workload       run all the queries in sql/workload
#   python run.py bench          index on/off experiment
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
import pg  # noqa: E402

# in foreign key order so parents get loaded first
TABLES = [
    ("grade_scale", "grade, points, is_passing, rank"),
    ("department", "dept_id, code, name"),
    ("instructor", "instructor_id, dept_id, full_name, email"),
    ("course", "course_id, dept_id, number, title, credits, description, details"),
    ("prerequisite", "course_id, prereq_id, min_grade"),
    ("term", "term_id, year, season, start_date, end_date"),
    ("section", "section_id, course_id, term_id, section_no, instructor_id, capacity"),
    ("student", "student_id, full_name, email, major_id, entry_year"),
    ("enrollment", "student_id, section_id, grade"),
    ("course_review", "review_id, student_id, section_id, rating, body, meta"),
]

# tables with SERIAL ids, the sequence has to be moved past the ids we loaded
SERIAL_COLS = [("department", "dept_id"), ("instructor", "instructor_id"), ("course", "course_id"),
               ("term", "term_id"), ("section", "section_id"), ("student", "student_id"),
               ("course_review", "review_id")]


def init():
    print("creating database", pg.DB)
    exists = pg.run(f"SELECT 1 FROM pg_database WHERE datname = '{pg.DB}'", db="postgres", tuples=True)
    if not exists.strip():
        pg.run(f'CREATE DATABASE "{pg.DB}"', db="postgres")
    pg.run(file=pg.path("sql", "schema.sql"))
    pg.run(f'ALTER DATABASE "{pg.DB}" SET search_path = cg, public', db="postgres")
    print("tables created")


def generate(n="50000"):
    print("generating data for", n, "students")
    subprocess.run([sys.executable, pg.path("scripts", "generate_data.py"), "--students", str(n)], check=True)


def load():
    print("loading csv files")
    lines = ["SET search_path = cg;", "BEGIN;"]
    lines.append("TRUNCATE " + ", ".join(t for t, _ in reversed(TABLES)) + ";")
    # the registration triggers would check all 807K old rows one by one, and the
    # generator already follows the same rules, so they're off during the bulk load
    lines.append("ALTER TABLE enrollment DISABLE TRIGGER USER;")
    for table, cols in TABLES:
        csv_path = pg.path("data", table + ".csv").replace("\\", "/")
        lines.append(f"\\copy {table} ({cols}) FROM '{csv_path}' WITH (FORMAT csv, NULL '')")
    for table, col in SERIAL_COLS:
        lines.append(f"SELECT setval(pg_get_serial_sequence('{table}', '{col}'), (SELECT max({col}) FROM {table}));")
    lines.append("ALTER TABLE enrollment ENABLE TRIGGER USER;")
    lines.append("COMMIT;")

    start = time.time()
    pg.run("\n".join(lines))
    pg.run("VACUUM ANALYZE;")
    print(f"loaded in {time.time() - start:.0f}s")
    print(pg.run("SELECT relname AS table, n_live_tup AS rows FROM pg_stat_user_tables "
                 "WHERE schemaname = 'cg' ORDER BY n_live_tup DESC"))


def indexes(on_or_off):
    pg.run(file=pg.path("sql", "indexes.sql" if on_or_off == "on" else "drop_indexes.sql"))
    pg.run("ANALYZE;")
    print("indexes", on_or_off)


def views():
    pg.run(file=pg.path("sql", "views.sql"))
    print("views created")


def triggers():
    pg.run(file=pg.path("sql", "triggers.sql"))
    print("triggers created")


def workload():
    folder = pg.path("sql", "workload")
    for name in sorted(os.listdir(folder)):
        print("\n==", name)
        print(pg.run(file=os.path.join(folder, name)))


def main():
    args = sys.argv[1:]
    cmd = args[0] if args else ""

    if cmd == "init":
        init()
    elif cmd == "generate":
        generate(*args[1:2])
    elif cmd == "load":
        load()
    elif cmd == "views":
        views()
    elif cmd == "indexes":
        indexes(args[1])
    elif cmd == "triggers":
        triggers()
    elif cmd == "transactions":
        import demo_transactions
        demo_transactions.main()
    elif cmd == "workload":
        workload()
    elif cmd == "bench":
        import bench
        bench.main()
    elif cmd == "all":
        init()
        if not os.path.exists(pg.path("data", "enrollment.csv")):
            generate(*args[1:2])
        load()
        views()
        triggers()
        import bench
        bench.main()   # indexes are left on at the end
    else:
        print(open(__file__).read().split("import os")[0])


if __name__ == "__main__":
    main()
