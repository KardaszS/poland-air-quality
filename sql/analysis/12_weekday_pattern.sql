-- Question: Is PM10 different on weekends than on weekdays, in and outside the heating season?
-- Less traffic at weekends may lower PM10, while more time at home may raise heating emissions in winter.


SELECT
    CASE WHEN EXTRACT(MONTH FROM day) IN (10,11,12,1,2,3) THEN 'heating' ELSE 'non-heating' END as season,
    EXTRACT(ISODOW FROM day)::int as dow,
    TO_CHAR(day, 'Dy') as day_name,
    COUNT(*) as n_days,
    ROUND(AVG(pm10_mean),1) as pm10_mean
FROM city_daily
GROUP BY season, dow, day_name
ORDER BY season, dow;
