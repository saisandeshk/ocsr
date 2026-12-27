-- @schema
CREATE TABLE plots (
    id INTEGER PRIMARY KEY,
    crop TEXT NOT NULL,
    length INTEGER NOT NULL,
    width INTEGER NOT NULL
);
INSERT INTO plots VALUES
    (1, 'Beans', 6, 4),
    (2, 'Potatoes', 12, 5),
    (3, 'Herbs', 2, 3),
    (4, 'Potatoes', 12, 5);
-- @query
-- Columns: id, crop, length, width, area
