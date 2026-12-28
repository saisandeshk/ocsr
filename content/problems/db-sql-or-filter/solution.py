SELECT time, destination, seats
FROM trains
WHERE (destination = 'Bergen' OR destination = 'Voss') AND seats > 0
ORDER BY time;
