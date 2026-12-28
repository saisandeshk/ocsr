SELECT customer, COUNT(*) AS orders, SUM(amount) AS total
FROM orders
WHERE status = 'paid'
GROUP BY customer
HAVING COUNT(*) >= 2 AND SUM(amount) >= 100
ORDER BY total DESC, customer;
