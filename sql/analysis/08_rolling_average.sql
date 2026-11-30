-- Question: What was the worst week (highest 7-day rolling mean of PM10) in each city?
-- Only full windows of 7 consecutive calendar days are used, so gaps in the data don't stretch a "week".

WITH rolling AS (
    SELECT
        city,
        day,
        AVG(pm10_mean) OVER (PARTITION BY city ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS rolling_7d,
        MIN(day) OVER (PARTITION BY city ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS window_start
    FROM city_daily
),
ranked AS (
    SELECT
        city,
        window_start,
        day,
        rolling_7d,
        ROW_NUMBER() OVER (PARTITION BY city ORDER BY rolling_7d DESC) AS rn
    FROM rolling
    WHERE day - window_start = 6
)
SELECT
    city,
    window_start,
    day AS window_end,
    ROUND(rolling_7d, 1) AS rolling_7d
FROM ranked
WHERE rn = 1
ORDER BY rolling_7d DESC;