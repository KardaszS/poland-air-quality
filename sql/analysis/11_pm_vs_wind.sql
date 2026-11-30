-- Question: How does PM10 depend on wind speed in the heating season (October–March)?
-- Days of all cities are grouped into 1 m/s bands of daily mean wind speed.


SELECT
    FLOOR(wind_mean) AS wind_from,
    FLOOR(wind_mean) + 1 AS wind_to,
    COUNT(*) as n_days,
    ROUND(AVG(pm10_mean), 1) as pm10_mean,
    ROUND(100.0 * SUM(CASE WHEN pm10_mean > 50 THEN 1 ELSE 0 END)/COUNT(*),1) as exceedance_pct
FROM city_daily
WHERE EXTRACT(MONTH FROM day) IN (10,11,12,1,2,3) AND wind_mean IS NOT NULL
GROUP BY wind_from, wind_to
ORDER BY wind_from;