# DBMS: study modules

One folder per topic. Each folder has a **PDF of book-style notes** (concepts, worked examples, practice questions taken from the quizzes, tutorials, self-tests and textbook exercise sets, each followed immediately by its solution) and a `code/` folder with the scripts used to verify the answers.

| # | Module | Notes (PDF) | Code |
|---|---|---|---|
| 00 | Introduction to DBMS (now with a section on the database landscape today) | `00_Introduction_to_DBMS/Introduction_to_DBMS.pdf` | – |
| 01 | Relational model and algebra | `01_Relational_Model_and_Algebra/…` | Pubs database + exercise queries |
| 02 | SQL basics | `02_SQL_Basics/…` | university / WorksOn databases |
| 03 | Intermediate SQL (types in practice, least privilege, row-level security) | `03_Intermediate_SQL/…` | university DB, exercise checks |
| 04 | Advanced SQL (connection pooling, ORMs and N+1, migrations, modern SQL such as upsert, `returning`, `jsonb`) | `04_Advanced_SQL/…` | Python DB-API, JDBC, SQL examples, OLAP |
| 05 | E-R model and database design | `05_ER_Model_and_Database_Design/…` | salon schema |
| 06 | Normalization | `06_Normalization/…` | FD toolkit, normalization checks |
| 07 | Physical storage and RAID (flash and cloud storage, replication and erasure coding) | `07_Physical_Storage_and_RAID/…` | disk maths, RAID recovery |
| 08 | File organization and buffer management | `08_File_Organization_and_Buffer_Management/…` | slotted page, LRU vs MRU |
| 09 | Indexing, B+-trees and hashing (index design in practice) | `09_Indexing_BPlus_Trees_and_Hashing/…` | B+-tree, extendible hashing, index sizes |
| 10 | Query processing | `10_Query_Processing/…` | sort/join cost model |
| 11 | Query optimization (reading PostgreSQL plans) | `11_Query_Optimization/…` | equivalence/size/join-order checks, EXPLAIN |
| 12 | Transactions (isolation in real systems) | `12_Transactions/…` | schedule analyser |
| 13 | Concurrency control | `13_Concurrency_Control/…` | 2PL, TSO, validation, snapshot isolation |
| 14 | Recovery system (WAL in practice, backups, PITR, RPO/RTO) | `14_Recovery_System/…` | log recovery, ARIES analysis |
| 15 | Distributed databases, NoSQL and caching (new) | `15_Distributed_Databases_and_NoSQL/…` | sharding, quorum, 2PC and cache simulations |

Run any script with `python3 <file>` (SQL files load into `sqlite3`). The scripts named `pg_*_demo.py` run against a **real PostgreSQL 16** server that they start themselves (embedded, no installation); use `uv run --no-project --python 3.12 --with pgserver --with "psycopg[binary]" python <file>`.

**Notes on the answers.** Every numeric, SQL and algorithmic answer was checked by running code. Where a printed answer key disagreed with the data, the notes say so and give the corrected answer (for example the Pubs exercise 6 count, the WorksOn Q9/Q10 keys, Ex. 4.8, Ex. 7.13, and the write-skew scenario in Ex. 17.9). Course logistics and project material from the lectures are deliberately left out. Questions marked "Quick check (added)" are extra practice items, not from the original files.

**Modernization.** The notes were updated for current practice: the dated parts were removed (embedded SQL, magnetic tape, ISAM) or shortened, and sections were added where real systems differ from the textbook (isolation levels and their defaults, index design and `explain analyze`, SSD/cloud storage and erasure coding, WAL/backups/PITR, connection pooling, ORMs, migrations, modern SQL, row-level security, distributed databases and caching). Everything added was run: the PostgreSQL behaviour was observed on a real PostgreSQL 16 server, and statements about other products come from their public documentation and were not run.
