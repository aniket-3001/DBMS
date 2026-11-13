"""
Reading PostgreSQL plans: scans, statistics, joins, pagination. Run:
    uv run --no-project --python 3.12 --with pgserver --with "psycopg[binary]" python pg_explain_demo.py
"""
import tempfile, pgserver, psycopg

srv = pgserver.get_server(tempfile.mkdtemp())
c = psycopg.connect(srv.get_uri(), autocommit=True)

def plan(sql, analyze=True, note=""):
    opts = "ANALYZE, COSTS OFF, TIMING OFF, SUMMARY OFF" if analyze else "COSTS OFF"
    rows = c.execute(f"EXPLAIN ({opts}) {sql}").fetchall()
    print(f"-- {note or sql}")
    for (line,) in rows: print("   ", line)

def plan_est(sql, note):
    rows = c.execute(f"EXPLAIN (ANALYZE, TIMING OFF, SUMMARY OFF) {sql}").fetchall()
    print(f"-- {note}")
    for (line,) in rows[:2]:
        import re
        m = re.search(r"rows=(\d+).*actual rows=(\d+)", line)
        print("   ", re.sub(r"\(cost=[^)]*\)", "", line).strip(), "" if not m else f"   [estimated {m.group(1)}, actual {m.group(2)}]")

c.execute("create table customers(id int primary key, name text)")
c.execute("insert into customers select g, 'customer-' || g from generate_series(1, 1000) g")
c.execute("""create table orders(id int primary key, customer_id int, status text, created_at timestamp, amount int)""")
c.execute("""insert into orders
             select g, (g % 1000) + 1, case when g % 100 = 0 then 'pending' else 'shipped' end,
                    timestamp '2024-01-01' + g * interval '1 minute', (g % 500) + 1
             from generate_series(1, 200000) g""")

print("== 1. No index on customer_id: a sequential scan reads the whole table")
plan("select * from orders where customer_id = 42")
c.execute("analyze orders")
plan("select * from orders where customer_id = 42")
c.execute("create index orders_customer_idx on orders(customer_id)")
c.execute("analyze orders")
print("\n== 2. After create index orders_customer_idx(customer_id)")
plan("select * from orders where customer_id = 42")
print("\n== 3. Primary key lookup")
plan("select * from orders where id = 123456")
print("\n== 4. Selecting most of the table: the planner ignores the index (a scan is cheaper)")
plan("select * from orders where customer_id <= 900", note="customer_id <= 900 (90% of the rows)")

print("\n== 5. Statistics: estimates before and after ANALYZE")
c.execute("create table orders2 as select * from orders")
plan_est("select * from orders2 where status = 'pending'", "orders2 before ANALYZE (no statistics yet)")
c.execute("analyze orders2")
plan_est("select * from orders2 where status = 'pending'", "orders2 after ANALYZE")

print("\n== 6. A join and an aggregate")
plan("select c.name, sum(o.amount) from customers c join orders o on o.customer_id = c.id where c.id <= 5 group by c.name order by c.name")
plan("select c.name, count(*) from customers c join orders o on o.customer_id = c.id group by c.name", note="join over all rows")

print("\n== 7. Pagination: OFFSET reads and discards rows, keyset (seek) pagination does not")
plan("select * from orders order by id offset 100000 limit 10", note="order by id offset 100000 limit 10")
plan("select * from orders where id > 100000 order by id limit 10", note="where id > 100000 order by id limit 10")
c.close(); srv.cleanup()
