CREATE TABLE totals (
    shop TEXT PRIMARY KEY,
    sales INTEGER NOT NULL,
    cents INTEGER NOT NULL
);

INSERT INTO totals
SELECT shop, COUNT(*), SUM(cents) FROM sales GROUP BY shop;

CREATE TRIGGER count_along AFTER INSERT ON sales
BEGIN
    INSERT INTO totals VALUES (NEW.shop, 1, NEW.cents)
    ON CONFLICT (shop) DO UPDATE SET sales = sales + 1, cents = cents + excluded.cents;
END;

SELECT shop, sales, cents FROM totals ORDER BY shop;
