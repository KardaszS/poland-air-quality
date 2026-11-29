-- Question: How many days per year does each city exceed the EU daily PM10 limit (50 µg/m³)?
-- The EU allows at most 35 such days per year.

SELECT
    city,
    EXTRACT(YEAR FROM day)::int AS year,
    COUNT(*) AS n_days,
    SUM(CASE WHEN pm10_mean > 50 THEN 1 ELSE 0 END) AS exceedance_days,
    SUM(CASE WHEN pm10_mean > 50 THEN 1 ELSE 0 END) > 35 AS over_eu_limit
FROM city_daily
GROUP BY city, year
ORDER BY city, year;
