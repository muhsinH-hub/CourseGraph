# CourseGraph

Final project for CSDS 341 (Fall 2026, group 21).

It's a PostgreSQL database for planning classes. It has courses, prereqs, sections, students,
grades and reviews, plus a small Flask website. The idea is to answer stuff like "what can I take
next semester?" and "what do I need before I can take this class?"

## Setup

You need PostgreSQL and Python 3. In PowerShell from this folder:

```
.\scripts\save_pgpass.ps1
python -m pip install "psycopg[binary]" flask
python run.py all
python app\app.py
```

The first line saves your postgres password so the scripts can log in. `run.py all` creates the
database, makes the data, loads it and runs the index test (this part takes about 20 min since some
queries are really slow without indexes).

Then go to http://127.0.0.1:5000. Next time you can just double click `start_demo.bat`.

If `python` doesn't work on Windows, try `py` instead.

## Data

Real student records are private so I generate fake data with `scripts/generate_data.py` (same
seed every time). It makes 50k students, about 800k enrollments, 372 courses and 124k reviews.
The csv files are too big for the repo so just run `python run.py generate`.

## What's in here

- `sql/schema.sql` - the tables
- `sql/views.sql` - views and the materialized view
- `sql/indexes.sql` - the extra indexes
- `sql/triggers.sql` - triggers that check seats and prereqs when someone registers
- `sql/workload/` - the 10 main queries
- `scripts/` - data generator, benchmark, transaction demo
- `app/` - the Flask website
- `results/` - benchmark results and query plans

## Queries

1. transcript with GPA
2. all prereqs of a course (recursive)
3. courses a student can take next term
4. courses with the most D/F/W grades (4b uses the materialized view)
5. easiest graders in each department
6. class lists for a course
7. search reviews for "heavy workload"
8. find machine learning courses by workload (JSONB)
9. courses that the most other courses depend on
10. how full each department's sections are

## Index results

I ran every query with and without my indexes (`python run.py bench`). The big one was an index
on `enrollment(section_id)`. Without it Q3 and Q10 took almost 10 minutes each, with it they took
under 20 ms. Postgres doesn't index foreign keys on its own, which I didn't know before this.
Full results are in `results/bench.md`.

## Triggers

Registering for a full section or a class you don't have the prereqs for gets blocked by a
trigger. `python run.py transactions` tests this, including registering for two classes at once
where one fails and the whole thing rolls back.

## Limitations

- the data is fake so it's cleaner than real data
- reviews are made from template sentences so they repeat a lot
- prereqs can't do "A or B", only "A and B"
