-- Civ win rates on ranked 1v1 Random Map, Arabia, per calendar month (UTC), for every whole month
-- before the export. One row per month, civ-id era and civ: month, era, API civ id, games, wins.
-- Kept: two players, exactly one winner, different civs (a mirror is always one win and one loss).
-- Dropped too: the few matches before a release that already use its numbering (ids past the old
-- era's last one, e.g. three in the week before 2023-10-31): pre-release builds, not that era.
-- The API's civ ids changed meaning at four releases; `era` says which numbering a match used, and
-- to-json.mjs (civ-eras.mjs) turns era and id into the civ's name. Boundaries as in civ-eras.mjs.
WITH kept AS (
    SELECT m.match_id,
           date_trunc('month', m.started_at) AS month,
           CASE
               WHEN m.started_at < '2021-01-25 23:58:12Z' THEN 0
               WHEN m.started_at < '2021-08-10 16:05:11Z' THEN 1
               WHEN m.started_at < '2022-04-27 23:39:16Z' THEN 2
               WHEN m.started_at < '2023-10-31 17:17:54Z' THEN 3
               ELSE 4
           END AS era
    FROM matches m
    JOIN match_players mp USING (match_id)
    WHERE m.matchtype_id = 6
      AND m.map_name = 'Arabia.rms'
      AND m.started_at < date_trunc('month', now())
    GROUP BY m.match_id
    HAVING count(*) = 2
       AND count(*) FILTER (WHERE mp.won) = 1
       AND count(*) FILTER (WHERE mp.won IS NULL) = 0
       AND min(mp.civ_id) <> max(mp.civ_id)
       AND max(mp.civ_id) <= CASE
               WHEN m.started_at < '2021-01-25 23:58:12Z' THEN 34
               WHEN m.started_at < '2021-08-10 16:05:11Z' THEN 36
               WHEN m.started_at < '2022-04-27 23:39:16Z' THEN 38
               WHEN m.started_at < '2023-05-16 17:17:35Z' THEN 41
               WHEN m.started_at < '2023-10-31 17:17:54Z' THEN 42
               ELSE 1000
           END
)
SELECT to_char(k.month, 'YYYY-MM'), k.era, mp.civ_id, count(*), count(*) FILTER (WHERE mp.won)
FROM kept k
JOIN match_players mp USING (match_id)
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3;
