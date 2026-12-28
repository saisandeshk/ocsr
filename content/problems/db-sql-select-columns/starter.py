-- @schema
CREATE TABLE drinks (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    cents INTEGER NOT NULL,
    cost_cents INTEGER NOT NULL,
    ml INTEGER NOT NULL
);
INSERT INTO drinks VALUES
    (1, 'Flat white', 350, 90, 160),
    (2, 'Espresso', 190, 45, 40),
    (3, 'Water', 50, 0, 200),
    (4, 'Iced tea', 400, 70, 330);
-- @query
-- Columns: drink, price, liters
