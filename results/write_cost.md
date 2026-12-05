# Write cost of ix_enrollment_section

`sql/write_cost.sql` inserts all 807,321 enrollment rows into a copy of the table with only the
primary key, then into a copy that also has `(section_id) INCLUDE (grade)`. Three runs each.

| Run | PK only | PK + section index |
|---|---:|---:|
| 1 | 6.13 s | 11.58 s |
| 2 | 6.00 s | 12.31 s |
| 3 | 6.22 s | 12.21 s |
| median | 6.13 s | 12.21 s |

So the index makes inserting about 2x slower (around 7.6 vs 15.1 microseconds per row). The index
was 24 MB when built this way, vs 18 MB when it's created after the data is already loaded.
