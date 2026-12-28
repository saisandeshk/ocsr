-- @schema
CREATE TABLE shelters (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE animals (
    id INTEGER PRIMARY KEY,
    shelter_id INTEGER NOT NULL,
    name TEXT
);
INSERT INTO shelters VALUES
    (1, 'Riverside'), (2, 'Hilltop'), (3, 'Lakeside'), (4, 'Forest');
INSERT INTO animals VALUES
    (1, 2, 'Rex'),
    (2, 1, 'Bella'),
    (3, 1, NULL),
    (4, 2, 'Mimi'),
    (5, 1, 'Otto'),
    (6, 4, NULL);
-- @query
-- Columns: shelter, animals
