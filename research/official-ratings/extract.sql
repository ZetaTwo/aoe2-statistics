-- Ranked Random Map games since 2026-10-20 with their rating changes, for replay.py: 1v1 (match type
-- 6) and team games (7, 8, 9), of any length as short ones change ratings too. One row per match.
-- Run by DuckDB like export/arabia-1v1.sql (export/README.md); writes changes.parquet here.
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
    WHERE f.matchtype_id IN (6, 7, 8, 9)
);
COPY (
    SELECT any_value(started_at) AS started_at,
           any_value(matchtype_id) - 5 AS size,
           any_value(duration_s) AS duration_s,
           bool_or(won AND team_id = 0) AS won0,
           list(profile_id ORDER BY team_id, profile_id) AS players,
           list(old_rating ORDER BY team_id, profile_id) AS official,
           list(rating_delta ORDER BY team_id, profile_id) AS change
    FROM read_parquet(getvariable('files'))
    WHERE started_at >= '2026-10-20'
    GROUP BY match_id
    HAVING count(*) = 2 * size
       AND count(DISTINCT team_id) = 2
       AND count(*) FILTER (WHERE team_id = 0) IN (0, size)
       AND count(*) FILTER (WHERE won) = size
       AND count(*) FILTER (WHERE NOT won) = size
       AND count(*) FILTER (WHERE won AND team_id = 0) IN (0, size)
       AND count(old_rating) = 2 * size
       AND count(rating_delta) = 2 * size
    ORDER BY started_at, match_id
) TO 'research/official-ratings/changes.parquet';
