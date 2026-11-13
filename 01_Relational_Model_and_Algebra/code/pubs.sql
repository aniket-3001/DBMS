-- Pubs database from the Relational Algebra exercises.
-- Run with:  sqlite3 pubs.db < pubs.sql      (or any SQL engine; plain SQL)
-- NOTE: month/year in `book` are kept exactly as in the exercise sheet.

DROP TABLE IF EXISTS author_pub; DROP TABLE IF EXISTS pub; DROP TABLE IF EXISTS book; DROP TABLE IF EXISTS author;

CREATE TABLE author     (author_id INTEGER PRIMARY KEY, first_name TEXT, last_name TEXT);
CREATE TABLE book       (book_id INTEGER PRIMARY KEY, book_title TEXT, month TEXT, year INTEGER,
                         editor INTEGER REFERENCES author(author_id));
CREATE TABLE pub        (pub_id INTEGER PRIMARY KEY, title TEXT, book_id INTEGER REFERENCES book(book_id));
CREATE TABLE author_pub (author_id INTEGER REFERENCES author(author_id),
                         pub_id INTEGER REFERENCES pub(pub_id),
                         author_position INTEGER,
                         PRIMARY KEY (author_id, pub_id));

INSERT INTO author VALUES (1,'John','McCarthy'),(2,'Dennis','Ritchie'),(3,'Ken','Thompson'),
  (4,'Claude','Shannon'),(5,'Alan','Turing'),(6,'Alonzo','Church'),(7,'Perry','White'),
  (8,'Moshe','Vardi'),(9,'Roy','Batty');

INSERT INTO book VALUES (1,'CACM','April',1960,8),(2,'CACM','July',1974,8),(3,'BST','July',1948,2),
  (4,'LMS','November',1936,7),(5,'Mind','October',1950,NULL),(6,'AMS','Month',1941,NULL),
  (7,'AAAI','July',2012,9),(8,'NIPS','July',2012,9);

INSERT INTO pub VALUES (1,'LISP',1),(2,'Unix',2),(3,'Info Theory',3),(4,'Turing Machines',4),
  (5,'Turing Test',5),(6,'Lambda Calculus',6);

INSERT INTO author_pub VALUES (1,1,1),(2,2,1),(3,2,2),(4,3,1),(5,4,1),(5,5,1),(6,6,1);
