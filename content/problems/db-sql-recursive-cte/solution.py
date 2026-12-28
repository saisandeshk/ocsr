WITH RECURSIVE needed(part, pieces) AS (
    SELECT part, pieces
    FROM parts
    WHERE whole = 'Bicycle'
    UNION ALL
    SELECT p.part, n.pieces * p.pieces
    FROM needed n
    JOIN parts p ON p.whole = n.part
)
SELECT part, SUM(pieces) AS pieces
FROM needed
GROUP BY part
ORDER BY part;
