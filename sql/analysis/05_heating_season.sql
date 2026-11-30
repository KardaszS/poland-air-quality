-- Question: How much worse is PM10 in the heating season (October–March) than in the rest of the year?
-- ratio = heating-season mean / non-heating-season mean, for 2015–2025 combined.

WITH season_means AS (
    SELECT
        city,
        AVG(CASE WHEN EXTRACT(MONTH FROM day) IN (10, 11, 12, 1, 2, 3) THEN pm10_mean END) AS heating_mean,
        AVG(CASE WHEN EXTRACT(MONTH FROM day) NOT IN (10, 11, 12, 1, 2, 3) THEN pm10_mean END) AS non_heating_mean
    FROM city_daily
    GROUP BY city
)
SELECT
    city,
    ROUND(heating_mean, 1) AS heating_mean,
    ROUND(non_heating_mean, 1) AS non_heating_mean,
    ROUND(heating_mean / non_heating_mean, 1) AS ratio
FROM season_means
ORDER BY ratio DESC;