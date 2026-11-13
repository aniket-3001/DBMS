"""
Data types you should choose deliberately, and authorization in practice (roles, least privilege, row-level security). Run:
    uv run --no-project --python 3.12 --with pgserver --with "psycopg[binary]" python pg_types_and_rls_demo.py
"""
import tempfile, pgserver, psycopg

srv = pgserver.get_server(tempfile.mkdtemp())
c = psycopg.connect(srv.get_uri(), autocommit=True)
def q(sql, *a):
    cur = c.execute(sql, a); return cur.fetchall() if cur.description else None

print("== 1. Money and floating point")
print("   float8: 0.1 + 0.2 = 0.3 ?", q("select 0.1::float8 + 0.2::float8 = 0.3::float8")[0][0],
      "  (the sum is", q("select (0.1::float8 + 0.2::float8)::text")[0][0] + ")")
print("   numeric(12,2): 0.1 + 0.2 = 0.3 ?", q("select 0.1::numeric(12,2) + 0.2::numeric(12,2) = 0.3::numeric(12,2)")[0][0])
print("   sum of 1000 payments of 0.10: float8 ->", q("select (select sum(0.1::float8) from generate_series(1,1000))::text")[0][0],
      "  numeric ->", q("select (select sum(0.1::numeric) from generate_series(1,1000))::text")[0][0])
print("   integer cents are another exact choice: 10 + 20 =", q("select 10 + 20")[0][0], "cents")

print("\n== 2. Constraints and enumerated types stop bad data at the door")
c.execute("create type level as enum ('basic', 'premium')")
c.execute("create table member(id int primary key, level level not null, age int check (age between 0 and 150), email text not null unique)")
c.execute("insert into member values (1, 'basic', 30, 'a@example.com')")
for label, sql in [("level 'gold'", "insert into member values (2, 'gold', 30, 'b@example.com')"),
                   ("age -5", "insert into member values (3, 'basic', -5, 'c@example.com')"),
                   ("duplicate e-mail", "insert into member values (4, 'basic', 20, 'a@example.com')"),
                   ("null e-mail", "insert into member values (5, 'basic', 20, null)")]:
    try: c.execute(sql)
    except psycopg.Error as e: print(f"   {label:18s} rejected: {type(e).__name__}")

print("\n== 3. Authorization in practice: least privilege and row-level security")
c.execute("create table note(id int generated always as identity primary key, owner text, body text)")
c.execute("insert into note(owner, body) values ('alice', 'alice-1'), ('alice', 'alice-2'), ('bob', 'bob-1')")
c.execute("create role app_reader"); c.execute("grant select on note to app_reader")
c.execute("create role app_writer"); c.execute("grant select, insert on note to app_writer"); c.execute("grant usage on all sequences in schema public to app_writer")
c.execute("create role alice"); c.execute("create role bob")
c.execute("grant app_reader to alice"); c.execute("grant app_reader to bob")
c.execute("grant app_writer to alice")

def as_role(role, sql):
    c.execute(f"set role {role}")
    try:
        r = q(sql); return r
    except psycopg.Error as e:
        return f"{type(e).__name__}"
    finally:
        c.execute("reset role")

print("   app_reader select  :", as_role("app_reader", "select count(*) from note"))
print("   app_reader delete  :", as_role("app_reader", "delete from note"), "(no delete privilege)")
print("   app_reader drop    :", as_role("app_reader", "drop table note"), "(not the owner)")
print("   alice (via app_writer) insert:", as_role("alice", "insert into note(owner, body) values ('alice', 'alice-3') returning id"))
print("   bob insert         :", as_role("bob", "insert into note(owner, body) values ('bob', 'x')"), "(bob only has app_reader)")
print("   without RLS, bob sees:", as_role("bob", "select body from note order by id"))

c.execute("alter table note enable row level security")
c.execute("create policy own_notes on note for select to app_reader using (owner = current_user)")
c.execute("create policy own_inserts on note for insert to app_writer with check (owner = current_user)")
print("   with RLS, bob sees  :", as_role("bob", "select body from note order by id"))
print("   with RLS, alice sees:", as_role("alice", "select body from note order by id"))
print("   alice inserting a row for bob:", as_role("alice", "insert into note(owner, body) values ('bob', 'forged')"), "(policy check fails)")
print("   the table owner (superuser) still sees everything:", len(q("select * from note")), "rows")
c.close(); srv.cleanup()
