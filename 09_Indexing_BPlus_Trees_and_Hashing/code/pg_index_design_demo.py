"""
Index design in practice on PostgreSQL: composite order, covering, partial, expression indexes, write cost. Run:
    uv run --no-project --python 3.12 --with pgserver --with "psycopg[binary]" python pg_index_design_demo.py
"""
import tempfile, time, pgserver, psycopg

srv = pgserver.get_server(tempfile.mkdtemp())
c = psycopg.connect(srv.get_uri(), autocommit=True)

def plan(sql, note):
    print("--", note)
    for (line,) in c.execute("EXPLAIN (ANALYZE, COSTS OFF, TIMING OFF, SUMMARY OFF) " + sql).fetchall():
        print("   ", line)

def size(index):
    return c.execute("select pg_relation_size(%s)", (index,)).fetchone()[0]

c.execute("create table customers(id int primary key, name text)")
c.execute("insert into customers select g, 'Customer-' || g from generate_series(1, 1000) g")
c.execute("""create table orders(id int primary key, customer_id int, status text, created_at timestamp, amount int)""")
c.execute("""insert into orders
             select g, (g % 1000) + 1, case when g % 100 = 0 then 'pending' else 'shipped' end,
                    timestamp '2024-01-01' + g * interval '1 minute', (g % 500) + 1
             from generate_series(1, 200000) g""")
c.execute("vacuum analyze orders"); c.execute("vacuum analyze customers")

print("== 1. Composite index: the column order matters")
c.execute("create index idx_cust_time on orders(customer_id, created_at)")
c.execute("analyze orders")
plan("select * from orders where customer_id = 42 and created_at >= '2024-03-01' and created_at < '2024-03-02'",
     "equality on the leading column + range on the second: uses (customer_id, created_at)")
plan("select * from orders where customer_id = 42", "leading column alone: also fine")
plan("select * from orders where created_at >= '2024-03-01' and created_at < '2024-03-02'",
     "only the SECOND column: the index cannot be searched, a scan is used")
c.execute("drop index idx_cust_time")

print("\n== 2. Covering index and index-only scan")
c.execute("create index idx_cust on orders(customer_id)")
c.execute("analyze orders")
plan("select sum(amount) from orders where customer_id = 42", "index on (customer_id): must visit the table for amount")
c.execute("drop index idx_cust")
c.execute("create index idx_cust_cov on orders(customer_id) include (amount)")
c.execute("vacuum analyze orders")
plan("select sum(amount) from orders where customer_id = 42", "index on (customer_id) INCLUDE (amount): answered from the index alone")
c.execute("drop index idx_cust_cov")

print("\n== 3. Partial index: index only the rows you query")
c.execute("create index idx_full on orders(created_at)")
c.execute("create index idx_pending on orders(created_at) where status = 'pending'")
c.execute("analyze orders")
print("   full index size:", size("idx_full") // 1024, "KB   partial index size:", size("idx_pending") // 1024, "KB  (1% of the rows)")
plan("select * from orders where status = 'pending' and created_at >= '2024-03-01' and created_at < '2024-03-08'",
     "pending orders in a week: the small partial index is chosen")
c.execute("drop index idx_full"); c.execute("drop index idx_pending")

print("\n== 4. Expression index, and functions that defeat an index")
plan("select * from customers where lower(name) = 'customer-77'", "lower(name) = ... with no expression index")
c.execute("create index idx_lower_name on customers(lower(name))"); c.execute("analyze customers")
plan("select * from customers where lower(name) = 'customer-77'", "after create index ... on customers(lower(name))")
c.execute("create index idx_created on orders(created_at)"); c.execute("analyze orders")
plan("select count(*) from orders where date_trunc('day', created_at) = '2024-03-01'", "function applied to the indexed column: the index cannot be used")
plan("select count(*) from orders where created_at >= '2024-03-01' and created_at < '2024-03-02'", "the same question as a range: the index is used")
c.execute("drop index idx_created")

print("\n== 5. Indexes cost something on every write")
def load(n_indexes):
    c.execute("drop table if exists t"); c.execute("create table t(a int, b int, c int, d int, e int)")
    for col in "abcde"[:n_indexes]: c.execute(f"create index on t({col})")
    start = time.perf_counter()
    c.execute("insert into t select g, g % 1000, g % 77, (g * 7) % 5000, g % 3 from generate_series(1, 200000) g")
    return time.perf_counter() - start
t0, t5 = load(0), load(5)
print("   inserting 200000 rows with 5 indexes took longer than with none:", t5 > t0)
c.close(); srv.cleanup()
