SELECT name AS drink, cents / 100.0 AS price, ml / 1000.0 AS liters
FROM drinks
ORDER BY name;
