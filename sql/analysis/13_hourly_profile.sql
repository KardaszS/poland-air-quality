-- Question: At what time of day is PM10 highest, in and outside the heating season?
-- Hourly data of all stations; each value is assigned to the hour it covers (ts - 1 hour).


SELECT
     CASE WHEN EXTRACT(MONTH FROM ts - INTERVAL '1 hour') IN (10,11,12,1,2,3) THEN 'heating' ELSE 'non-heating' END as season,
     EXTRACT(HOUR FROM ts - INTERVAL '1 hour')::int as hour,
     COUNT(*) as n_hour,
     ROUND(AVG(value)::numeric,1) as pm10_mean
FROM measurement_hourly
WHERE pollutant = 'PM10'
GROUP BY season, hour
ORDER BY season, hour;