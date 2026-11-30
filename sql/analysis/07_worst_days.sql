-- Question: What were the 5 worst days (highest daily PM10) in each city in 2015–2025?
-- Temperature and wind show the weather on those days.


WITH ranked as(
    SELECT
        day,
        city,
        pm10_mean,
        t_mean,
        wind_mean,
        ROW_NUMBER() OVER (PARTITION BY city ORDER BY pm10_mean DESC) as rn
    FROM city_daily
)
SELECT
    day,
    city,
    pm10_mean,
    t_mean,
    wind_mean,
    rn
FROM ranked
WHERE rn <=5
ORDER BY city, rn;