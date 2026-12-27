-- @schema
CREATE TABLE ratings (
    dish TEXT NOT NULL,
    stars INTEGER NOT NULL,
    votes INTEGER NOT NULL,
    PRIMARY KEY (dish, stars)
);
INSERT INTO ratings VALUES
    ('Soup', 5, 8),
    ('Soup', 4, 1),
    ('Soup', 1, 1),
    ('Pizza', 5, 2),
    ('Pizza', 3, 2),
    ('Pizza', 1, 4),
    ('Salad', 4, 3),
    ('Stew', 5, 0);
-- @query
-- Columns: dish, votes, stars
