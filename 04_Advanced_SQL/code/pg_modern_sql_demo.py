"""
SQL features you meet in real PostgreSQL code: identity columns, upsert, RETURNING, JSONB, CTEs, FILTER, timestamptz. Run:
    uv run --no-project --python 3.12 --with pgserver --with "psycopg[binary]" python pg_modern_sql_demo.py
"""
import tempfile, pgserver, psycopg

srv = pgserver.get_server(tempfile.mkdtemp())
c = psycopg.connect(srv.get_uri(), autocommit=True)
def show(sql, *params, note=None):
    print("--", note or sql.strip().splitlines()[0])
    cur = c.execute(sql, params)
    if cur.description:
        for row in cur.fetchall(): print("   ", row)

print("== 1. Identity columns and UUIDs (instead of serial counters you manage by hand)")
c.execute("create table item(id bigint generated always as identity primary key, public_id uuid default gen_random_uuid(), name text unique, qty int)")
show("insert into item(name, qty) values ('pen', 10), ('ink', 5) returning id, name", note="insert ... returning id (no second query needed to learn the new key)")
print("   public_id is a random UUID:", c.execute("select length(public_id::text) from item limit 1").fetchone()[0], "characters")
try:
    c.execute("insert into item(id, name, qty) values (99, 'x', 1)")
except psycopg.errors.GeneratedAlways as e:
    print("   'generated always' refuses a manual id:", type(e).__name__)

print("\n== 2. Upsert: INSERT ... ON CONFLICT")
show("insert into item(name, qty) values ('pen', 3) on conflict (name) do update set qty = item.qty + excluded.qty returning name, qty",
     note="'pen' exists: add 3 to the quantity instead of failing (10 + 3)")
show("insert into item(name, qty) values ('pad', 7) on conflict (name) do update set qty = item.qty + excluded.qty returning name, qty",
     note="'pad' is new: plain insert")
show("insert into item(name, qty) values ('ink', 100) on conflict (name) do nothing returning name", note="on conflict do nothing: returns no row when skipped")

print("\n== 3. UPDATE ... RETURNING and DELETE ... RETURNING")
show("update item set qty = qty - 1 where name = 'pen' returning name, qty", note="decrement and read the new value in one statement")
show("delete from item where qty < 6 returning name, qty", note="delete and get what was deleted")

print("\n== 4. A queue/claim pattern: UPDATE ... WHERE id = (SELECT ... FOR UPDATE SKIP LOCKED) RETURNING")
c.execute("create table job(id int primary key, state text default 'new')")
c.execute("insert into job(id) values (1), (2)")
claim = """update job set state = 'running' where id = (select id from job where state = 'new' order by id limit 1 for update skip locked) returning id"""
print("   first claim:", c.execute(claim).fetchone(), "  second claim:", c.execute(claim).fetchone(), "  third claim:", c.execute(claim).fetchone())

print("\n== 5. JSONB: semi-structured data inside a relational table")
c.execute("create table event(id int generated always as identity primary key, payload jsonb)")
c.execute("""insert into event(payload) values ('{"type":"click","user":{"id":7,"plan":"pro"},"tags":["a","b"]}'),
                                               ('{"type":"view","user":{"id":8,"plan":"free"},"tags":[]}')""")
show("select payload->>'type' as type, payload->'user'->>'plan' as plan from event order by id", note="->> extracts text, -> extracts JSON")
show("select id from event where payload @> '{\"user\": {\"plan\": \"pro\"}}'", note="@> : contains (can use a GIN index)")
c.execute("create index event_payload_gin on event using gin (payload)")
show("select id, jsonb_array_length(payload->'tags') as n_tags from event order by id", note="array length of a JSON array")
show("select (payload->'user'->>'id')::int + 1 as next_id from event order by id", note="cast an extracted value to a SQL type")

print("\n== 6. CTEs: WITH makes a query readable; a data-modifying CTE moves rows atomically")
c.execute("create table orders(id int primary key, status text, amount int)")
c.execute("insert into orders values (1,'paid',50),(2,'paid',70),(3,'open',20),(4,'paid',10)")
show("""with paid as (select id, amount from orders where status = 'paid'),
             big  as (select id from paid where amount >= 50)
        select (select count(*) from paid) as paid_orders, (select count(*) from big) as big_orders""", note="chained CTEs")
c.execute("create table archive(id int primary key, amount int)")
show("""with moved as (delete from orders where status = 'paid' returning id, amount)
        insert into archive select id, amount from moved returning id""", note="archive paid orders: delete + insert in ONE statement")
show("select count(*) from orders", note="orders left")

print("\n== 7. FILTER, window functions and conditional aggregation")
show("""select count(*) as all_rows, count(*) filter (where status = 'open') as open_rows, coalesce(sum(amount) filter (where status = 'open'), 0) as open_amount
        from orders""", note="count(*) filter (where ...)")
c.execute("create table sale(day int, amount int)")
c.execute("insert into sale values (1,10),(2,20),(3,5),(4,40)")
show("select day, amount, sum(amount) over (order by day) as running_total, amount - lag(amount) over (order by day) as change from sale order by day", note="running total and change from the previous day")

print("\n== 8. Time: timestamptz stores an instant (UTC); display depends on the session time zone")
c.execute("set time zone 'UTC'")
c.execute("create table log(at timestamptz)")
c.execute("insert into log values ('2024-03-10 12:00:00+00')")
show("select at from log", note="session in UTC")
c.execute("set time zone 'Asia/Kolkata'")
show("select at from log", note="same instant, session in Asia/Kolkata")
c.close(); srv.cleanup()
