# Index experiment

EXPLAIN ANALYZE execution time, median of 5 runs (queries over 3 s were timed once).
Ran on my laptop (i7-13620H, 32 GB RAM) with PostgreSQL 18 default settings.

| Query | No indexes (ms) | With indexes (ms) | Speedup |
|---|---:|---:|---:|
| q01_transcript_gpa | 0.8 | 0.7 | 1.2x |
| q02_prereq_chain | 1.7 | 1.5 | 1.1x |
| q03_eligible_courses | 555324.3 | 14.4 | 38682.4x |
| q04_dfw_rates | 264.3 | 248.6 | 1.1x |
| q04b_dfw_rates_matview | 0.3 | 0.3 | 1.0x |
| q05_instructor_ranking | 190.2 | 191.9 | 1.0x |
| q06_section_roster | 54.8 | 10.6 | 5.2x |
| q07_review_search | 45.9 | 12.1 | 3.8x |
| q08_jsonb_course_finder | 28.7 | 10.9 | 2.6x |
| q09_bottleneck_courses | 3.9 | 3.9 | 1.0x |
| q10_fill_rates | 599442.7 | 18.9 | 31696.4x |

## Index sizes

| Index | Size |
|---|---|
| ix_course_details | 32 kB |
| ix_enrollment_section | 18 MB |
| ix_prereq_prereq | 32 kB |
| ix_review_meta | 1080 kB |
| ix_review_section | 1184 kB |
| ix_review_tsv | 2432 kB |
| ix_section_course_term | 352 kB |
| ix_section_instructor | 312 kB |
| ix_section_term | 304 kB |
