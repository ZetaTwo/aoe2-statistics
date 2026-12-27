-- Civ win rates on ranked 1v1 Random Map, Arabia, per calendar month (UTC), for every whole month
-- in aoe2-api's dataset (Parquet; DuckDB runs this, see README.md). One row per month, civ-id era
-- and civ: month, era, API civ id, games, wins.
-- Kept: two players, exactly one winner, different civs (a mirror is always one win and one loss).
-- Dropped too: the few matches with civ ids that a later release introduced (e.g. three in the week
-- before 2023-10-31, and Muisca two months early): presumably pre-release builds. Each new release
-- with civs needs its first match's time and the highest id before it added below.
-- The API's civ ids changed meaning at four releases; `era` says which numbering a match used, and
-- to-json.mjs (civ-eras.mjs) turns era and id into the civ's name. Boundaries as in civ-eras.mjs.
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
    SELECT match_id,
           date_trunc('month', any_value(started_at)) AS month,
           CASE
               WHEN any_value(started_at) < '2021-01-25 23:58:12Z' THEN 0
               WHEN any_value(started_at) < '2021-08-10 16:05:11Z' THEN 1
               WHEN any_value(started_at) < '2022-04-27 23:39:16Z' THEN 2
               WHEN any_value(started_at) < '2023-10-31 17:17:54Z' THEN 3
               ELSE 4
           END AS era,
           list({civ_id: civ_id, won: won}) AS players
    FROM read_parquet(getvariable('files'))
    WHERE map_name = 'Arabia.rms'
      AND started_at < date_trunc('month', getvariable('complete_until'))
    GROUP BY match_id
    HAVING count(*) = 2
       AND count(*) FILTER (WHERE won) = 1
       AND count(*) FILTER (WHERE won IS NULL) = 0
       AND min(civ_id) <> max(civ_id)
       AND max(civ_id) <= CASE
               WHEN any_value(started_at) < '2021-01-25 23:58:12Z' THEN 34
               WHEN any_value(started_at) < '2021-08-10 16:05:11Z' THEN 36
               WHEN any_value(started_at) < '2022-04-27 23:39:16Z' THEN 38
               WHEN any_value(started_at) < '2023-05-16 17:17:35Z' THEN 41
               WHEN any_value(started_at) < '2023-10-31 17:17:54Z' THEN 42
               WHEN any_value(started_at) < '2025-05-06 17:07:51Z' THEN 47
               WHEN any_value(started_at) < '2026-02-17 17:08:01Z' THEN 54
               WHEN any_value(started_at) < '2026-09-22 17:09:11Z' THEN 60
               ELSE 1000
           END
       -- Jurchens and Khitans moved down to 51 and 52, which the highest id can't tell.
       AND (any_value(started_at) >= '2025-08-12 17:43:30Z'
            OR count(*) FILTER (WHERE civ_id IN (51, 52)) = 0)
)
SELECT strftime(month, '%Y-%m'), era, p.civ_id, count(*), count(*) FILTER (WHERE p.won)
FROM (SELECT month, era, unnest(players) AS p FROM kept)
GROUP BY ALL
ORDER BY ALL;
