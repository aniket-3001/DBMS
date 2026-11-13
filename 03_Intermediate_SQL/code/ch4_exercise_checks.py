"""Re-runs the key Chapter 4 queries from the notes against SQLite (python3 ch4_exercise_checks.py).
Needs university.sql in the same folder. Prints the results that appear in the PDF."""
import sqlite3, pathlib
here = pathlib.Path(__file__).parent
con = sqlite3.connect(":memory:"); con.executescript((here / "university.sql").read_text())
def show(label, sql): print(f"{label}: {con.execute(sql).fetchall()}")
show("4.2a outer-join count", "select ID, count(sec_id) as Number_of_sections from instructor natural left outer join teaches group by ID")
show("4.2b scalar subquery", "select ID, (select count(*) from teaches T where T.ID = I.ID) as Number_of_sections from instructor I")
show("4.2d dept counts", "select dept_name, count(ID) from department natural left outer join instructor group by dept_name")
a1 = set(con.execute("select * from student natural left outer join takes").fetchall())
a2 = set(con.execute("select * from student natural join takes union select ID, name, dept_name, tot_cred, null, null, null, null, null from student S1 where not exists (select ID from takes T1 where T1.ID = S1.ID)").fetchall())
print("4.3a rewrite equals outer join:", a1 == a2)
m = sqlite3.connect(":memory:")
m.executescript("""create table instructor(ID,name,dept_name,salary); create table teaches(ID,course_id,sec_id,semester,year);
create table section(course_id,sec_id,semester,year); create table course(course_id,title,dept_name,credits);
insert into instructor values (12345,'Gauss','Physics',10000); insert into teaches values (12345,'EE321',1,'Spring',2017);
insert into section values ('EE321',1,'Spring',2017); insert into course values ('EE321','Magnetism','Elec. Eng.',6);""")
print("4.5a natural join loses the row:", m.execute("select name,title from instructor natural join teaches natural join section natural join course").fetchall())
print("4.5a correct:", m.execute("select name,title from instructor natural join teaches natural join section join course using (course_id)").fetchall())
