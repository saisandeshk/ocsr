SELECT id, district, rent
FROM flats f
WHERE rent < (SELECT AVG(rent) FROM flats WHERE district = f.district)
ORDER BY id;
