-- Question: Which cities have the worst air in each year?
-- Ranked by the annual mean of daily city PM10 means (1 = highest).

SELECT
    EXTRACT(YEAR FROM day)::int AS year,
    city,
    ROUND(AVG(pm10_mean), 1) AS annual_mean,
    RANK() OVER (
        PARTITION BY EXTRACT(YEAR FROM day)::int
        ORDER BY AVG(pm10_mean) DESC
    ) AS rank_in_year
FROM city_daily
GROUP BY year, city
ORDER BY year, rank_in_year;