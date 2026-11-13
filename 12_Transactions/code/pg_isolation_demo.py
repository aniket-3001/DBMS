"""
Isolation levels in a real database (PostgreSQL 16): anomalies, fixes, retries, deadlock.
Run (needs Python 3.12 for the embedded server package):
    uv run --no-project --python 3.12 --with pgserver --with "psycopg[binary]" python pg_isolation_demo.py
"""
import tempfile, threading, time
import pgserver, psycopg
from psycopg import IsolationLevel as IL
from psycopg import errors

srv = pgserver.get_server(tempfile.mkdtemp())
URI = srv.get_uri()

def conn(level=None):
    c = psycopg.connect(URI)             # autocommit off: each connection runs transactions explicitly
    if level is not None:
        c.isolation_level = level
    return c

def setup():
    with psycopg.connect(URI, autocommit=True) as c:
        c.execute("drop table if exists acct; drop table if exists doctors; drop table if exists emp")
        c.execute("create table acct(id int primary key, balance int, version int default 0)")
        c.execute("insert into acct values (1, 100, 0)")
        c.execute("create table doctors(name text primary key, on_call boolean)")
        c.execute("insert into doctors values ('alice', true), ('bob', true)")
        c.execute("create table emp(id int primary key, salary int)")
        c.execute("insert into emp values (1, 95000), (2, 80000)")

def balance():
    with psycopg.connect(URI, autocommit=True) as c:
        return c.execute("select balance from acct where id=1").fetchone()[0]

def reset_acct():
    with psycopg.connect(URI, autocommit=True) as c:
        c.execute("update acct set balance=100, version=0 where id=1")

setup()
with psycopg.connect(URI, autocommit=True) as c:
    print("default isolation level:", c.execute("show default_transaction_isolation").fetchone()[0])

print("\n== 1. Non-repeatable read: READ COMMITTED vs REPEATABLE READ")
for level, name in [(IL.READ_COMMITTED, "READ COMMITTED"), (IL.REPEATABLE_READ, "REPEATABLE READ")]:
    reset_acct()
    t1, t2 = conn(level), conn()
    first = t1.execute("select balance from acct where id=1").fetchone()[0]
    t2.execute("update acct set balance=200 where id=1"); t2.commit()
    second = t1.execute("select balance from acct where id=1").fetchone()[0]
    print(f"  {name:16s} T1 reads {first}, then (after T2 commits 200) reads {second}")
    t1.commit(); t1.close(); t2.close()

print("\n== 2. Lost update (read-modify-write in application code) at READ COMMITTED")
reset_acct()
t1, t2 = conn(), conn()
b1 = t1.execute("select balance from acct where id=1").fetchone()[0]       # both read 100
b2 = t2.execute("select balance from acct where id=1").fetchone()[0]
t1.execute("update acct set balance=%s where id=1", (b1 - 30,)); t1.commit()   # withdraw 30
t2.execute("update acct set balance=%s where id=1", (b2 - 50,)); t2.commit()   # withdraw 50, based on the OLD value
print("  expected 100-30-50 = 20, actual:", balance(), "(the first withdrawal is lost)")
t1.close(); t2.close()

print("  fix A: atomic update 'set balance = balance - x'")
reset_acct()
for amount in (30, 50):
    c = conn(); c.execute("update acct set balance = balance - %s where id=1", (amount,)); c.commit(); c.close()
print("   final:", balance())

print("  fix B: SELECT ... FOR UPDATE (the second transaction waits for the first)")
reset_acct()
t1 = conn(); b1 = t1.execute("select balance from acct where id=1 for update").fetchone()[0]
result = {}
def second_withdrawal():
    t2 = conn()
    b2 = t2.execute("select balance from acct where id=1 for update").fetchone()[0]     # blocks until T1 commits
    result["read"] = b2
    t2.execute("update acct set balance=%s where id=1", (b2 - 50,)); t2.commit(); t2.close()
th = threading.Thread(target=second_withdrawal); th.start(); time.sleep(0.5)
t1.execute("update acct set balance=%s where id=1", (b1 - 30,)); t1.commit(); t1.close(); th.join()
print("   T2 read", result["read"], "after waiting; final:", balance())

print("  fix C: optimistic locking with a version column (retry when 0 rows are updated)")
reset_acct()
t1, t2 = conn(), conn()
b1, v1 = t1.execute("select balance, version from acct where id=1").fetchone()
b2, v2 = t2.execute("select balance, version from acct where id=1").fetchone()
n1 = t1.execute("update acct set balance=%s, version=version+1 where id=1 and version=%s", (b1 - 30, v1)).rowcount; t1.commit()
n2 = t2.execute("update acct set balance=%s, version=version+1 where id=1 and version=%s", (b2 - 50, v2)).rowcount; t2.rollback()
print("   rows updated: T1 =", n1, ", T2 =", n2, "-> T2 must re-read and retry")
b2, v2 = t2.execute("select balance, version from acct where id=1").fetchone()
n2 = t2.execute("update acct set balance=%s, version=version+1 where id=1 and version=%s", (b2 - 50, v2)).rowcount; t2.commit()
print("   after the retry: rows updated =", n2, ", final:", balance())
t1.close(); t2.close()

print("  fix D: REPEATABLE READ makes the database detect it")
reset_acct()
t1, t2 = conn(IL.REPEATABLE_READ), conn(IL.REPEATABLE_READ)
b1 = t1.execute("select balance from acct where id=1").fetchone()[0]
b2 = t2.execute("select balance from acct where id=1").fetchone()[0]
t1.execute("update acct set balance=%s where id=1", (b1 - 30,)); t1.commit()
try:
    t2.execute("update acct set balance=%s where id=1", (b2 - 50,))
except errors.SerializationFailure as e:
    print("   T2 failed:", type(e).__name__, "sqlstate", e.sqlstate, "-", str(e).splitlines()[0])
    t2.rollback()
print("   final:", balance())
t1.close(); t2.close()

print("\n== 3. Phantom read: not possible at REPEATABLE READ in PostgreSQL (snapshot isolation)")
t1, t2 = conn(IL.REPEATABLE_READ), conn()
n1 = t1.execute("select count(*) from emp where salary > 90000").fetchone()[0]
t2.execute("insert into emp values (3, 100000)"); t2.commit()
n2 = t1.execute("select count(*) from emp where salary > 90000").fetchone()[0]
print(f"  T1 counts {n1}, T2 inserts a high-salary row and commits, T1 counts again: {n2}")
t1.commit(); t1.close(); t2.close()

print("\n== 4. Write skew (at least one doctor must stay on call)")
def reset_doctors():
    with psycopg.connect(URI, autocommit=True) as c:
        c.execute("update doctors set on_call = true")
def doctors_on_call():
    with psycopg.connect(URI, autocommit=True) as c:
        return c.execute("select count(*) from doctors where on_call").fetchone()[0]
def go_off_call(c, who):
    n = c.execute("select count(*) from doctors where on_call").fetchone()[0]
    if n >= 2:
        c.execute("update doctors set on_call=false where name=%s", (who,))
        return True
    return False
for level, name in [(IL.REPEATABLE_READ, "REPEATABLE READ"), (IL.SERIALIZABLE, "SERIALIZABLE")]:
    reset_doctors()
    t1, t2 = conn(level), conn(level)
    go_off_call(t1, "alice"); go_off_call(t2, "bob")
    outcome = []
    for label, t in (("T1", t1), ("T2", t2)):
        try:
            t.commit(); outcome.append(f"{label} committed")
        except errors.SerializationFailure as e:
            outcome.append(f"{label} failed with sqlstate {e.sqlstate}"); t.rollback()
    print(f"  {name:16s}", "; ".join(outcome), "-> doctors on call:", doctors_on_call())
    t1.close(); t2.close()

print("  SERIALIZABLE with a retry loop:")
reset_doctors()
def with_retry(who, level, attempts=3):
    for attempt in range(1, attempts + 1):
        c = conn(level)
        try:
            ok = go_off_call(c, who); c.commit(); return attempt, ok
        except errors.SerializationFailure:
            c.rollback()
        finally:
            c.close()
    return attempts, None
# interleave by hand: T1 reads, T2 reads, T1 writes+commits, T2 writes (conflict) -> retry sees one doctor left
t1, t2 = conn(IL.SERIALIZABLE), conn(IL.SERIALIZABLE)
go_off_call(t1, "alice"); go_off_call(t2, "bob"); t1.commit()
try:
    t2.commit(); print("   T2 committed unexpectedly")
except errors.SerializationFailure:
    t2.rollback(); print("   T2 got a serialization failure and retries ...")
t1.close(); t2.close()
attempt, ok = with_retry("bob", IL.SERIALIZABLE)
print(f"   retry attempt {attempt}: bob went off call = {ok} (only 1 doctor was left, so the rule refused); on call:", doctors_on_call())

print("\n== 5. Deadlock detection")
with psycopg.connect(URI, autocommit=True) as c:
    c.execute("insert into emp values (10, 1), (11, 2) on conflict do nothing")
barrier = threading.Barrier(2)
results = {}
def locker(name, first, second):
    c = conn()
    try:
        c.execute("update emp set salary = salary + 1 where id=%s", (first,))
        barrier.wait()
        time.sleep(0.2)
        c.execute("update emp set salary = salary + 1 where id=%s", (second,))
        c.commit(); results[name] = "committed"
    except errors.DeadlockDetected as e:
        c.rollback(); results[name] = f"aborted, sqlstate {e.sqlstate} ({type(e).__name__})"
    finally:
        c.close()
a = threading.Thread(target=locker, args=("T1", 10, 11)); b = threading.Thread(target=locker, args=("T2", 11, 10))
a.start(); b.start(); a.join(); b.join()
print("  ", dict(sorted(results.items())))

print("\n== 6. SELECT ... FOR UPDATE SKIP LOCKED (a work queue)")
with psycopg.connect(URI, autocommit=True) as c:
    c.execute("drop table if exists jobs"); c.execute("create table jobs(id int primary key, done boolean default false)")
    c.execute("insert into jobs(id) values (1),(2),(3)")
w1, w2 = conn(), conn()
j1 = w1.execute("select id from jobs where not done order by id limit 1 for update skip locked").fetchone()[0]
j2 = w2.execute("select id from jobs where not done order by id limit 1 for update skip locked").fetchone()[0]
print(f"  worker 1 took job {j1}, worker 2 took job {j2} (no waiting, no duplicates)")
w1.rollback(); w2.rollback(); w1.close(); w2.close()
srv.cleanup()
