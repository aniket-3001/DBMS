"""Accessing SQL from a programming language (Python DB-API, the analogue of JDBC) and SQL injection.
Run:  python3 python_dbapi_and_injection.py      (needs university.sql in the same folder)"""
import sqlite3, pathlib
here = pathlib.Path(__file__).parent
conn = sqlite3.connect(":memory:")                       # 1. open a connection
conn.executescript((here / "university.sql").read_text())
cur = conn.cursor()                                      # 2. create a "statement" object (cursor)

# 3. update, then query and fetch results row by row (executeUpdate / executeQuery / rs.next())
cur.execute("insert into instructor values ('77987', 'Kim2', 'Physics', 98000)")
for dept, avg_salary in cur.execute("select dept_name, avg(salary) from instructor group by dept_name order by 1"):
    print(f"{dept:12s} {avg_salary:10.1f}")

# 4. SQL injection: NEVER build a query by concatenating user input
user_input = "X' or 'Y' = 'Y"                             # a malicious "name"
unsafe = "select name from instructor where name = '" + user_input + "'"
print("\nUNSAFE query text :", unsafe)
print("rows returned     :", len(cur.execute(unsafe).fetchall()), "(every instructor!)")

# 5. the prepared / parameterised version treats the input purely as a VALUE
safe_rows = cur.execute("select name from instructor where name = ?", (user_input,)).fetchall()
print("PARAMETERISED rows:", len(safe_rows), "(none: no instructor has that literal name)")

# 6. transaction control: autocommit off, then commit or rollback explicitly
cur.execute("update instructor set salary = salary + 1000 where ID = '10101'")
conn.rollback()                                           # undo
print("\nsalary of 10101 after rollback:", cur.execute("select salary from instructor where ID='10101'").fetchone()[0])

# 7. metadata: names and types of the columns of a result
cur.execute("select * from instructor")
print("result columns    :", [d[0] for d in cur.description])
