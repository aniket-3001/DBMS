"""
Application-side database access: the N+1 query problem, schema migrations, connection reuse.
Standard library only for parts 1 and 2 (sqlite3); part 3 needs the embedded PostgreSQL package:
    uv run --no-project --python 3.12 --with pgserver --with "psycopg[binary]" python data_access_patterns.py
"""
import sqlite3, time, tempfile

# ------------------------------------------------------------------ 1. N+1
db = sqlite3.connect(":memory:")
db.executescript("""
create table author(id integer primary key, name text);
create table book(id integer primary key, author_id integer references author(id), title text);
""")
db.executemany("insert into author values (?,?)", [(i, f"author{i}") for i in range(1, 101)])
db.executemany("insert into book values (?,?,?)", [(i, (i % 100) + 1, f"book{i}") for i in range(1, 301)])

statements = []
db.set_trace_callback(lambda sql: statements.append(sql))

def run(label, fn):
    statements.clear()
    result = fn()
    print(f"  {label:34s} {len(statements):4d} SQL statements, {len(result)} rows")
    return result

print("== 1. The N+1 query problem: list every book with its author's name (300 books, 100 authors)")
def n_plus_one():
    out = []
    for book_id, author_id, title in db.execute("select id, author_id, title from book").fetchall():      # 1 query
        name = db.execute("select name from author where id = ?", (author_id,)).fetchone()[0]             # + N queries
        out.append((title, name))
    return out
def one_join():
    return db.execute("select b.title, a.name from book b join author a on a.id = b.author_id").fetchall()
def batched():
    books = db.execute("select id, author_id, title from book").fetchall()
    ids = sorted({b[1] for b in books})
    marks = ",".join("?" * len(ids))
    names = dict(db.execute(f"select id, name from author where id in ({marks})", ids).fetchall())      # 1 + 1 queries
    return [(b[2], names[b[1]]) for b in books]
r1 = run("N+1 (a query per book)", n_plus_one)
r2 = run("one join", one_join)
r3 = run("two queries with IN (batching)", batched)
print("  same result in all three:", sorted(r1) == sorted(r2) == sorted(r3))

# ------------------------------------------------------------------ 2. migrations
print("\n== 2. A minimal versioned schema-migration runner (the idea behind Flyway / Liquibase / Alembic)")
MIGRATIONS = [
    (1, "create table users(id integer primary key, email text not null)"),
    (2, "alter table users add column created_at text"),
    (3, "create unique index users_email_uq on users(email)"),
]
def migrate(conn, target=None):
    conn.execute("create table if not exists schema_version(version integer primary key, applied_at text)")
    done = {v for (v,) in conn.execute("select version from schema_version")}
    applied = []
    for version, sql in MIGRATIONS:
        if version in done or (target and version > target): continue
        with conn:                                                         # each migration is one transaction
            conn.execute(sql)
            conn.execute("insert into schema_version values (?, datetime('now'))", (version,))
        applied.append(version)
    return applied
m = sqlite3.connect(":memory:")
print("  first run applies:", migrate(m))
print("  second run applies:", migrate(m), "(already up to date: safe to run on every deploy)")
m.execute("insert into users(email) values ('a@example.com')")
try:
    m.execute("insert into users(email) values ('a@example.com')")
except sqlite3.IntegrityError as e:
    print("  migration 3's unique index is enforced:", e)

# ------------------------------------------------------------------ 3. connection reuse (needs PostgreSQL)
print("\n== 3. Opening a connection per request versus reusing connections (PostgreSQL)")
try:
    import pgserver, psycopg
except ImportError:
    print("  (skipped: pgserver/psycopg not installed)")
else:
    srv = pgserver.get_server(tempfile.mkdtemp()); uri = srv.get_uri()
    n = 200
    t = time.perf_counter()
    for _ in range(n):
        with psycopg.connect(uri) as c: c.execute("select 1").fetchone()
    per_request = time.perf_counter() - t
    t = time.perf_counter()
    with psycopg.connect(uri) as c:
        for _ in range(n): c.execute("select 1").fetchone()
    reused = time.perf_counter() - t
    print(f"  {n} trivial queries: a new connection each time was slower than one reused connection: {per_request > reused}")
    print(f"  (connection setup costs roughly {per_request / max(reused, 1e-9):.0f}x the query itself on this machine)")
    srv.cleanup()
