-- @schema
CREATE TABLE speaks (
    id INTEGER PRIMARY KEY,
    person TEXT NOT NULL,
    language TEXT NOT NULL
);
INSERT INTO speaks VALUES
    (1, 'Youssef', 'Arabic'),
    (2, 'Bruno', 'French'),
    (3, 'Amina', 'French'),
    (4, 'Amina', 'Arabic'),
    (5, 'Bruno', 'French'),
    (6, 'Salma', 'Arabic'),
    (7, 'Youssef', 'German'),
    (8, 'Youssef', 'French'),
    (9, 'Salma', 'German');
-- @query
-- Columns: person
