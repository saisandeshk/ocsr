SELECT product, cents, shop
FROM (
    SELECT *, DENSE_RANK() OVER (PARTITION BY product ORDER BY cents) AS step
    FROM offers
)
WHERE step <= 2
ORDER BY product, cents, shop;
