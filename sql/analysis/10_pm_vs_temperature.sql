-- Question: How does PM10 depend on temperature in the heating season (October–March)?
-- Days of all cities are grouped into 5 °C bands of daily mean temperature.


SELECT
    FLOOR(t_mean / 5) * 5 as temp_from,
    (FLOOR(t_mean / 5) * 5) + 5 as temp_to,
    COUNT(*) as n_days,
    ROUND(AVG(pm10_mean), 1) as pm10_mean,
    ROUND(100.0 * SUM(CASE WHEN pm10_mean > 50 THEN 1 ELSE 0 END)/COUNT(*),1) as exceedance_pct
FROM city_daily
WHERE EXTRACT(MONTH FROM day) IN (10,11,12,1,2,3) AND t_mean IS NOT NULL
GROUP BY temp_from, temp_to
ORDER BY temp_from;