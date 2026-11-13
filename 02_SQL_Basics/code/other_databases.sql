-- Small instances of the other databases used in the Chapter 3 exercises
-- (insurance, bank, employee/company). Tables are prefixed to avoid clashes: ins_, bank_, emp_.

-- ===== Insurance database (Fig. 3.17) =====
DROP TABLE IF EXISTS participated; DROP TABLE IF EXISTS owns; DROP TABLE IF EXISTS accident; DROP TABLE IF EXISTS car; DROP TABLE IF EXISTS person;
CREATE TABLE person (driver_id TEXT PRIMARY KEY, name TEXT, address TEXT);
CREATE TABLE car (license_plate TEXT PRIMARY KEY, model TEXT, year INTEGER);
CREATE TABLE accident (report_number INTEGER PRIMARY KEY, year INTEGER, location TEXT);
CREATE TABLE owns (driver_id TEXT, license_plate TEXT, PRIMARY KEY (driver_id, license_plate));
CREATE TABLE participated (report_number INTEGER, license_plate TEXT, driver_id TEXT, damage_amount INTEGER, PRIMARY KEY (report_number, license_plate));
INSERT INTO person VALUES ('12345','A. Rao','Delhi'),('22222','B. Khan','Mumbai'),('33333','C. Das','Pune');
INSERT INTO car VALUES ('DL-1','Swift',2010),('DL-2','City',2010),('MH-1','Alto',2015),('PN-1','Polo',2012);
INSERT INTO accident VALUES (1,2017,'Delhi'),(2,2017,'Pune'),(3,2016,'Mumbai');
INSERT INTO owns VALUES ('12345','DL-1'),('12345','DL-2'),('22222','MH-1'),('33333','PN-1');
INSERT INTO participated VALUES (1,'DL-1','12345',800),(1,'MH-1','22222',500),(2,'PN-1','33333',900),(3,'DL-2','12345',300);

-- ===== Bank database (Fig. 3.18) =====
DROP TABLE IF EXISTS depositor; DROP TABLE IF EXISTS account; DROP TABLE IF EXISTS borrower; DROP TABLE IF EXISTS loan;
DROP TABLE IF EXISTS customer; DROP TABLE IF EXISTS branch;
CREATE TABLE branch (branch_name TEXT PRIMARY KEY, branch_city TEXT, assets INTEGER);
CREATE TABLE customer (ID TEXT PRIMARY KEY, customer_name TEXT, customer_street TEXT, customer_city TEXT);
CREATE TABLE loan (loan_number TEXT PRIMARY KEY, branch_name TEXT, amount INTEGER);
CREATE TABLE borrower (ID TEXT, loan_number TEXT, PRIMARY KEY (ID, loan_number));
CREATE TABLE account (account_number TEXT PRIMARY KEY, branch_name TEXT, balance INTEGER);
CREATE TABLE depositor (ID TEXT, account_number TEXT, PRIMARY KEY (ID, account_number));
INSERT INTO branch VALUES ('Downtown','Brooklyn',900000),('Perryridge','Horseneck',1700000),('Redwood','Palo Alto',2100000),('Round Hill','Horseneck',8000000);
INSERT INTO customer VALUES ('12345','Johnson','Alma','Palo Alto'),('23456','Smith','North','Rye'),('34567','Hayes','Main','Harrison'),
  ('45678','Jones','Main','Harrison'),('56789','Lindsay','Park','Pittsfield'),('67890','Curry','North','Rye');
INSERT INTO loan VALUES ('L-11','Round Hill',900),('L-14','Downtown',1500),('L-15','Perryridge',1500),('L-16','Perryridge',1300);
INSERT INTO borrower VALUES ('23456','L-11'),('67890','L-14'),('45678','L-15'),('34567','L-16'),('12345','L-11');
INSERT INTO account VALUES ('A-101','Downtown',500),('A-102','Perryridge',400),('A-201','Round Hill',900),('A-215','Redwood',700);
INSERT INTO depositor VALUES ('34567','A-101'),('45678','A-215'),('56789','A-102'),('12345','A-201'),('23456','A-201'),('67890','A-102');

-- ===== Employee database (Fig. 3.19) =====
DROP TABLE IF EXISTS manages; DROP TABLE IF EXISTS works; DROP TABLE IF EXISTS company; DROP TABLE IF EXISTS employee;
CREATE TABLE employee (ID TEXT PRIMARY KEY, person_name TEXT, street TEXT, city TEXT);
CREATE TABLE works (ID TEXT PRIMARY KEY, company_name TEXT, salary INTEGER);
CREATE TABLE company (company_name TEXT, city TEXT, PRIMARY KEY (company_name, city));
CREATE TABLE manages (ID TEXT PRIMARY KEY, manager_id TEXT);
INSERT INTO employee VALUES ('12345','Ann','Elm','Palo Alto'),('22222','Bob','Oak','Harrison'),('33333','Cal','Pine','Rye'),
  ('44444','Dee','Elm','Harrison'),('55555','Eli','Fir','Rye'),('66666','Fay','Ash','Harrison'),('77777','Gus','Elm','Rye');
INSERT INTO works VALUES ('12345','First Bank Corporation',9000),('22222','First Bank Corporation',60000),('33333','Small Bank Corporation',8000),
  ('44444','Small Bank Corporation',9500),('55555','Mid Corporation',40000),('66666','Mid Corporation',15000),('77777','First Bank Corporation',95000);
INSERT INTO company VALUES ('First Bank Corporation','Harrison'),('First Bank Corporation','Rye'),('Small Bank Corporation','Harrison'),
  ('Small Bank Corporation','Rye'),('Mid Corporation','Rye');
INSERT INTO manages VALUES ('12345','22222'),('33333','44444'),('55555','66666'),('44444','77777'),('22222','77777'),('66666','77777');
