# CourseGraph

My CSDS 341 final project (Fall 2026, group 21). It's a PostgreSQL database for planning what
classes to take. It has courses, prerequisites, sections, students, grades and course reviews,
and a small Flask website to look at it.

Basically I wanted to be able to answer stuff like "what can I take next semester?", "what do I
need before I can take this class?" and "which classes do people do worst in?"

## How to run it

You need PostgreSQL (I used 18) and Python 3.

First time setup, in PowerShell from this folder:

```
.\scripts\save_pgpass.ps1
python -m pip install "psycopg[binary]" flask
python run.py all
python app\app.py
```

`save_pgpass.ps1` asks for your postgres password and saves it in pgpass.conf so the scripts can
log in without asking every time. `run.py all` makes the database, generates the data, loads it,
makes the views and triggers, and runs the index benchmark. The benchmark takes around 20 minutes
because two of the queries are really slow without indexes (that's kind of the point, see below).

After that you can just double click `start_demo.bat`. It starts the app and opens
http://127.0.0.1:5000. Postgres runs as a Windows service so you don't have to open it. Close the
black window to stop the app.

You can also run each step on its own:

```
python run.py init           # create the database and tables
python run.py generate       # make the csv files
python run.py load           # load them
python run.py views          # views + materialized view
python run.py triggers       # registration triggers
python run.py indexes on     # (or off)
python run.py workload       # run all the queries
python run.py bench          # index on/off experiment
python run.py transactions   # commit/rollback demo
```

The report is in `report/`. I wrote it as html and printed it to PDF from Chrome.

## Data

I couldn't find real student data (it's private because of FERPA) so `scripts/generate_data.py`
makes it. It uses a fixed seed (341) so you get the same data every time. The csv files aren't in
the repo because they're about 40 MB, just run `python run.py generate`.

| table | rows |
|---|---:|
| enrollment | 807,321 |
| course_review | 123,816 |
| student | 50,000 |
| section | 41,589 |
| prerequisite | 583 |
| course | 372 |
| instructor | 138 |
| term | 9 (Fall 2022 to Fall 2026, Fall 2026 is the current term) |

I tried to make the data make sense instead of being totally random. Prereqs only point to lower
numbered courses so there can't be cycles, students only take a class after they pass the prereqs,
sections don't go over capacity, and grades depend on the student and how hard the class is.

The first time I loaded it, the enrollment primary key rejected the data because my generator was
sometimes putting a student in the same class twice in one term. So the constraints actually caught
a bug, which was nice.

## Tables

```mermaid
erDiagram
    DEPARTMENT ||--o{ COURSE : offers
    DEPARTMENT ||--o{ INSTRUCTOR : has
    DEPARTMENT |o--o{ STUDENT : "major"
    COURSE ||--o{ PREREQUISITE : "requires"
    COURSE ||--o{ PREREQUISITE : "is required by"
    GRADE_SCALE ||--o{ PREREQUISITE : "min grade"
    COURSE ||--o{ SECTION : "offered as"
    TERM ||--o{ SECTION : "in"
    INSTRUCTOR ||--o{ SECTION : teaches
    STUDENT ||--o{ ENROLLMENT : takes
    SECTION ||--o{ ENROLLMENT : has
    GRADE_SCALE |o--o{ ENROLLMENT : grade
    ENROLLMENT ||--o| COURSE_REVIEW : "can write"
```

Some things I decided:

- Prerequisites get their own table and each row is one edge (course_id needs prereq_id). That
  makes the catalog a graph, and I can follow it with recursive queries. There's a CHECK so a course
  can't be its own prereq.
- Course and section are separate tables. Course is the catalog stuff (title, credits) and section
  is one offering of it in one term. Otherwise the title would get repeated every semester.
- Reviews have a foreign key to enrollment (student_id, section_id), so you can only review a class
  you were actually in.
- grade_scale is a small lookup table with points and an order for each letter grade. That way GPA
  and "need a C or better" are just joins.
- Stuff that's different for every course (format, workload, tags, lab info) is in a JSONB column.
  Normal things like title and credits are regular columns.
- body_tsv is a generated column so the full text search stays up to date by itself.

## Queries

They're in `sql/workload/`. `python run.py workload` runs all of them.

| # | what it does | SQL stuff used |
|---|---|---|
| Q1 | transcript with term GPA and overall GPA | joins, window functions |
| Q2 | all the prereqs of a course, including indirect ones | recursive CTE |
| Q3 | courses a student can sign up for next term | NOT EXISTS, subqueries |
| Q4 | courses with the most D/F/W grades | GROUP BY, HAVING |
| Q4b | same as Q4 but from the materialized view | materialized view |
| Q5 | easiest graders in each department | GROUP BY, RANK() |
| Q6 | class lists for one course | joins |
| Q7 | reviews that mention heavy workload | full text search, JSONB |
| Q8 | machine learning courses under 14 hrs/week | JSONB |
| Q9 | courses that the most other courses depend on | recursive CTE |
| Q10 | how full each department's sections are | LATERAL, FILTER |

## Index experiment

`python run.py bench` runs every query with only the primary key indexes, then again after adding
the ones in `sql/indexes.sql`, using EXPLAIN ANALYZE. Results go in `results/bench.md` and the query
plans go in `results/plans/`.

What I found:

- Q3 and Q10 took 555 s and 599 s (almost 10 minutes each) without indexes, and 14 ms and 19 ms
  with them. Both count how many students are in each section. Without an index on
  `enrollment(section_id)` Postgres scanned all 807K enrollments again for every section. I didn't
  know Postgres doesn't make indexes for foreign keys automatically, and that one index was the whole
  difference.
- The GIN indexes made the text search (Q7) about 4x faster and the JSONB search (Q8) about 2.6x.
- Q4 and Q5 didn't get faster since they read every row anyway. For Q4 I made a materialized view
  instead, which takes it from 264 ms to 0.3 ms.

Indexes also make inserts slower. `sql/write_cost.sql` tests that, and inserting all the
enrollments took about twice as long with the section index (6 s vs 12 s, in
`results/write_cost.md`).

## Triggers and transactions

`sql/triggers.sql` has two triggers that run before a new enrollment is inserted:

- `enrollment_capacity` stops you if the section is full. It locks the section row first
  (`FOR UPDATE`) so two people can't both grab the last seat at the same time.
- `enrollment_prereqs` stops you if you haven't passed all the prereqs with the minimum grade.

They're turned off while loading the data, since the generator already follows the same rules and
checking 807K rows one at a time would take forever.

`python run.py transactions` runs `scripts/demo_transactions.py`, which tries three registrations:
one normal one (commits), registering for two classes at once where the second is missing prereqs
(the whole thing rolls back, so the first class isn't saved either), and a full section (rejected).
It deletes its test row at the end so the data doesn't change.

## Web app

`app/app.py`, templates are in `app/templates/`. Every page has a box at the bottom showing the
SQL it ran and how long it took.

- `/` table sizes, bottleneck courses, weed-out courses
- `/student/3148` transcript, GPA and what they can take next
- `/course/31` course info, full prereq tree, reviews
- `/search?q=heavy+workload` review search
- `/courses` course finder (department, tag or keyword, format, hours)

## Limitations

- The data is generated, so it's a lot cleaner than real registrar data would be.
- Reviews are put together from template sentences so the search results get repetitive.
- `course_stats` has to be refreshed by hand after grades come out.
- Prereqs are all AND. Real catalogs have things like "MATH 121 or MATH 125", which would need
  another table.
