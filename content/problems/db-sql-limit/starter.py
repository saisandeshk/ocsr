-- @schema
CREATE TABLE ideas (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    votes INTEGER NOT NULL
);
INSERT INTO ideas VALUES
    (1, 'Bike racks', 5),
    (2, 'Longer lunch', 12),
    (3, 'More plants', 7),
    (4, 'Quiet room', 6),
    (5, 'New chairs', 7),
    (6, 'Free fruit', 15),
    (7, 'Standing desks', 7),
    (8, 'Better coffee', 4);
-- @query
-- Columns: id, title, votes
