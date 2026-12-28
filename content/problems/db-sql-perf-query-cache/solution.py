INSERT INTO cache (product_id, price, version)
SELECT product_id, price, version FROM messages WHERE true
ON CONFLICT (product_id) DO UPDATE
SET price = excluded.price, version = excluded.version
WHERE excluded.version > cache.version;

SELECT product_id, price, version
FROM cache
ORDER BY product_id;
