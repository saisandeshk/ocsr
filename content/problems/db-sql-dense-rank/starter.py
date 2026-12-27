-- @schema
CREATE TABLE offers (
    id INTEGER PRIMARY KEY,
    product TEXT NOT NULL,
    shop TEXT NOT NULL,
    cents INTEGER NOT NULL
);
INSERT INTO offers VALUES
    (1, 'Lamp', 'Vito', 2000),
    (2, 'Kettle', 'Pax', 1800),
    (3, 'Lamp', 'Nord', 2000),
    (4, 'Lamp', 'Zed', 2500),
    (5, 'Kettle', 'Nord', 1500),
    (6, 'Lamp', 'Pax', 2300),
    (7, 'Kettle', 'Vito', 1900),
    (8, 'Lamp', 'Kubo', 2000),
    (9, 'Kettle', 'Kubo', 1800);
-- @query
-- Columns: product, cents, shop
