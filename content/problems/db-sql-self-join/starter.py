-- @schema
CREATE TABLE meetings (
    id INTEGER PRIMARY KEY,
    room TEXT NOT NULL,
    begins TEXT NOT NULL,
    ends TEXT NOT NULL
);
INSERT INTO meetings VALUES
    (1, 'Red', '09:00', '10:00'),
    (2, 'Red', '09:30', '11:00'),
    (3, 'Red', '11:00', '12:00'),
    (4, 'Green', '09:30', '10:30'),
    (5, 'Red', '08:00', '11:30');
-- @query
-- Columns: room, meeting, other
