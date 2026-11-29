-- Question: How does the annual PM10 mean change from year to year in each city?
-- change = this year's mean minus last year's mean (negative = cleaner air), in µg/m³ and in %.
-- Note: LAG takes the previous row, so for Bydgoszcz 2023 (no data for 2022) the change is against 2021.

WITH annual AS (
    SELECT
        EXTRACT(YEAR FROM day)::int AS year,
        city,
        AVG(pm10_mean) AS annual_mean
    FROM city_daily
    GROUP BY year, city
)
SELECT
    city,
    year,
    ROUND(annual_mean, 1) AS annual_mean,
    ROUND(LAG(annual_mean) OVER (PARTITION BY city ORDER BY year), 1) AS prev_mean,
    ROUND(annual_mean - LAG(annual_mean) OVER (PARTITION BY city ORDER BY year), 1) AS change,
    ROUND(
        (annual_mean - LAG(annual_mean) OVER (PARTITION BY city ORDER BY year))
        / LAG(annual_mean) OVER (PARTITION BY city ORDER BY year) * 100,
        1
    ) AS change_pct
FROM annual
ORDER BY city, year;