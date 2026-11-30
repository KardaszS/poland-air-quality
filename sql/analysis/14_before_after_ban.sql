-- Question: How much did heating-season PM10 fall in Kraków and Warszawa after their coal bans,
-- compared with the control cities over the same seasons?
-- A simple before/after comparison (heating seasons 2015–2024, Oct–Mar) without weather adjustment.
-- difference_pp = change in the treated city minus change in the control cities, in percentage points.


WITH seasons as(
    SELECT
        city,
        CASE WHEN EXTRACT(MONTH FROM day) >= 10 THEN EXTRACT(YEAR FROM day) ELSE EXTRACT(YEAR FROM day) - 1 END::int AS season,
        AVG(pm10_mean) as pm10_mean
    FROM city_daily
    WHERE EXTRACT(MONTH FROM day) IN (10,11,12,1,2,3)
    GROUP BY city, season
),
city_seasons as(
    SELECT
        city,
        role,
        season,
        pm10_mean
    FROM seasons
    JOIN policy
    USING(city)
    WHERE season BETWEEN 2015 AND 2024
),
bans as(
    SELECT
        city as treated_city,
        EXTRACT(YEAR FROM effective_date)::int as ban_season
    FROM policy
    WHERE role = 'treated'
),
labelled AS (
    SELECT
        b.treated_city,
        CASE WHEN cs.city = b.treated_city THEN 'treated' ELSE 'control' END as grp,
        CASE WHEN cs.season < b.ban_season THEN 'before' ELSE 'after' END as period,
        cs.city,
        cs.season,
        cs.pm10_mean
    FROM bans b
    JOIN city_seasons cs
    ON cs.city = b.treated_city OR cs.role = 'control'
),
group_means AS (
    SELECT
        treated_city,
        grp,
        AVG(CASE WHEN period = 'before' THEN pm10_mean END) AS before_mean,
        AVG(CASE WHEN period = 'after' THEN pm10_mean END) AS after_mean
    FROM labelled
    GROUP BY treated_city, grp
)
SELECT
    treated_city,
    ROUND(MAX(CASE WHEN grp = 'treated' THEN 100 * (after_mean - before_mean) / before_mean END), 1) as treated_change_pct,
    ROUND(MAX(CASE WHEN grp = 'control' THEN 100 * (after_mean - before_mean) / before_mean END), 1) as control_change_pct,
    ROUND(MAX(CASE WHEN grp = 'treated' THEN 100 * (after_mean - before_mean) / before_mean END)- MAX(CASE WHEN grp = 'control' THEN 100 * (after_mean - before_mean) / before_mean END),1) as difference_pp
FROM group_means
GROUP BY treated_city
ORDER BY treated_city;