-- Question: What was the longest run of consecutive days over the EU daily PM10 limit (50 µg/m³) in each city?
-- Gaps-and-islands: consecutive exceedance days share the same value of (day - row number).
-- A day without data also ends a run, so runs around data gaps may be shorter than in reality.


WITH exceed AS (
    SELECT
        city,
        day,
        day - ROW_NUMBER() OVER (PARTITION BY city ORDER BY day)::int AS grp
    FROM city_daily
    WHERE pm10_mean > 50
),
episodes as(
    SELECT
        city,
        MIN(day) as start_day,
        MAX(day) as end_day,
        COUNT(*) as n_days
    FROM exceed
    GROUP BY city,grp
),
ranked AS (
    SELECT
        city,
        start_day,
        end_day,
        n_days,
        ROW_NUMBER() OVER (PARTITION BY city ORDER BY n_days DESC, start_day) AS rn
    FROM episodes
)
SELECT
    city,
    start_day,
    end_day,
    n_days
FROM ranked
WHERE rn = 1
ORDER BY n_days DESC;