-- University database used throughout the SQL modules (a small version of the textbook's sample data).
-- Load with:  sqlite3 university.db < university.sql
PRAGMA foreign_keys = OFF;
DROP TABLE IF EXISTS prereq; DROP TABLE IF EXISTS advisor; DROP TABLE IF EXISTS takes; DROP TABLE IF EXISTS teaches;
DROP TABLE IF EXISTS student; DROP TABLE IF EXISTS section; DROP TABLE IF EXISTS instructor; DROP TABLE IF EXISTS course;
DROP TABLE IF EXISTS time_slot; DROP TABLE IF EXISTS classroom; DROP TABLE IF EXISTS department;

CREATE TABLE department (dept_name varchar(20), building varchar(15), budget numeric(12,2), PRIMARY KEY (dept_name));
CREATE TABLE classroom  (building varchar(15), room_number varchar(7), capacity numeric(4,0), PRIMARY KEY (building, room_number));
CREATE TABLE course     (course_id varchar(8), title varchar(50), dept_name varchar(20), credits numeric(2,0),
                         PRIMARY KEY (course_id), FOREIGN KEY (dept_name) REFERENCES department);
CREATE TABLE instructor (ID varchar(5), name varchar(20) NOT NULL, dept_name varchar(20), salary numeric(8,2),
                         PRIMARY KEY (ID), FOREIGN KEY (dept_name) REFERENCES department);
CREATE TABLE time_slot  (time_slot_id varchar(4), day varchar(1), start_time varchar(5), end_time varchar(5),
                         PRIMARY KEY (time_slot_id, day, start_time));
CREATE TABLE section    (course_id varchar(8), sec_id varchar(8), semester varchar(6), year numeric(4,0),
                         building varchar(15), room_number varchar(7), time_slot_id varchar(4),
                         PRIMARY KEY (course_id, sec_id, semester, year),
                         FOREIGN KEY (course_id) REFERENCES course);
CREATE TABLE teaches    (ID varchar(5), course_id varchar(8), sec_id varchar(8), semester varchar(6), year numeric(4,0),
                         PRIMARY KEY (ID, course_id, sec_id, semester, year),
                         FOREIGN KEY (course_id, sec_id, semester, year) REFERENCES section,
                         FOREIGN KEY (ID) REFERENCES instructor);
CREATE TABLE student    (ID varchar(5), name varchar(20) NOT NULL, dept_name varchar(20), tot_cred numeric(3,0),
                         PRIMARY KEY (ID), FOREIGN KEY (dept_name) REFERENCES department);
CREATE TABLE takes      (ID varchar(5), course_id varchar(8), sec_id varchar(8), semester varchar(6), year numeric(4,0), grade varchar(2),
                         PRIMARY KEY (ID, course_id, sec_id, semester, year),
                         FOREIGN KEY (course_id, sec_id, semester, year) REFERENCES section,
                         FOREIGN KEY (ID) REFERENCES student);
CREATE TABLE advisor    (s_id varchar(5), i_id varchar(5), PRIMARY KEY (s_id),
                         FOREIGN KEY (i_id) REFERENCES instructor, FOREIGN KEY (s_id) REFERENCES student);
CREATE TABLE prereq     (course_id varchar(8), prereq_id varchar(8), PRIMARY KEY (course_id, prereq_id));

INSERT INTO department VALUES ('Biology','Watson',90000),('Comp. Sci.','Taylor',100000),('Elec. Eng.','Taylor',85000),
  ('Finance','Painter',120000),('History','Painter',50000),('Music','Packard',80000),('Physics','Watson',70000);
INSERT INTO course VALUES ('BIO-101','Intro. to Biology','Biology',4),('BIO-301','Genetics','Biology',4),
  ('BIO-399','Computational Biology','Biology',3),('CS-101','Intro. to Computer Science','Comp. Sci.',4),
  ('CS-190','Game Design','Comp. Sci.',4),('CS-315','Robotics','Comp. Sci.',3),('CS-319','Image Processing','Comp. Sci.',3),
  ('CS-347','Database System Concepts','Comp. Sci.',3),('EE-181','Intro. to Digital Systems','Elec. Eng.',3),
  ('FIN-201','Investment Banking','Finance',3),('HIS-351','World History','History',3),
  ('MU-199','Music Video Production','Music',3),('PHY-101','Physical Principles','Physics',4);
INSERT INTO instructor VALUES ('10101','Srinivasan','Comp. Sci.',65000),('12121','Wu','Finance',90000),('15151','Mozart','Music',40000),
  ('22222','Einstein','Physics',95000),('32343','El Said','History',60000),('33456','Gold','Physics',87000),
  ('45565','Katz','Comp. Sci.',75000),('58583','Califieri','History',62000),('76543','Singh','Finance',80000),
  ('76766','Crick','Biology',72000),('83821','Brandt','Comp. Sci.',92000),('98345','Kim','Elec. Eng.',80000);
INSERT INTO section VALUES ('BIO-101','1','Summer',2017,'Painter','514','B'),('BIO-301','1','Summer',2018,'Painter','514','A'),
  ('CS-101','1','Fall',2017,'Packard','101','H'),('CS-101','1','Spring',2018,'Packard','101','F'),
  ('CS-190','1','Spring',2017,'Taylor','3128','E'),('CS-190','2','Spring',2017,'Taylor','3128','A'),
  ('CS-315','1','Spring',2018,'Watson','120','D'),('CS-319','1','Spring',2018,'Watson','100','B'),
  ('CS-319','2','Spring',2018,'Taylor','3128','C'),('CS-347','1','Fall',2017,'Taylor','3128','A'),
  ('EE-181','1','Spring',2017,'Taylor','3128','C'),('FIN-201','1','Spring',2018,'Packard','101','B'),
  ('HIS-351','1','Spring',2018,'Painter','514','C'),('MU-199','1','Spring',2018,'Packard','101','D'),
  ('PHY-101','1','Fall',2017,'Watson','100','A');
INSERT INTO teaches VALUES ('10101','CS-101','1','Fall',2017),('10101','CS-315','1','Spring',2018),('10101','CS-347','1','Fall',2017),
  ('12121','FIN-201','1','Spring',2018),('15151','MU-199','1','Spring',2018),('22222','PHY-101','1','Fall',2017),
  ('32343','HIS-351','1','Spring',2018),('45565','CS-101','1','Spring',2018),('45565','CS-319','1','Spring',2018),
  ('76766','BIO-101','1','Summer',2017),('76766','BIO-301','1','Summer',2018),('83821','CS-190','1','Spring',2017),
  ('83821','CS-190','2','Spring',2017),('83821','CS-319','2','Spring',2018),('98345','EE-181','1','Spring',2017);
INSERT INTO student VALUES ('00128','Zhang','Comp. Sci.',102),('12345','Shankar','Comp. Sci.',32),('19991','Brandt','History',80),
  ('23121','Chavez','Finance',110),('44553','Peltier','Physics',56),('45678','Levy','Physics',46),('54321','Williams','Comp. Sci.',54),
  ('55739','Sanchez','Music',38),('70557','Snow','Physics',0),('76543','Brown','Comp. Sci.',58),('76653','Aoi','Elec. Eng.',60),
  ('98765','Bourikas','Elec. Eng.',98),('98988','Tanaka','Biology',120);
INSERT INTO takes VALUES ('00128','CS-101','1','Fall',2017,'A'),('00128','CS-347','1','Fall',2017,'A-'),('12345','CS-101','1','Fall',2017,'C'),
  ('12345','CS-190','2','Spring',2017,'A'),('12345','CS-315','1','Spring',2018,'A'),('12345','CS-347','1','Fall',2017,'A'),
  ('19991','HIS-351','1','Spring',2018,'B'),('23121','FIN-201','1','Spring',2018,'C+'),('44553','PHY-101','1','Fall',2017,'B-'),
  ('45678','CS-101','1','Fall',2017,'F'),('45678','CS-101','1','Spring',2018,'B+'),('45678','CS-319','1','Spring',2018,'B'),
  ('54321','CS-101','1','Fall',2017,'A-'),('54321','CS-190','2','Spring',2017,'B+'),('55739','MU-199','1','Spring',2018,'A-'),
  ('76543','CS-101','1','Fall',2017,'A'),('76543','CS-319','2','Spring',2018,'A'),('76653','EE-181','1','Spring',2017,'C'),
  ('98765','CS-101','1','Fall',2017,'C-'),('98765','CS-315','1','Spring',2018,'B'),('98988','BIO-101','1','Summer',2017,'A'),
  ('98988','BIO-301','1','Summer',2018,NULL);
INSERT INTO advisor VALUES ('00128','45565'),('12345','10101'),('23121','76543'),('44553','22222'),('45678','22222'),
  ('76543','45565'),('76653','98345'),('98765','98345'),('98988','76766');
INSERT INTO prereq VALUES ('BIO-301','BIO-101'),('BIO-399','BIO-101'),('CS-190','CS-101'),('CS-315','CS-101'),
  ('CS-319','CS-101'),('CS-347','CS-101'),('EE-181','PHY-101');
-- helper tables used by some exercises
CREATE TABLE grade_points (grade varchar(2), points numeric(3,1));
INSERT INTO grade_points VALUES ('A',4.0),('A-',3.7),('B+',3.3),('B',3.0),('B-',2.7),('C+',2.3),('C',2.0),('C-',1.7),('D',1.0),('F',0.0);
CREATE TABLE marks (ID varchar(5), score numeric(3,0));
INSERT INTO marks VALUES ('00128',92),('12345',55),('19991',71),('23121',38),('44553',64),('45678',80),('54321',45),('55739',79);
