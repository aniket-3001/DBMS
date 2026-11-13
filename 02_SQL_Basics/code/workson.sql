-- WorksOn database from "SQLPracticeQuestions" (small made-up instance so that every query returns rows).
DROP TABLE IF EXISTS workson; DROP TABLE IF EXISTS proj; DROP TABLE IF EXISTS emp; DROP TABLE IF EXISTS dept;
CREATE TABLE dept   (dno TEXT PRIMARY KEY, dname TEXT, mgreno TEXT);
CREATE TABLE emp    (eno TEXT PRIMARY KEY, ename TEXT, bdate TEXT, title TEXT, salary INTEGER, dno TEXT REFERENCES dept);
CREATE TABLE proj   (pno TEXT PRIMARY KEY, pname TEXT, budget INTEGER, dno TEXT REFERENCES dept);
CREATE TABLE workson(eno TEXT REFERENCES emp, pno TEXT REFERENCES proj, resp TEXT, hours INTEGER, PRIMARY KEY (eno, pno));
INSERT INTO dept VALUES ('D1','Management','E2'),('D2','Consulting','E5'),('D3','Accounting','E6'),('D4','Development','E8');
INSERT INTO emp VALUES ('E1','J. Doe','1975-01-05','EE',30000,'D3'),('E2','M. Smith','1966-06-04','SA',50000,'D1'),
  ('E3','A. Lee','1977-07-05','ME',40000,'D2'),('E4','J. Miller','1962-09-01','PR',20000,'D3'),
  ('E5','B. Casey','1971-12-25','SA',50000,'D2'),('E6','L. Chu','1965-11-30','EE',30000,'D3'),
  ('E7','R. Davis','1977-09-08','EE',40000,'D1'),('E8','J. Jones','1972-10-11','SA',50000,'D1');
INSERT INTO proj VALUES ('P1','Instruments',150000,'D1'),('P2','DB Develop',135000,'D2'),
  ('P3','Budget',250000,'D3'),('P4','Maintenance',120000,'D2'),('P5','CAD/CAM',90000,'D2');
INSERT INTO workson VALUES ('E1','P1','Manager',12),('E2','P1','Analyst',24),('E2','P2','Analyst',6),('E3','P2','Manager',6),
  ('E3','P4','Manager',9),('E4','P3','Manager',8),('E5','P3','Analyst',5),('E5','P4','Manager',10),('E6','P4','Manager',48),
  ('E7','P5','Manager',8),('E8','P4','Manager',36);
