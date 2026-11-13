-- Advanced SQL examples, written for SQLite (standard SQL where possible; trigger syntax differs between systems).
-- Load university.sql first:  sqlite3 :memory: ".read university.sql" ".read advanced_sql_examples.sql"

-- ===== 1. Recursive query: transitive closure of a prerequisite chain =====
CREATE TABLE prereq_demo (course_id TEXT, prereq_id TEXT);
INSERT INTO prereq_demo VALUES ('CS-601','CS-501'),('CS-501','CS-401'),('CS-401','CS-301'),('CS-301','CS-201'),('CS-201','CS-101'),
                               ('MA-301','MA-201'),('MA-201','MA-101');
WITH RECURSIVE rec_prereq(course_id, prereq_id) AS (
    SELECT course_id, prereq_id FROM prereq_demo
    UNION
    SELECT rec_prereq.course_id, prereq_demo.prereq_id
    FROM   rec_prereq, prereq_demo
    WHERE  rec_prereq.prereq_id = prereq_demo.course_id)
SELECT * FROM rec_prereq WHERE course_id = 'CS-601' ORDER BY prereq_id;

-- ===== 2. Ranking (GPA computed as in Module 03) =====
CREATE VIEW student_gpa(ID, GPA) AS
SELECT ID, SUM(credits*points)/SUM(credits) FROM takes NATURAL JOIN course NATURAL JOIN grade_points GROUP BY ID;
SELECT ID, ROUND(GPA,2) AS GPA,
       RANK()       OVER (ORDER BY GPA DESC) AS s_rank,
       DENSE_RANK() OVER (ORDER BY GPA DESC) AS dense_rank
FROM   student_gpa ORDER BY s_rank, ID;

-- ===== 3. Windowing: moving average and running balance =====
CREATE TABLE sales_by_day (day INTEGER, value INTEGER);
INSERT INTO sales_by_day VALUES (1,10),(2,40),(3,20),(4,50),(5,30);
SELECT day, value, AVG(value) OVER (ORDER BY day ROWS BETWEEN 1 PRECEDING AND 1 FOLLOWING) AS moving_avg
FROM   sales_by_day;
CREATE TABLE txn (account_number TEXT, t INTEGER, value INTEGER);
INSERT INTO txn VALUES ('A',1,100),('A',2,-30),('A',3,50),('B',1,200),('B',2,-250);
SELECT account_number, t, value,
       SUM(value) OVER (PARTITION BY account_number ORDER BY t ROWS UNBOUNDED PRECEDING) AS balance
FROM   txn ORDER BY account_number, t;

-- ===== 4. Trigger: keep student.tot_cred up to date when a grade is first assigned =====
CREATE TRIGGER credits_earned AFTER UPDATE OF grade ON takes
FOR EACH ROW
WHEN NEW.grade <> 'F' AND NEW.grade IS NOT NULL AND (OLD.grade = 'F' OR OLD.grade IS NULL)
BEGIN
    UPDATE student
    SET    tot_cred = tot_cred + (SELECT credits FROM course WHERE course.course_id = NEW.course_id)
    WHERE  student.ID = NEW.ID;
END;
SELECT tot_cred AS before_update FROM student WHERE ID = '98988';
UPDATE takes SET grade = 'A' WHERE ID = '98988' AND course_id = 'BIO-301';
SELECT tot_cred AS after_update FROM student WHERE ID = '98988';
