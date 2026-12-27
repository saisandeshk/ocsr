-- @schema
CREATE TABLE addresses (
    id INTEGER PRIMARY KEY,
    street TEXT NOT NULL,
    extra TEXT,
    city TEXT NOT NULL
);
INSERT INTO addresses VALUES
    (1, 'Elm Road 4', '2nd floor', 'Oslo'),
    (2, 'Mill Lane 12', NULL, 'Bergen'),
    (3, 'Harbor Street 1', 'c/o Berg', 'Voss'),
    (4, 'Church Square 9', NULL, 'Oslo');
-- @query
-- Columns: label
