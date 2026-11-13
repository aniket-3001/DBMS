-- SQL equivalents of the six relational-algebra exercises on the Pubs database.
-- Set semantics are obtained with DISTINCT / EXCEPT.

-- Ex.1  How many tuples does  pi_book_title(book)  return?
SELECT COUNT(*) AS ex1_tuples FROM (SELECT DISTINCT book_title FROM book);

-- Ex.2  |pi_author_id(author) - pi_editor(book)|   (authors who are not book editors)
SELECT COUNT(*) AS ex2_count FROM (SELECT author_id FROM author EXCEPT SELECT editor FROM book WHERE editor IS NOT NULL);

-- Ex.3  pi_first_name,last_name( author |x|_{author_id = editor} book )   (authors who are editors)
SELECT DISTINCT first_name, last_name FROM author JOIN book ON author.author_id = book.editor ORDER BY last_name;

-- Ex.4  authors who are NOT editors
SELECT first_name, last_name FROM author
WHERE author_id IN (SELECT author_id FROM author EXCEPT SELECT editor FROM book WHERE editor IS NOT NULL) ORDER BY last_name;

-- Ex.5  authors with at least one publication
SELECT DISTINCT first_name, last_name FROM author NATURAL JOIN author_pub ORDER BY last_name;

-- Ex.6  number of tuples of  author |x|_{author_id = editor} book   (NOT 11 as the printed key says)
SELECT COUNT(*) AS ex6_tuples FROM author JOIN book ON author.author_id = book.editor;

-- Ex.7  authors that authored a pub that was published in July
SELECT DISTINCT first_name, last_name
FROM author NATURAL JOIN author_pub NATURAL JOIN (SELECT * FROM book WHERE month = 'July') AS july_books NATURAL JOIN pub
ORDER BY last_name;
