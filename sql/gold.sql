-- Gold layer: small tables that answer the business questions.

-- 1. Hours suitable for free cooling, by city, year and scenario
CREATE OR REPLACE TABLE free_cooling_by_year AS
SELECT
    w.city,
    year(w.observed_at)                                          AS year,
    t.scenario,
    t.max_temperature_c,
    count(*)                                                     AS hours_in_year,
    count(*) FILTER (WHERE w.temperature_c <= t.max_temperature_c) AS free_cooling_hours
FROM weather_hourly AS w
CROSS JOIN thresholds AS t
GROUP BY ALL;

-- 2. Ranking of the cities in each scenario (average of the years)
CREATE OR REPLACE TABLE city_ranking AS
SELECT
    scenario,
    max_temperature_c,
    rank() OVER (PARTITION BY scenario ORDER BY avg(free_cooling_hours) DESC) AS position,
    city,
    round(avg(free_cooling_hours))                                  AS average_hours,
    min(free_cooling_hours)                                         AS lowest_year,
    max(free_cooling_hours)                                         AS highest_year,
    round(100.0 * sum(free_cooling_hours) / sum(hours_in_year), 1)  AS share_pct
FROM free_cooling_by_year
GROUP BY scenario, max_temperature_c, city;

-- 3. Seasonality in the base scenario
CREATE OR REPLACE TABLE free_cooling_by_month AS
SELECT
    w.city,
    month(w.observed_at) AS month,
    round(100.0 * count(*) FILTER (WHERE w.temperature_c <= t.max_temperature_c) / count(*), 1) AS share_pct
FROM weather_hourly AS w
JOIN thresholds AS t ON t.scenario = 'base'
GROUP BY ALL;
