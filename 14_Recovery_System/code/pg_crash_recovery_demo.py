"""
Write-ahead logging and crash recovery in a real database (PostgreSQL 16): commit a row, leave another transaction
uncommitted, kill the server the hard way, restart it, and see which rows survive. Run:
    uv run --no-project --python 3.12 --with pgserver --with "psycopg[binary]" python pg_crash_recovery_demo.py
"""
import pathlib, subprocess, tempfile, time
import pgserver, psycopg

pgdata = pathlib.Path(tempfile.mkdtemp())
srv = pgserver.get_server(pgdata, cleanup_mode=None)             # do not stop the server automatically
pg_ctl = pathlib.Path(pgserver.__file__).parent / "pginstall" / "bin" / "pg_ctl"

c = psycopg.connect(srv.get_uri(), autocommit=True)
for name in ("fsync", "synchronous_commit", "full_page_writes", "wal_level", "checkpoint_timeout"):
    print(f"setting {name} = {c.execute(f'show {name}').fetchone()[0]}")

c.execute("create table account(id int primary key, balance int)")
lsn0 = c.execute("select pg_current_wal_lsn()").fetchone()[0]
c.execute("insert into account values (1, 100)")                     # committed (autocommit)
lsn1 = c.execute("select pg_current_wal_lsn()").fetchone()[0]
advance = c.execute("select pg_wal_lsn_diff(%s::pg_lsn, %s::pg_lsn)", (lsn1, lsn0)).fetchone()[0]
print(f"\nthe committed insert wrote {int(advance)} bytes of write-ahead log (LSN {lsn0} -> {lsn1})")

t = psycopg.connect(srv.get_uri())                                  # a transaction that never commits
t.execute("insert into account values (2, 200)")
print("transaction 2 has inserted a row but not committed; it sees", t.execute("select count(*) from account").fetchone()[0], "rows")
print("a second session sees", c.execute("select count(*) from account").fetchone()[0], "row (the uncommitted row is invisible)")

subprocess.run([str(pg_ctl), "-D", str(pgdata), "-m", "immediate", "-w", "stop"], check=True, capture_output=True)
print("\nserver stopped with 'pg_ctl -m immediate' (no shutdown checkpoint, like a crash)")
try: c.close()
except Exception: pass
try: t.close()
except Exception: pass

uri = srv.get_uri()
logfile = pgdata / "recovery.log"
subprocess.run([str(pg_ctl), "-D", str(pgdata), "-l", str(logfile), "-w", "-o", f"-c listen_addresses='' -k {pgdata}", "start"],
               check=True, capture_output=True)                          # restart: crash recovery runs before it accepts connections
c2 = psycopg.connect(uri, autocommit=True)
print("after restart the table contains:", c2.execute("select id, balance from account order by id").fetchall())
for line in logfile.read_text().splitlines():
    if any(k in line for k in ("not properly shut down", "redo starts", "redo done", "automatic recovery")):
        print("  server log:", line.split("] ", 1)[-1])
c2.close()
subprocess.run([str(pg_ctl), "-D", str(pgdata), "-m", "fast", "-w", "stop"], check=True, capture_output=True)
