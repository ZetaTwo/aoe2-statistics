-- Ranked 1v1 Random Map games (match type 6) for the early drops research, of any length and any
-- time, with map and civs. One row per match, its two players in the order of their profile ids.
-- Run by DuckDB like export/arabia-1v1.sql (export/README.md); writes matches.parquet here.
-- Kept: two players, exactly one winner, ratings and duration known.
.output /dev/null
SET TimeZone = 'UTC';
CREATE SECRET (
    TYPE s3,
    KEY_ID getenv('AWS_ACCESS_KEY_ID'),
    SECRET getenv('AWS_SECRET_ACCESS_KEY'),
    ENDPOINT 'fsn1.your-objectstorage.com',
    REGION 'fsn1'
);
SET VARIABLE dataset = coalesce(nullif(getenv('DATASET'), ''), 's3://zetatwo-aoe2-api-production/dataset');

-- The manifest lists the current files; globbing could count a merged file and its sources twice.
CREATE TEMP TABLE manifest AS
SELECT tables.matches.complete_until::TIMESTAMPTZ AS complete_until, tables.matches.files AS files
FROM read_json(getvariable('dataset') || '/manifest.json', maximum_object_size = 268435456);
SET VARIABLE complete_until = (SELECT complete_until FROM manifest);
SET VARIABLE files = (
    SELECT list(getvariable('dataset') || '/' || f.path)
    FROM (SELECT unnest(files) AS f FROM manifest)
    WHERE f.matchtype_id = 6
);
COPY (
    SELECT match_id,
           any_value(started_at) AS started_at,
           any_value(duration_s) AS duration_s,
           any_value(map_name) AS map,
           list(profile_id ORDER BY profile_id) AS players,
           list(won ORDER BY profile_id) AS won,
           list(old_rating ORDER BY profile_id) AS rating,
           list(civ ORDER BY profile_id) AS civ
    FROM read_parquet(getvariable('files'))
    WHERE started_at < getvariable('complete_until')
    GROUP BY match_id
    HAVING count(*) = 2
       AND count(DISTINCT profile_id) = 2
       AND count(*) FILTER (WHERE won) = 1
       AND count(*) FILTER (WHERE NOT won) = 1
       AND count(old_rating) = 2
       AND any_value(duration_s) >= 0
    ORDER BY started_at, match_id
) TO 'research/early-drops/matches.parquet';
