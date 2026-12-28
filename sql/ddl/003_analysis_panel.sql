CREATE OR REPLACE VIEW analysis_panel AS
WITH city_pm AS (
    SELECT
        city,
        weather_station_code,
        day,
        AVG(pm10_mean) AS pm10
    FROM pm_daily
    JOIN station s USING (station_code)
    JOIN station_weather_map USING (station_code)
    WHERE station_code NOT IN ('MzWarKondrat', 'MzWarTolstoj', 'LdLodzGdansk')
    GROUP BY city, weather_station_code, day
)
SELECT
    p.city,
    day,
    p.pm10,
    w.t_mean,
    w.wind_mean,
    w.precip,
    EXTRACT(MONTH FROM day)::int AS month,
    EXTRACT(ISODOW FROM day)::int AS dow,
    (
        CASE
            WHEN EXTRACT(MONTH FROM day) >= 10 THEN EXTRACT(YEAR FROM day)
            ELSE EXTRACT(YEAR FROM day) - 1
        END
    )::int AS season_start
FROM city_pm p
JOIN weather_daily w USING (weather_station_code, day)
WHERE EXTRACT(MONTH FROM day) IN (10, 11, 12, 1, 2, 3)
  AND day BETWEEN '2015-10-01' AND '2025-03-31';