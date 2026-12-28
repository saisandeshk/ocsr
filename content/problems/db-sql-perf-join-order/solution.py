CREATE INDEX customers_by_country ON customers (country);
CREATE INDEX orders_by_customer ON orders (customer_id);

SELECT c.name, o.id AS order_id, o.cents
FROM customers AS c
JOIN orders AS o ON o.customer_id = c.id
WHERE c.country = 'Malta'
ORDER BY o.id;
