-- @schema
CREATE TABLE results (
    id INTEGER PRIMARY KEY,
    event TEXT NOT NULL,
    athlete TEXT NOT NULL,
    seconds REAL NOT NULL
);
INSERT INTO results VALUES
    (1, '100 m', 'Diaz', 10.4),
    (2, '100 m', 'Bek', 10.1),
    (3, '100 m', 'Cho', 10.3),
    (4, '100 m', 'Adu', 10.1),
    (5, '200 m', 'Gil', 20.9),
    (6, '200 m', 'Cho', 21.0),
    (7, '200 m', 'Fry', 20.9),
    (8, '200 m', 'Adu', 20.5),
    (9, '200 m', 'Eze', 20.9);
-- @query
-- Columns: event, place, athlete, seconds
