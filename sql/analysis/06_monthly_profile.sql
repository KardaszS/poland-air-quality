-- Question: What does a typical year look like month by month in each city?
-- Mean of daily city PM10 means for each calendar month, all years 2015–2025 combined.

SELECT
    EXTRACT(MONTH FROM day)::int as month,
    city,
    ROUND(AVG(pm10_mean),1) as monthly_mean,
    COUNT(*) as n_days
FROM city_daily
GROUP BY month,city
ORDER BY city, month;
