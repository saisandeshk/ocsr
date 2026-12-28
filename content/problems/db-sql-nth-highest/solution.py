SELECT
    l.name AS lot,
    (
        SELECT amount FROM bids WHERE lot_id = l.id
        ORDER BY amount DESC LIMIT 1 OFFSET 1
    ) AS price
FROM lots l
ORDER BY l.id;
