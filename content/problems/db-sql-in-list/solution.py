SELECT guest, block, seat
FROM tickets
WHERE (block, seat) IN (VALUES ('A', 4), ('B', 9), ('C', 1))
ORDER BY block;
