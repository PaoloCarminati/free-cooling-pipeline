-- Silver layer: one clean row per city and hour.
-- Each bronze file holds two parallel lists (times and temperatures): unnest() pairs them up.

CREATE OR REPLACE TABLE weather_hourly AS
WITH pairs AS (
    SELECT
        regexp_extract(filename, '([^/\\]+)_[0-9]{4}\.json$', 1) AS city,
        unnest(hourly.time)           AS observed_at,
        unnest(hourly.temperature_2m) AS temperature_c
    FROM read_json(
        $files,
        filename = true,
        columns = {hourly: 'STRUCT("time" VARCHAR[], temperature_2m DOUBLE[])'}
    )
)
SELECT
    city,
    CAST(observed_at AS TIMESTAMP) AS observed_at,
    temperature_c
FROM pairs;
