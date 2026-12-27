-- @schema
CREATE TABLE payments (
    id INTEGER PRIMARY KEY,
    paid_at TEXT NOT NULL,
    cents INTEGER NOT NULL
);
INSERT INTO payments VALUES
    (1, '2026-02-28 19:20', 600),
    (2, '2026-03-01 00:00', 450),
    (3, '2026-03-17 12:05', 200),
    (4, '2026-03-30 23:59', 350),
    (5, '2026-03-31 08:15', 900),
    (6, '2026-03-31 23:59', 150),
    (7, '2026-04-01 00:00', 700);
-- @query
-- Columns: id, paid_at, cents
