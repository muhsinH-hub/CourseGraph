# index experiment: run every workload query with the secondary indexes dropped,
# then again with them created, and compare EXPLAIN ANALYZE times.
# writes results/bench.csv, results/bench.md and the query plans in results/plans/
import csv
import json
import os
import statistics

import pg

RUNS = 5
SLOW_MS = 3000   # if a query takes longer than this, only time it once
QUERY_DIR = pg.path("sql", "workload")
OUT = pg.path("results")


def load_queries():
    queries = []
    for name in sorted(os.listdir(QUERY_DIR)):
        text = open(os.path.join(QUERY_DIR, name), encoding="utf-8-sig").read().strip().rstrip(";")
        desc = text.splitlines()[0].lstrip("- ").strip()
        queries.append((name[:-4], desc, text))
    return queries


def time_query(sql):
    # explain analyze gives the time the server spent, so python/psql overhead isn't counted
    def once():
        out = pg.run("EXPLAIN (ANALYZE, FORMAT JSON) " + sql, tuples=True)
        return json.loads(out)[0]["Execution Time"]

    first = once()   # warm-up run (also fills the cache)
    if first > SLOW_MS:
        return first, 1
    times = [once() for _ in range(RUNS)]
    return statistics.median(times), RUNS


def main():
    os.makedirs(os.path.join(OUT, "plans"), exist_ok=True)
    queries = load_queries()
    results = {}

    for setting, sql_file in [("off", "drop_indexes.sql"), ("on", "indexes.sql")]:
        print(f"\n== indexes {setting}", flush=True)
        pg.run(file=pg.path("sql", sql_file))
        pg.run("ANALYZE;")
        for qid, desc, sql in queries:
            ms, n = time_query(sql)
            results.setdefault(qid, {"desc": desc})[setting] = ms
            print(f"  {qid:<28} {ms:10.2f} ms  ({n} runs)", flush=True)

            # save the plan so we can see which indexes it used
            if ms > SLOW_MS:
                plan = "(too slow to run again, this is the estimated plan)\n" + pg.run("EXPLAIN " + sql)
            else:
                plan = pg.run("EXPLAIN (ANALYZE, BUFFERS, COSTS OFF) " + sql)
            with open(os.path.join(OUT, "plans", f"{qid}_{setting}.txt"), "w", encoding="utf-8") as f:
                f.write(f"-- {desc}\n-- indexes {setting}: {ms:.2f} ms\n\n{plan}")

    with open(os.path.join(OUT, "bench.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["query", "description", "no_index_ms", "with_index_ms", "speedup"])
        for qid, r in results.items():
            w.writerow([qid, r["desc"], round(r["off"], 2), round(r["on"], 2), round(r["off"] / r["on"], 1)])

    with open(os.path.join(OUT, "bench.md"), "w", encoding="utf-8") as f:
        f.write(f"# Index experiment\n\nEXPLAIN ANALYZE execution time, median of {RUNS} runs "
                f"(queries over {SLOW_MS // 1000} s were timed once).\n\n")
        f.write("| Query | No indexes (ms) | With indexes (ms) | Speedup |\n|---|---:|---:|---:|\n")
        for qid, r in results.items():
            f.write(f"| {qid} | {r['off']:.1f} | {r['on']:.1f} | {r['off'] / r['on']:.1f}x |\n")

        sizes = pg.run("""
            SELECT c.relname, pg_size_pretty(pg_relation_size(c.oid))
            FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'cg' AND c.relname LIKE 'ix_%' ORDER BY 1""", tuples=True)
        f.write("\n## Index sizes\n\n| Index | Size |\n|---|---|\n")
        for line in sizes.strip().splitlines():
            name, size = line.split("|")
            f.write(f"| {name} | {size} |\n")

    print("\nresults saved in", OUT)


if __name__ == "__main__":
    main()
