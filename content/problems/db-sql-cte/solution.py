WITH sums AS (
    SELECT order_id, SUM(paid) AS paid
    FROM payments
    GROUP BY order_id
)
SELECT
    o.id AS order_id,
    o.amount,
    COALESCE(s.paid, 0) AS paid,
    o.amount - COALESCE(s.paid, 0) AS open
FROM orders o
LEFT JOIN sums s ON s.order_id = o.id
ORDER BY o.id;
