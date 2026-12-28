-- @schema
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer INTEGER NOT NULL REFERENCES customers (id),
    day TEXT NOT NULL
);
CREATE INDEX orders_by_day ON orders (day, customer);
CREATE TABLE lines (
    purchase INTEGER NOT NULL REFERENCES orders (id),
    product INTEGER NOT NULL REFERENCES products (id),
    amount INTEGER NOT NULL,
    PRIMARY KEY (purchase, product)
);
CREATE TABLE payments (
    id INTEGER PRIMARY KEY,
    purchase INTEGER NOT NULL REFERENCES orders (id),
    paid TEXT
);
CREATE INDEX payments_by_purchase ON payments (purchase, paid);
-- @query
-- Columns: tbl, col
