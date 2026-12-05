# generates fake but realistic data for CourseGraph, one csv per table in data/
# uses a fixed random seed so running it again gives the exact same data
#
# rules it follows:
#   - prereqs only point to lower numbered courses (so no cycles)
#   - students only take a course after passing its prereqs
#   - sections never go over capacity
#   - grades depend on the student's ability and the course difficulty
#   - Fall 2026 is the current term so those grades are empty
import argparse
import csv
import json
import os
import random
from datetime import date

GRADES = [  # grade, points, passing, rank
    ("A", 4.0, True, 1), ("A-", 3.7, True, 2), ("B+", 3.3, True, 3),
    ("B", 3.0, True, 4), ("B-", 2.7, True, 5), ("C+", 2.3, True, 6),
    ("C", 2.0, True, 7), ("C-", 1.7, True, 8), ("D", 1.0, True, 9),
    ("F", 0.0, False, 10), ("W", None, False, 11),
]
RANK = {g: r for g, _, _, r in GRADES}

DEPTS = {
    "CSDS": ("Computer and Data Sciences", ["algorithms", "data structures", "databases", "machine learning",
             "operating systems", "computer networks", "compilers", "software engineering", "computer security",
             "distributed systems", "computer graphics", "artificial intelligence", "query optimization",
             "programming languages", "computer architecture", "information retrieval", "deep learning"]),
    "MATH": ("Mathematics", ["calculus", "linear algebra", "differential equations", "real analysis",
             "abstract algebra", "number theory", "topology", "combinatorics", "graph theory",
             "numerical methods", "complex analysis", "optimization", "discrete mathematics"]),
    "STAT": ("Statistics", ["probability", "statistical inference", "regression", "bayesian statistics",
             "experimental design", "time series", "sampling", "statistical computing", "causal inference"]),
    "PHYS": ("Physics", ["mechanics", "electromagnetism", "quantum mechanics", "thermodynamics", "optics",
             "relativity", "statistical mechanics", "particle physics", "astrophysics"]),
    "CHEM": ("Chemistry", ["general chemistry", "organic chemistry", "physical chemistry", "biochemistry",
             "analytical chemistry", "inorganic chemistry", "spectroscopy", "polymer chemistry"]),
    "BIOL": ("Biology", ["cell biology", "genetics", "ecology", "evolution", "molecular biology",
             "neuroscience", "microbiology", "physiology", "bioinformatics", "immunology"]),
    "ECON": ("Economics", ["microeconomics", "macroeconomics", "econometrics", "game theory",
             "behavioral economics", "public finance", "international trade", "labor economics"]),
    "PSYC": ("Psychology", ["cognitive psychology", "developmental psychology", "social psychology",
             "abnormal psychology", "research methods", "perception", "memory", "personality"]),
    "ENGL": ("English", ["poetry", "the novel", "creative writing", "shakespeare", "literary theory",
             "rhetoric", "american literature", "drama"]),
    "HIST": ("History", ["ancient history", "medieval europe", "american history", "modern china",
             "the cold war", "world war ii", "colonialism", "economic history"]),
    "PHIL": ("Philosophy", ["ethics", "logic", "epistemology", "metaphysics", "philosophy of mind",
             "political philosophy", "philosophy of science", "aesthetics"]),
    "ECSE": ("Electrical Engineering", ["circuits", "signals and systems", "digital logic", "embedded systems",
             "control systems", "electronics", "communications", "robotics", "power systems"]),
}
SCIENCE = {"CSDS", "PHYS", "CHEM", "ECSE", "STAT", "ECON"}

FIRST = ["Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Avery", "Quinn", "Jamie", "Drew", "Sam",
         "Priya", "Wei", "Mohammed", "Sofia", "Diego", "Aisha", "Hiro", "Elena", "Kofi", "Lena", "Omar",
         "Mei", "Noah", "Zara", "Ivan", "Nia", "Ravi", "Yuki", "Fatima", "Luca", "Amara", "Chen", "Maya"]
LAST = ["Smith", "Johnson", "Lee", "Garcia", "Patel", "Nguyen", "Kim", "Brown", "Martinez", "Chen", "Wang",
        "Okafor", "Hernandez", "Singh", "Lopez", "Cohen", "Ali", "Rossi", "Novak", "Tanaka", "Haddad",
        "Mensah", "Kowalski", "Silva", "Ivanova", "Dubois", "Murphy", "Khan", "Park", "Ahmed"]

LEVEL_TITLE = {
    1: ["Introduction to {t}", "Foundations of {t}", "{t} I"],
    2: ["{t} II", "Intermediate {t}", "Applied {t}"],
    3: ["Advanced {t}", "Theory of {t}", "{t} in Practice"],
    4: ["Topics in {t}", "Seminar in {t}", "Research in {t}"],
    5: ["Graduate {t}", "Special Topics: {t}"],
}
ACTIVITIES = ["complete weekly problem sets", "build a semester-long project", "read primary research papers",
              "work in small teams", "present their findings", "write several analytical essays",
              "run hands-on lab experiments", "implement core techniques from scratch"]

REVIEW_POS = ["the lectures were clear and engaging", "the professor was really helpful in office hours",
              "great course, i learned a lot", "the projects were fun and practical",
              "well organized with fair exams", "the material on {t} finally clicked for me",
              "highly recommend this class", "the TAs were amazing"]
REVIEW_NEG = ["the workload was very heavy", "exams were brutal and the curve did not help",
              "lectures were disorganized", "grading felt unfair", "too much busywork",
              "the pace was too fast", "i struggled with {t} the whole semester",
              "office hours were always packed"]
REVIEW_NEU = ["expect to spend a lot of time on {t}", "attendance was mandatory",
              "homework every week", "make sure you know the prerequisites well",
              "the textbook was optional", "there was a group project at the end"]

TERMS = [(2022, "Fall"), (2023, "Spring"), (2023, "Fall"), (2024, "Spring"), (2024, "Fall"),
         (2025, "Spring"), (2025, "Fall"), (2026, "Spring"), (2026, "Fall")]
CURRENT_TERM_INDEX = len(TERMS) - 1  # Fall 2026 is in progress


def term_dates(year, season):
    if season == "Fall":
        return date(year, 8, 25), date(year, 12, 15)
    if season == "Spring":
        return date(year, 1, 12), date(year, 5, 8)
    return date(year, 5, 20), date(year, 8, 10)


def grade_for(ability, difficulty, rng):
    if rng.random() < 0.03:
        return "W"
    score = ability - 0.3 * (difficulty - 2) + rng.gauss(0, 0.6)
    cuts = [(3.85, "A"), (3.55, "A-"), (3.2, "B+"), (2.9, "B"), (2.6, "B-"), (2.25, "C+"),
            (1.95, "C"), (1.6, "C-"), (1.0, "D")]
    for cut, g in cuts:
        if score >= cut:
            return g
    return "F"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--students", type=int, default=50000)
    ap.add_argument("--seed", type=int, default=341)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "data"))
    args = ap.parse_args()
    rng = random.Random(args.seed)
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)

    def writer(name):
        f = open(os.path.join(out, name + ".csv"), "w", newline="", encoding="utf-8")
        return f, csv.writer(f)

    # grade_scale
    f, w = writer("grade_scale")
    for g, p, ok, r in GRADES:
        w.writerow([g, "" if p is None else p, ok, r])
    f.close()

    # departments
    dept_codes = list(DEPTS)
    dept_id = {c: i + 1 for i, c in enumerate(dept_codes)}
    f, w = writer("department")
    for c in dept_codes:
        w.writerow([dept_id[c], c, DEPTS[c][0]])
    f.close()

    # instructors
    f, w = writer("instructor")
    instructors_by_dept = {c: [] for c in dept_codes}
    iid = 0
    for c in dept_codes:
        for _ in range(rng.randint(8, 14)):
            iid += 1
            fn, ln = rng.choice(FIRST), rng.choice(LAST)
            w.writerow([iid, dept_id[c], f"Dr. {fn} {ln}", f"{fn.lower()}.{ln.lower()}{iid}@univ.edu"])
            instructors_by_dept[c].append(iid)
    f.close()

    # courses + prerequisites (DAG)
    courses = []  # dicts
    f, w = writer("course")
    fp, wp = writer("prerequisite")
    cid = 0
    by_dept = {c: [] for c in dept_codes}
    for c in dept_codes:
        topics = DEPTS[c][1]
        numbers = set()
        for level, count in [(1, 7), (2, 8), (3, 8), (4, 5), (5, 3)]:
            while len([n for n in numbers if n // 100 == level]) < count:
                numbers.add(level * 100 + rng.randint(1, 99))
        for num in sorted(numbers):
            cid += 1
            level = num // 100
            t = rng.choice(topics)
            title = rng.choice(LEVEL_TITLE[level]).format(t=t.title())
            others = rng.sample(topics, 2)
            desc = (f"This course covers {t}, with connections to {others[0]} and {others[1]}. "
                    "Students will {} and {}.".format(*rng.sample(ACTIVITIES, 2)))
            difficulty = min(5, max(1, level + rng.choice([-1, 0, 0, 1])))
            details = {
                "format": rng.choices(["in-person", "hybrid", "online"], [0.7, 0.2, 0.1])[0],
                "workload_hours": rng.randint(4, 8) + 2 * level,
                "difficulty": difficulty,
                "tags": sorted(set([t.replace(" ", "-")] + rng.sample([x.replace(" ", "-") for x in topics], 2))),
                "assessment": {"exams": rng.randint(0, 3), "projects": rng.randint(0, 3),
                               "homework": rng.random() < 0.8},
                "gen_ed": level == 1 and rng.random() < 0.5,
            }
            if c in {"PHYS", "CHEM", "BIOL"} and rng.random() < 0.5:
                details["lab"] = {"hours_per_week": rng.choice([2, 3, 4]), "fee_usd": rng.choice([50, 75, 120])}
            if level >= 4:
                details["writing_intensive"] = rng.random() < 0.4
            credits = 4 if details.get("lab") else rng.choice([3, 3, 3, 4, 1 if level == 4 else 3])
            w.writerow([cid, dept_id[c], num, title, credits, desc, json.dumps(details)])
            course = {"id": cid, "dept": c, "num": num, "level": level, "difficulty": difficulty, "prereqs": {}}
            # prerequisites: 0-3 lower-level courses in same dept (+ maybe MATH for sciences)
            if level >= 2:
                lower = [x for x in by_dept[c] if x["num"] < num and x["level"] >= level - 2]
                k = min(len(lower), rng.choice([1, 1, 2, 2, 3]))
                for p in rng.sample(lower, k):
                    course["prereqs"][p["id"]] = rng.choice(["D", "C", "C", "C-"])
                if c in SCIENCE and c != "MATH" and rng.random() < 0.35:
                    math_low = [x for x in by_dept["MATH"] if x["level"] <= 2]
                    if math_low:
                        course["prereqs"][rng.choice(math_low)["id"]] = "C"
            for pid, mg in course["prereqs"].items():
                wp.writerow([cid, pid, mg])
            by_dept[c].append(course)
            courses.append(course)
    f.close(); fp.close()
    course_by_id = {c["id"]: c for c in courses}

    # terms
    f, w = writer("term")
    for i, (y, s) in enumerate(TERMS):
        a, b = term_dates(y, s)
        w.writerow([i + 1, y, s, a, b])
    f.close()

    # sections: (term_index, course_id) -> list of [section_id, capacity, enrolled]
    f, w = writer("section")
    sections = {}
    offered = {t: [] for t in range(len(TERMS))}
    sid = 0
    scale = max(1.0, args.students / 4000)
    for ti in range(len(TERMS)):
        for c in courses:
            p_offer = 0.9 if c["level"] <= 2 else 0.6
            if rng.random() > p_offer:
                continue
            n_sec = max(1, int(rng.choice([1, 1, 2, 3]) * (scale if c["level"] <= 2 else scale / 2)))
            lst = []
            for sn in range(1, n_sec + 1):
                sid += 1
                cap = rng.choice([25, 30, 40, 60, 90, 150]) if c["level"] <= 2 else rng.choice([15, 20, 25, 30, 40])
                w.writerow([sid, c["id"], ti + 1, sn, rng.choice(instructors_by_dept[c["dept"]]), cap])
                lst.append([sid, cap, 0])
            sections[(ti, c["id"])] = lst
            offered[ti].append(c["id"])
    f.close()

    # students + enrollments + reviews
    fs, ws = writer("student")
    fe, we = writer("enrollment")
    fr, wr = writer("course_review")
    rid = 0
    n_enroll = 0
    for s in range(1, args.students + 1):
        fn, ln = rng.choice(FIRST), rng.choice(LAST)
        major = rng.choice(dept_codes) if rng.random() > 0.08 else None
        entry = rng.randint(2019, 2026)
        ws.writerow([s, f"{fn} {ln}", f"{fn.lower()}.{ln.lower()}.{s}@student.univ.edu",
                     dept_id[major] if major else "", entry])
        ability = min(4.3, max(0.6, rng.gauss(2.75, 0.65)))
        if entry >= 2022:
            start = TERMS.index((entry, "Fall"))
        else:
            start = 0  # entered before our data window
        last = min(len(TERMS) - 1, start + 8 - max(0, 2 * (2022 - entry)))
        passed = {}  # course_id -> best grade rank
        taken = set()
        for ti in range(start, last + 1):
            load = rng.choice([3, 4, 4, 5])
            got = 0
            this_term = set()
            for _ in range(40):
                if got >= load:
                    break
                cand_id = rng.choice(offered[ti])
                c = course_by_id[cand_id]
                if cand_id in taken or cand_id in this_term:
                    continue
                if major and c["dept"] != major and rng.random() < 0.45:
                    continue  # bias toward own major
                if c["level"] > 1 + (ti - start) // 2 + 1:
                    continue  # don't jump too far ahead
                if any(passed.get(p, 99) > RANK[mg] for p, mg in c["prereqs"].items()):
                    continue  # prerequisites not satisfied
                secs = [x for x in sections[(ti, cand_id)] if x[2] < x[1]]
                if not secs:
                    continue  # full
                sec = rng.choice(secs)
                sec[2] += 1
                taken.add(cand_id)
                this_term.add(cand_id)
                got += 1
                if ti == CURRENT_TERM_INDEX:
                    grade = ""
                else:
                    grade = grade_for(ability, c["difficulty"], rng)
                    if RANK[grade] <= RANK["D"]:
                        passed[cand_id] = min(passed.get(cand_id, 99), RANK[grade])
                    else:
                        taken.discard(cand_id)  # may retake after F/W
                we.writerow([s, sec[0], grade])
                n_enroll += 1
                if grade and grade != "W" and rng.random() < 0.18:
                    rid += 1
                    pts = dict((g, p) for g, p, _, _ in GRADES)[grade]
                    rating = max(1, min(5, round(1 + pts + rng.gauss(0, 0.8) - 0.3 * (c["difficulty"] - 3))))
                    topic = rng.choice(DEPTS[c["dept"]][1])
                    pool = REVIEW_POS if rating >= 4 else REVIEW_NEG if rating <= 2 else REVIEW_NEU
                    parts = rng.sample(pool, 2) + [rng.choice(REVIEW_NEU)]
                    body = " ".join(p.format(t=topic)[0].upper() + p.format(t=topic)[1:] + "."
                                    for p in parts).replace(" i ", " I ")
                    meta = {"would_recommend": rating >= 4, "hours_per_week": rng.randint(3, 25),
                            "anonymous": rng.random() < 0.6}
                    if rng.random() < 0.3:
                        meta["tags"] = rng.sample(["tough-grader", "inspiring", "lots-of-homework",
                                                   "clear-lectures", "group-work", "easy-a", "curve"], 2)
                    wr.writerow([rid, s, sec[0], rating, body, json.dumps(meta)])
    fs.close(); fe.close(); fr.close()
    print(f"departments={len(dept_codes)} courses={len(courses)} sections={sid} "
          f"students={args.students} enrollments={n_enroll} reviews={rid} -> {out}")


if __name__ == "__main__":
    main()
