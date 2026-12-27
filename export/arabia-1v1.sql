-- Civ win rates on ranked 1v1 Random Map, Arabia, per calendar month (UTC), for every whole month
-- in aoe2-api's dataset (Parquet; DuckDB runs this, see README.md). One row per month and civ:
-- month, civ, games, wins.
-- Kept: two players, exactly one winner, different civs (a mirror is always one win and one loss).
-- Dropped too: the few matches with a civ the dataset leaves empty, mostly one not released yet.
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
.output

WITH kept AS (
    SELECT date_trunc('month', any_value(started_at)) AS month,
           list({civ: civ, won: won}) AS players
    FROM read_parquet(getvariable('files'))
    WHERE map_name = 'Arabia.rms'
      AND started_at < date_trunc('month', getvariable('complete_until'))
    GROUP BY match_id
    HAVING count(*) = 2
       AND count(*) FILTER (WHERE won) = 1
       AND count(*) FILTER (WHERE won IS NULL) = 0
       AND count(civ) = 2
       AND min(civ) <> max(civ)
)
SELECT strftime(month, '%Y-%m'), p.civ, count(*), count(*) FILTER (WHERE p.won)
FROM (SELECT month, unnest(players) AS p FROM kept)
GROUP BY ALL
ORDER BY ALL;
