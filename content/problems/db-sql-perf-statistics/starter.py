-- @schema
CREATE TABLE rides (
    id INTEGER PRIMARY KEY,
    bike INTEGER NOT NULL,
    station TEXT NOT NULL,
    coupon TEXT
);
INSERT INTO rides VALUES
    (1, 7, 'Harbor', NULL),
    (2, 3, 'Harbor', 'SPRING'),
    (3, 9, 'Museum', NULL),
    (4, 7, 'Harbor', NULL),
    (5, 4, 'Harbor', NULL),
    (6, 3, 'Station', NULL),
    (7, 8, 'Harbor', 'SPRING'),
    (8, 7, 'Harbor', NULL),
    (9, 9, 'Museum', NULL),
    (10, 4, 'Harbor', 'FRIEND'),
    (11, 3, 'Museum', NULL),
    (12, 7, 'Harbor', NULL);
-- @query
-- Columns: name, different, per_value
