-- Relational reduction of the "Wow Stylish Salon" E-R design (see the notes, Module 05).
-- SQLite syntax; run:  sqlite3 salon.db < salon_schema.sql
PRAGMA foreign_keys = ON;

CREATE TABLE salon (                       -- strong entity; composite attribute `address` flattened;
    salon_id   INTEGER PRIMARY KEY,
    name       TEXT NOT NULL,
    street     TEXT, area TEXT, pincode TEXT,
    phone      TEXT,
    manager_id INTEGER NOT NULL UNIQUE     -- relationship `manages`: 1-1, total on salon -> merged here
        REFERENCES employee(emp_id) DEFERRABLE INITIALLY DEFERRED
);
CREATE TABLE employee (                    -- relationship `works_at`: many-to-one, total on employee -> merged here
    emp_id     INTEGER PRIMARY KEY,
    name       TEXT NOT NULL,
    phone      TEXT,
    hire_date  TEXT,
    salon_id   INTEGER NOT NULL REFERENCES salon(salon_id) DEFERRABLE INITIALLY DEFERRED
);
CREATE TABLE salon_hours (                 -- multivalued composite attribute {working_hours(day, open, close)}
    salon_id   INTEGER REFERENCES salon(salon_id),
    day        TEXT,
    open_time  TEXT, close_time TEXT,
    PRIMARY KEY (salon_id, day)
);
CREATE TABLE client  (client_id  INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT, email TEXT);
CREATE TABLE service (service_id INTEGER PRIMARY KEY, name TEXT NOT NULL, base_price NUMERIC);
CREATE TABLE product (product_id INTEGER PRIMARY KEY, name TEXT NOT NULL);

CREATE TABLE offers (                      -- many-to-many salon <-> service (not every salon offers every service)
    salon_id INTEGER REFERENCES salon(salon_id), service_id INTEGER REFERENCES service(service_id),
    price NUMERIC, PRIMARY KEY (salon_id, service_id));
CREATE TABLE sells (                       -- many-to-many salon <-> product
    salon_id INTEGER REFERENCES salon(salon_id), product_id INTEGER REFERENCES product(product_id),
    price NUMERIC, PRIMARY KEY (salon_id, product_id));
CREATE TABLE provides (                    -- many-to-many employee <-> service, at most 2 services per employee
    emp_id INTEGER REFERENCES employee(emp_id), service_id INTEGER REFERENCES service(service_id),
    PRIMARY KEY (emp_id, service_id));
CREATE TRIGGER max_two_services BEFORE INSERT ON provides
WHEN (SELECT COUNT(*) FROM provides WHERE emp_id = NEW.emp_id) >= 2
BEGIN SELECT RAISE(ABORT, 'an employee can provide at most 2 services'); END;

CREATE TABLE receives (                    -- ternary relationship: the history of services taken by clients
    client_id  INTEGER REFERENCES client(client_id),
    emp_id     INTEGER REFERENCES employee(emp_id),
    service_id INTEGER REFERENCES service(service_id),
    visit_time TEXT,
    amount_paid NUMERIC,
    PRIMARY KEY (client_id, emp_id, service_id, visit_time));
